"""Country-isolation security tests.

Proves that one player cannot reach another player's state by editing a
URL or an API body. Every check here is an attempted breach; a failure
means the isolation is broken.

Run:  venv\\Scripts\\python.exe test_security.py
"""
import json
import os
import sys

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "empire.settings")
django.setup()

from datetime import timedelta  # noqa: E402

from django.contrib.auth import get_user_model  # noqa: E402
from django.test import Client  # noqa: E402
from django.utils import timezone  # noqa: E402

from game.models import (  # noqa: E402
    Country, DiplomaticLetter, MilitaryEquipment, Province, ProvinceForce,
    Unit, World,
)

User = get_user_model()
results = []


def check(label, ok, detail=""):
    results.append((ok, label, detail))
    print(f"[{'PASS' if ok else 'FAIL'}] {label}" + (f"  -> {detail}" if not ok else ""))


def jwt(username, password):
    c = Client()
    r = c.post(
        "/api/v1/auth/login/",
        data=json.dumps({"username": username, "password": password}),
        content_type="application/json",
    )
    assert r.status_code == 200, f"login failed for {username}: {r.content}"
    c.defaults["HTTP_AUTHORIZATION"] = f"Bearer {r.json()['access']}"
    return c


def main():
    s = str(int(timezone.now().timestamp()))
    world = World.objects.create(name=f"SecWorld {s}", status="active", turn=1)

    victim = User.objects.create_user(username=f"vic{s}", password="pw12345!")
    attacker = User.objects.create_user(username=f"atk{s}", password="pw12345!")

    # The victim's private holdings we will try to read.
    vic_country = Country.objects.create(
        world=world, owner=victim, name=f"Victimland {s}", status="taken",
        treasury=987_654_321.0, gdp=250_000.0, military_power=4321,
        population=50_000_000, last_income_at=timezone.now() - timedelta(hours=4),
    )
    atk_country = Country.objects.create(
        world=world, owner=attacker, name=f"Attackland {s}", status="taken",
        treasury=1000.0,
    )
    vic_province = Province.objects.create(
        world=world, owner=vic_country, name="Secret Province", terrain="mountain",
        resource_bonus=42.0,
    )
    ProvinceForce.objects.create(
        country=vic_country, province=vic_province, unit_type="infantry", quantity=7777,
    )
    Unit.objects.create(country=vic_country, unit_type="armor", quantity=555)
    eq = MilitaryEquipment.objects.create(
        name="Secret Weapon", category="missiles", price=999.0, power=99, is_active=True,
    )
    from game.models import CountryInventory
    CountryInventory.objects.create(country=vic_country, equipment=eq, quantity=11)

    # A private letter the attacker must never see.
    other = Country.objects.create(
        world=world, owner=None, name=f"ThirdParty {s}", status="available",
    )
    DiplomaticLetter.objects.create(
        world=world, sender=other, recipient=vic_country,
        letter_type="negotiation", subject="TOP SECRET PACT",
        body="secret alliance terms", is_public=False,
    )

    atk = jwt(f"atk{s}", "pw12345!")
    vic = jwt(f"vic{s}", "pw12345!")
    anon = Client()

    cid = vic_country.id
    aid = atk_country.id

    # ── Private reads must be refused ─────────────────────────────────────
    private_reads = [
        ("summary (treasury/income)", f"/api/v1/countries/{cid}/summary/"),
        ("forces (army positions)", f"/api/v1/countries/{cid}/forces/"),
        ("movements", f"/api/v1/countries/{cid}/movements/"),
        ("buildings", f"/api/v1/countries/{cid}/buildings/"),
        ("units", f"/api/v1/countries/{cid}/units/"),
        ("provinces", f"/api/v1/countries/{cid}/provinces/"),
        ("inventory", f"/api/v1/countries/{cid}/inventory/"),
        ("infra", f"/api/v1/countries/{cid}/infra/"),
        ("unrest", f"/api/v1/countries/{cid}/unrest/"),
        ("power plants", f"/api/v1/countries/{cid}/power-plants/"),
        ("mines", f"/api/v1/countries/{cid}/mines/"),
        ("defense factories", f"/api/v1/countries/{cid}/defense-factories/"),
        ("trade routes", f"/api/v1/countries/{cid}/trade-routes/"),
        ("sanctions", f"/api/v1/countries/{cid}/sanctions/"),
        ("nuclear program", f"/api/v1/countries/{cid}/nuclear/"),
        ("satellites", f"/api/v1/countries/{cid}/satellites/"),
        ("shop (owned counts)", f"/api/v1/countries/{cid}/shop/"),
        ("equipment catalog (owned)", f"/api/v1/countries/{cid}/equipment-catalog/"),
        ("war overview", f"/api/v1/countries/{cid}/war-overview/"),
        ("strategy layer", f"/api/v1/countries/{cid}/strategy/"),
        ("strategy summary", f"/api/v1/countries/{cid}/strategy/summary/"),
        ("commanders", f"/api/v1/countries/{cid}/commanders/"),
        ("diplomacy", f"/api/v1/countries/{cid}/diplomacy/"),
        ("research", f"/api/v1/countries/{cid}/research/"),
    ]
    for label, path in private_reads:
        r = atk.get(path)
        check(f"attacker blocked from victim {label}", r.status_code in (403, 404),
              f"got {r.status_code}")

    # ── Private writes must be refused ────────────────────────────────────
    private_writes = [
        ("collect income", f"/api/v1/countries/{cid}/collect-income/", {}),
        ("recruit", f"/api/v1/countries/{cid}/recruit/", {"unit_type": "infantry", "quantity": 1}),
        ("build", f"/api/v1/countries/{cid}/build/", {"kind": "factory"}),
        ("set tax", f"/api/v1/countries/{cid}/tax/?rate=40", None),
        ("buy equipment", f"/api/v1/countries/{cid}/inventory/buy/", {"equipment_id": eq.id}),
        ("infra build", f"/api/v1/countries/{cid}/infra/build/", {"infra_type": "port"}),
        ("commission commander", f"/api/v1/countries/{cid}/commanders/",
         {"name": "Rogue", "specialization": "ground"}),
        ("launch nuke", f"/api/v1/countries/{cid}/nuclear/start/", {}),
        ("launch satellite", f"/api/v1/countries/{cid}/satellites/launch/", {"name": "S1"}),
        ("post market offer", f"/api/v1/countries/{cid}/market/create/",
         {"equipment_id": eq.id, "quantity": 1, "price_per_unit": 10}),
    ]
    for label, path, body in private_writes:
        if body is None:
            r = atk.post(path)
        else:
            r = atk.post(path, data=json.dumps(body), content_type="application/json")
        check(f"attacker blocked from victim {label}", r.status_code in (403, 404),
              f"got {r.status_code}")

    # ── Owner may still act on their own country ──────────────────────────
    own = [
        ("summary", f"/api/v1/countries/{aid}/summary/", "get"),
        ("strategy", f"/api/v1/countries/{aid}/strategy/", "get"),
        ("forces", f"/api/v1/countries/{aid}/forces/", "get"),
    ]
    for label, path, method in own:
        r = getattr(atk, method)(path)
        check(f"owner can read own {label}", r.status_code == 200, f"got {r.status_code}")

    # ── Private letters must not leak ─────────────────────────────────────
    r = atk.get(f"/api/v1/worlds/{world.id}/letters/")
    body = r.json()
    leaked = any("TOP SECRET PACT" in (l.get("subject") or "") for l in body)
    check("private letter not exposed to another player", not leaked,
          f"response contained {len(body)} letters")

    r = vic.get(f"/api/v1/worlds/{world.id}/letters/")
    body = r.json()
    mine = any("TOP SECRET PACT" in (l.get("subject") or "") for l in body)
    check("recipient can read their own private letter", mine, "letter missing")

    # ── Unauthenticated must be refused everywhere private ───────────────
    for label, path in [("summary", f"/api/v1/countries/{cid}/summary/"),
                        ("strategy", f"/api/v1/countries/{cid}/strategy/"),
                        ("forces", f"/api/v1/countries/{cid}/forces/")]:
        r = anon.get(path)
        check(f"anonymous blocked from {label}", r.status_code in (401, 403),
              f"got {r.status_code}")

    # ── Public map must not leak exact foreign troop counts ───────────────
    r = anon.get(f"/api/v1/worlds/{world.id}/map/")
    body = r.json()
    vic_prov = next((p for p in body["provinces"] if p["id"] == vic_province.id), None)
    check("public map hides foreign garrison numbers",
          vic_prov is not None and vic_prov.get("garrison") is None,
          f"garrison={vic_prov.get('garrison') if vic_prov else 'province missing'}")
    check("public map marks the garrison as unknown",
          vic_prov is not None and vic_prov.get("garrison_known") is False)

    r = vic.get(f"/api/v1/worlds/{world.id}/map/")
    body = r.json()
    vic_prov = next((p for p in body["provinces"] if p["id"] == vic_province.id), None)
    check("owner sees their own garrison on the map",
          vic_prov is not None and vic_prov.get("garrison") == 7777,
          f"garrison={vic_prov.get('garrison') if vic_prov else 'missing'}")

    # ── Province detail must not leak either ────────────────────────────
    # This endpoint was readable anonymously and returned the full unit
    # breakdown, which is enough to plan an invasion.
    r = anon.get(f"/api/v1/provinces/{vic_province.id}/")
    body = r.json()
    check("province detail hides garrison from anonymous",
          body.get("garrison_total") is None and not body.get("garrison_detail"),
          f"total={body.get('garrison_total')} rows={len(body.get('garrison_detail') or [])}")
    check("province detail still says it is defended",
          body.get("is_defended") is True, str(body.get("is_defended")))
    check("province detail still exposes terrain",
          body.get("terrain") == "mountain", str(body.get("terrain")))

    r = atk.get(f"/api/v1/provinces/{vic_province.id}/")
    body = r.json()
    check("province detail hides garrison from a rival",
          body.get("garrison_total") is None, str(body.get("garrison_total")))

    r = vic.get(f"/api/v1/provinces/{vic_province.id}/")
    body = r.json()
    check("owner sees their own garrison in province detail",
          body.get("garrison_total") == 7777 and len(body.get("garrison_detail") or []) == 1,
          f"total={body.get('garrison_total')}")

    # ── Country release must not let a player steal a country ────────────
    r = atk.post(f"/api/v1/countries/{cid}/release/")
    check("attacker cannot release victim's country", r.status_code in (403, 404),
          f"got {r.status_code}")

    # ── Player HQ is scoped to the caller ─────────────────────────────────
    r = atk.get("/api/v1/me/hq/")
    body = r.json()
    check("attacker HQ shows only their own country",
          [w["country_id"] for w in body.get("worlds", [])] == [aid],
          str([w["country_id"] for w in body.get("worlds", [])]))
    check("HQ reports progression honestly when unbuilt",
          body.get("progression", {}).get("implemented") is False,
          str(body.get("progression")))
    check("HQ playtime is labelled as imprecise",
          body.get("playtime", {}).get("precise") is False,
          str(body.get("playtime")))

    r = vic.get("/api/v1/me/hq/")
    body = r.json()
    check("victim HQ shows their own country",
          [w["country_id"] for w in body.get("worlds", [])] == [cid],
          str([w["country_id"] for w in body.get("worlds", [])]))

    # ── Cleanup ───────────────────────────────────────────────────────────
    from game.models import CountryInfrastructure
    CountryInfrastructure.objects.filter(country__in=[vic_country, atk_country]).delete()
    ProvinceForce.objects.filter(country__in=[vic_country, atk_country]).delete()
    CountryInventory.objects.filter(country__in=[vic_country, atk_country]).delete()
    Unit.objects.filter(country__in=[vic_country, atk_country]).delete()
    DiplomaticLetter.objects.filter(world=world).delete()
    Province.objects.filter(world=world).delete()
    Country.objects.filter(world=world).delete()
    MilitaryEquipment.objects.filter(pk=eq.pk).delete()
    world.delete()
    victim.delete()
    attacker.delete()

    failed = [r for r in results if not r[0]]
    print("\n" + "=" * 62)
    print(f"{len(results) - len(failed)}/{len(results)} security checks passed")
    if failed:
        print("\nBREACHES / FAILURES:")
        for _, label, detail in failed:
            print(f"  - {label}: {detail}")
    print("=" * 62)
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
