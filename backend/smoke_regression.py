"""Regression probe for the PRE-EXISTING Django endpoints.

The new map-first/market endpoints live in smoke_new_endpoints.py. This
file guards the endpoints that already existed, so the Phase 2 work
cannot silently break the older game surface.

Run with:  venv\\Scripts\\python.exe smoke_regression.py
"""
import json
import os

import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "empire.settings")
django.setup()

from django.contrib.auth import get_user_model  # noqa: E402
from django.test import Client  # noqa: E402
from django.utils import timezone  # noqa: E402

from game.models import Country, MilitaryEquipment, Province, World  # noqa: E402

User = get_user_model()
results = []


def check(label, ok, detail=""):
    results.append((ok, label, detail))
    if not ok:
        print(f"[FAIL] {label}  -> {detail}")


def jwt(username, password):
    c = Client()
    r = c.post(
        "/api/v1/auth/login/",
        data=json.dumps({"username": username, "password": password}),
        content_type="application/json",
    )
    assert r.status_code == 200, f"login failed: {r.status_code} {r.content}"
    c.defaults["HTTP_AUTHORIZATION"] = f"Bearer {r.json()['access']}"
    return c


def main():
    s = str(int(timezone.now().timestamp()))
    world = World.objects.create(name=f"Reg {s}", status="active", turn=2)
    user = User.objects.create_user(username=f"reg{s}", password="pw12345!")
    admin = User.objects.create_superuser(username=f"admin{s}", password="pw12345!", email=f"a{s}@x.com")

    country = Country.objects.create(
        world=world, owner=user, name=f"Nation {s}", status="taken",
        treasury=10_000_000.0, energy=500, manpower=1_000_000, gdp=50_000.0,
    )
    enemy = Country.objects.create(
        world=world, owner=None, name=f"AI {s}", status="available",
    )
    prov = Province.objects.create(world=world, owner=country, name="Cap", terrain="urban")

    c = jwt(f"reg{s}", "pw12345!")
    ca = jwt(f"admin{s}", "pw12345!")

    # ── Auth ───────────────────────────────────────────────────────────────
    check("auth/me/ 200", c.get("/api/v1/auth/me/").status_code == 200)
    check("auth/me/stats/ 200", c.get("/api/v1/auth/me/stats/").status_code == 200)
    r = ca.get("/api/v1/auth/users/")
    check("admin auth/users/ 200", r.status_code == 200, str(r.status_code))

    # ── Worlds ─────────────────────────────────────────────────────────────
    check("worlds/ 200", c.get("/api/v1/worlds/").status_code == 200)
    check("worlds/{id}/ 200", c.get(f"/api/v1/worlds/{world.id}/").status_code == 200)
    check("worlds/{id}/events/ 200", c.get(f"/api/v1/worlds/{world.id}/events/").status_code == 200)
    check("worlds/{id}/combat-logs/ 200", c.get(f"/api/v1/worlds/{world.id}/combat-logs/").status_code == 200)
    check("worlds/{id}/global-events/ 200", c.get(f"/api/v1/worlds/{world.id}/global-events/").status_code == 200)
    check("worlds/{id}/victory/ 200", c.get(f"/api/v1/worlds/{world.id}/victory/").status_code == 200)
    check("worlds/{id}/letters/ 200", c.get(f"/api/v1/worlds/{world.id}/letters/").status_code == 200)
    r = ca.post(f"/api/v1/worlds/{world.id}/advance/")
    check("worlds/{id}/advance/ 200 (admin)", r.status_code == 200, str(r.status_code))
    check("non-admin cannot advance", c.post(f"/api/v1/worlds/{world.id}/advance/").status_code == 403)

    # ── Countries ──────────────────────────────────────────────────────────
    check("countries/ 200", c.get("/api/v1/countries/").status_code == 200)
    check("countries/{id}/ 200", c.get(f"/api/v1/countries/{country.id}/").status_code == 200)
    check("countries/{id}/buildings/ 200", c.get(f"/api/v1/countries/{country.id}/buildings/").status_code == 200)
    check("countries/{id}/units/ 200", c.get(f"/api/v1/countries/{country.id}/units/").status_code == 200)
    check("countries/{id}/provinces/ 200", c.get(f"/api/v1/countries/{country.id}/provinces/").status_code == 200)
    check("countries/{id}/forces/ 200", c.get(f"/api/v1/countries/{country.id}/forces/").status_code == 200)
    check("countries/{id}/movements/ 200", c.get(f"/api/v1/countries/{country.id}/movements/").status_code == 200)
    check("countries/{id}/research/ 200", c.get(f"/api/v1/countries/{country.id}/research/").status_code == 200)
    check("countries/{id}/unrest/ 200", c.get(f"/api/v1/countries/{country.id}/unrest/").status_code == 200)
    check("countries/{id}/diplomacy/ 200", c.get(f"/api/v1/countries/{country.id}/diplomacy/").status_code == 200)
    check("countries/{id}/infra/ 200", c.get(f"/api/v1/countries/{country.id}/infra/").status_code == 200)
    check("countries/{id}/inventory/ 200", c.get(f"/api/v1/countries/{country.id}/inventory/").status_code == 200)
    check("countries/{id}/shop/ 200", c.get(f"/api/v1/countries/{country.id}/shop/").status_code == 200)
    check("infra-catalog/ 200", c.get("/api/v1/infra-catalog/").status_code == 200)
    check("alliances/ 200", c.get("/api/v1/alliances/").status_code == 200)
    check("wars/ 200", c.get("/api/v1/wars/").status_code == 200)

    # ── Country claim / release ────────────────────────────────────────────
    # Must use a player who owns nothing in this world yet.
    claimer = User.objects.create_user(username=f"clm{s}", password="pw12345!")
    cclaim = jwt(f"clm{s}", "pw12345!")
    r = cclaim.post(f"/api/v1/countries/{enemy.id}/claim/")
    check("countries/{id}/claim/ 200", r.status_code == 200, f"{r.status_code} {r.content[:120]}")
    r = cclaim.post(f"/api/v1/countries/{enemy.id}/claim/")
    check("second claim in same world refused", r.status_code == 400, str(r.status_code))
    r = cclaim.post(f"/api/v1/countries/{enemy.id}/release/")
    check("countries/{id}/release/ 200", r.status_code == 200, str(r.status_code))
    r = cclaim.post(f"/api/v1/countries/{country.id}/release/")
    check("cannot release someone else's country", r.status_code == 403, str(r.status_code))
    r = cclaim.post(f"/api/v1/countries/{country.id}/claim/")
    check("cannot claim a taken country", r.status_code == 400, str(r.status_code))

    # ── Economic actions ───────────────────────────────────────────────────
    r = c.post(f"/api/v1/countries/{country.id}/recruit/",
               data={"unit_type": "infantry", "quantity": 5}, content_type="application/json")
    check("countries/{id}/recruit/ 200", r.status_code == 200, f"{r.status_code} {r.content[:120]}")
    r = c.post(f"/api/v1/countries/{country.id}/build/",
               data={"kind": "factory"}, content_type="application/json")
    check("countries/{id}/build/ 200", r.status_code == 200, f"{r.status_code} {r.content[:120]}")
    r = c.post(f"/api/v1/countries/{country.id}/tax/?rate=15")
    check("countries/{id}/tax/ 200", r.status_code == 200, str(r.status_code))
    r = c.post(f"/api/v1/countries/{country.id}/tax/?rate=99")
    check("out-of-range tax refused", r.status_code == 400, str(r.status_code))
    r = c.post(f"/api/v1/countries/{country.id}/deploy/?province_id={prov.id}&unit_type=infantry&quantity=3")
    check("countries/{id}/deploy/ 200", r.status_code == 200, f"{r.status_code} {r.content[:120]}")
    check("forces now garrisoned",
          any(f["quantity"] == 3 for f in c.get(f"/api/v1/countries/{country.id}/forces/").json()))

    # ── Infrastructure ─────────────────────────────────────────────────────
    r = c.get("/api/v1/infra-catalog/")
    cat = r.json()
    check("infra-catalog/ returns items", isinstance(cat, list) and len(cat) > 0, str(type(cat)))
    if cat:
        r = c.post(f"/api/v1/countries/{country.id}/infra/build/",
                   data={"infra_type": cat[0]["id"]}, content_type="application/json")
        check("countries/{id}/infra/build/ 201", r.status_code == 201, f"{r.status_code} {r.content[:120]}")
        r = c.post(f"/api/v1/countries/{country.id}/infra/build/",
                   data={"infra_type": "does_not_exist"}, content_type="application/json")
        check("unknown infra refused", r.status_code == 400, str(r.status_code))

    # ── Equipment shop ─────────────────────────────────────────────────────
    eq = MilitaryEquipment.objects.filter(is_active=True).first()
    if eq is None:
        eq = MilitaryEquipment.objects.create(
            name="Reg Test Rifle", category="infantry", price=50.0, power=5, is_active=True)
    country.treasury = 5_000_000.0
    country.save()
    r = c.post(f"/api/v1/countries/{country.id}/shop/buy/",
               data={"equipment_id": eq.id, "quantity": 2}, content_type="application/json")
    check("countries/{id}/shop/buy/ 200", r.status_code == 200, f"{r.status_code} {r.content[:120]}")
    r = c.post(f"/api/v1/countries/{country.id}/shop/sell/",
               data={"equipment_id": eq.id, "quantity": 1}, content_type="application/json")
    check("countries/{id}/shop/sell/ 200", r.status_code == 200, f"{r.status_code} {r.content[:120]}")

    # ── Legacy buy endpoint ────────────────────────────────────────────────
    r = c.post(f"/api/v1/countries/{country.id}/buy/",
               data={"item_type": "unit", "item_key": "infantry", "quantity": 2},
               content_type="application/json")
    check("countries/{id}/buy/ 200", r.status_code == 200, f"{r.status_code} {r.content[:120]}")

    # ── Diplomatic letters (both URL shapes) ───────────────────────────────
    r = c.post(f"/api/v1/countries/{country.id}/letters/",
               data={"subject": "Hello", "body": "Test letter", "letter_type": "message"},
               content_type="application/json")
    check("countries/{id}/letters/ 201 (client shape)", r.status_code == 201,
          f"{r.status_code} {r.content[:120]}")
    r = c.post(f"/api/v1/countries/{country.id}/letters/send/",
               data={"subject": "Hello2", "body": "Test letter 2"},
               content_type="application/json")
    check("countries/{id}/letters/send/ 201 (legacy shape)", r.status_code == 201,
          f"{r.status_code} {r.content[:120]}")

    # ── Auth enforcement on mutating endpoints ─────────────────────────────
    anon = Client()
    for path_, method in [
        (f"/api/v1/countries/{country.id}/recruit/", "post"),
        (f"/api/v1/countries/{country.id}/build/", "post"),
        (f"/api/v1/countries/{country.id}/tax/?rate=12", "post"),
    ]:
        fn = getattr(anon, method)
        check(f"anon {method.upper()} {path_.split('?')[0]} refused",
              fn(path_, content_type="application/json").status_code == 401)

    # Another player must not be able to mutate my country.
    other = User.objects.create_user(username=f"oth{s}", password="pw12345!")
    co = jwt(f"oth{s}", "pw12345!")
    r = co.post(f"/api/v1/countries/{country.id}/tax/?rate=20")
    check("foreign country mutation refused", r.status_code == 403, str(r.status_code))
    r = co.post(f"/api/v1/countries/{country.id}/collect-income/")
    check("foreign collect-income refused", r.status_code == 403, str(r.status_code))

    # ── Health ─────────────────────────────────────────────────────────────
    check("api/healthz/ 200", Client().get("/api/healthz/").status_code == 200)

    # ── Cleanup ────────────────────────────────────────────────────────────
    from game.models import (  # noqa: E402
        Alliance, ArmyMovement, Battle, BattleCasualty, BattleDamage,
        BattleDeployment, BattleEvent, BattleFront, BattleProvince,
        BattleSupply, BattleUnit, Building, CivilUnrest, Commander,
        CommanderAssignment, CountryInfrastructure, CountryInventory,
        DiplomaticLetter, LiveEvent, ProvinceForce, ResearchProject,
        TradeRoute, Unit, War,
    )
    for model in (BattleUnit, BattleDamage, BattleCasualty, BattleSupply,
                  BattleProvince, BattleEvent, BattleDeployment, BattleFront,
                  CommanderAssignment, Commander, Battle, War, ArmyMovement,
                  ProvinceForce, TradeRoute, DiplomaticLetter, CivilUnrest,
                  Alliance, ResearchProject, CountryInfrastructure,
                  CountryInventory, Building, Unit, LiveEvent, Province):
        try:
            model.objects.filter(world=world).delete()
        except Exception:
            pass
    for model in (Building, Unit, ProvinceForce, CountryInfrastructure,
                  CountryInventory, ResearchProject, CivilUnrest, Commander):
        try:
            model.objects.filter(country=country).delete()
        except Exception:
            pass
    Country.objects.filter(world=world).delete()
    world.delete()
    user.delete()
    admin.delete()
    other.delete()
    claimer.delete()

    failed = [r for r in results if not r[0]]
    print("\n" + "=" * 60)
    print(f"{len(results) - len(failed)}/{len(results)} regression checks passed")
    if failed:
        print("\nFAILURES:")
        for _, label, detail in failed:
            print(f"  - {label}: {detail}")
    print("=" * 60)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
