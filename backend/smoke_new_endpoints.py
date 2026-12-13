"""Smoke test for the newly added map-first, economy, commander and market endpoints.

Run with:  venv\\Scripts\\python.exe smoke_new_endpoints.py
It builds a throwaway world, exercises every new route through the Django
test client, and prints a pass/fail line per endpoint.
"""
import os
import django

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "empire.settings")
django.setup()

import json  # noqa: E402
from django.test import Client  # noqa: E402
from django.utils import timezone  # noqa: E402
from datetime import timedelta  # noqa: E402

from django.contrib.auth import get_user_model  # noqa: E402
from game.models import (  # noqa: E402
    Commander, Country, MilitaryEquipment, Province, World,
)

User = get_user_model()

PASS, FAIL = "PASS", "FAIL"
results = []


def check(label, condition, detail=""):
    results.append((PASS if condition else FAIL, label, detail))
    print(f"[{PASS if condition else FAIL}] {label}" + (f"  -> {detail}" if detail and not condition else ""))


def authed_client(username, password):
    """Build a client that authenticates with a JWT, exactly like the frontend.

    DRF here is configured with JWTAuthentication only, so session login
    will not authenticate API calls.
    """
    client = Client()
    resp = client.post(
        "/api/v1/auth/login/",
        data=json.dumps({"username": username, "password": password}),
        content_type="application/json",
    )
    if resp.status_code != 200:
        raise AssertionError(f"login failed for {username}: {resp.status_code} {resp.content}")
    token = resp.json()["access"]
    client.defaults["HTTP_AUTHORIZATION"] = f"Bearer {token}"
    return client


def main():
    suffix = str(int(timezone.now().timestamp()))
    uname = f"smoke_{suffix}"

    # ── Fixtures ────────────────────────────────────────────────────────────
    world = World.objects.create(name=f"Smoke World {suffix}", status="active", turn=3)
    user = User.objects.create_user(username=uname, password="pw12345!")
    user2 = User.objects.create_user(username=f"{uname}_b", password="pw12345!")

    attacker = Country.objects.create(
        world=world, owner=user, name=f"Attackland {suffix}",
        status="taken", treasury=5_000_000.0, gdp=10_000.0,
    )
    defender = Country.objects.create(
        world=world, owner=user2, name=f"Defendland {suffix}",
        status="taken", treasury=1_000_000.0, gdp=10_000.0,
    )
    # One AI country so "list offers without world_id" has something to find.
    Country.objects.create(
        world=world, owner=None, name=f"AI State {suffix}", status="available",
    )

    eq = MilitaryEquipment.objects.filter(is_active=True).first()
    if eq is None:
        eq = MilitaryEquipment.objects.create(
            name="Test Rifle", category="infantry", price=100.0, power=5,
            quantity_per_purchase=1, is_active=True,
        )
    from game.models import CountryInventory
    inv, _ = CountryInventory.objects.get_or_create(
        country=attacker, equipment=eq, defaults={"quantity": 0}
    )
    inv.quantity = 50
    inv.save()

    # Two provinces, linked, so pathfinding has a real graph to walk.
    p_home = Province.objects.create(
        world=world, owner=attacker, name="Home", terrain="plains",
        resource_bonus=10.0, defense_level=2,
    )
    p_mid = Province.objects.create(
        world=world, owner=attacker, name="Mid", terrain="forest",
        resource_bonus=5.0, defense_level=1,
    )
    p_enemy = Province.objects.create(
        world=world, owner=defender, name="Enemy Province",
        terrain="mountain", resource_bonus=20.0, defense_level=4,
    )
    p_home.neighbors.add(p_mid)
    p_mid.neighbors.add(p_enemy)

    c = authed_client(uname, "pw12345!")

    # ── Map-first endpoints ─────────────────────────────────────────────────
    r = c.get(f"/api/v1/worlds/{world.id}/map/")
    body = r.json()
    check("GET /worlds/{id}/map/ -> 200", r.status_code == 200, str(r.status_code))
    check("  map returns 3 provinces", body.get("province_count") == 3, str(body.get("province_count")))
    check("  map marks my province", any(p["is_mine"] for p in body.get("provinces", [])))
    check("  map has leaderboard", len(body.get("leaderboard", [])) >= 1)
    # The adjacency list is opt-in because it triples the payload.
    check("  neighbours omitted by default", "neighbors" not in body["provinces"][0])
    check("  includes_neighbors flag reported", body.get("includes_neighbors") is False)

    r = c.get(f"/api/v1/worlds/{world.id}/map/?neighbors=1")
    body = r.json()
    check("GET map/?neighbors=1 -> 200", r.status_code == 200, str(r.status_code))
    check("  neighbours included on request",
          "neighbors" in body["provinces"][0])
    check("  adjacency is wired", p_mid.id in next(
        (p["neighbors"] for p in body["provinces"] if p["id"] == p_home.id), []))

    r = c.get(f"/api/v1/provinces/{p_enemy.id}/")
    body = r.json()
    check("GET /provinces/{id}/ -> 200", r.status_code == 200, str(r.status_code))
    check("  province detail has terrain", body.get("terrain") == "mountain", str(body.get("terrain")))
    check("  province detail has neighbours", len(body.get("neighbor_detail", [])) == 1)

    r = c.get(f"/api/v1/countries/{attacker.id}/summary/")
    body = r.json()
    check("GET /countries/{id}/summary/ -> 200", r.status_code == 200, str(r.status_code))
    check("  summary counts 2 provinces", body.get("province_count") == 2, str(body.get("province_count")))
    check("  summary has income breakdown", "net_income" in body.get("income", {}))
    check("  summary reports equipment types", body.get("equipment_types") == 1,
          str(body.get("equipment_types")))

    r = c.get(f"/api/v1/countries/{attacker.id}/path/{p_enemy.id}/?from={p_home.id}")
    body = r.json()
    check("GET /countries/{id}/path/{to}/ -> 200", r.status_code == 200,
          f"{r.status_code} {body}")
    check("  path is multi-hop", body.get("hop_count") == 2, str(body.get("hop_count")))
    check("  path starts at origin", [s["id"] for s in body.get("path", [])][0] == p_home.id)
    check("  path ends at destination", [s["id"] for s in body.get("path", [])][-1] == p_enemy.id)
    # home(plains) -> mid(forest=2) -> enemy(mountain=4) = 6
    check("  path respects terrain cost", body.get("total_move_cost") == 6,
          str(body.get("total_move_cost")))

    r = c.get(f"/api/v1/countries/{attacker.id}/path/{p_enemy.id}/")
    body = r.json()
    check("  path auto-picks an owned origin", r.status_code == 200, str(r.status_code))
    check("  auto origin is one of mine",
          body.get("from", {}).get("id") in (p_home.id, p_mid.id),
          str(body.get("from")))

    r = c.get(f"/api/v1/countries/{attacker.id}/path/{p_home.id}/?from={p_enemy.id}")
    check("  foreign origin rejected", r.status_code == 404, str(r.status_code))

    # ── Offline income ─────────────────────────────────────────────────────
    attacker.last_income_at = timezone.now() - timedelta(hours=5)
    attacker.save(update_fields=["last_income_at"])
    before = attacker.treasury
    r = c.post(f"/api/v1/countries/{attacker.id}/collect-income/")
    body = r.json()
    check("POST /countries/{id}/collect-income/ -> 200", r.status_code == 200, str(r.status_code))
    check("  income was collected", body.get("collected") is True, str(body))
    check("  treasury increased", body.get("treasury", 0) > before,
          f"{before} -> {body.get('treasury')}")
    check("  collection reports turns", body.get("turns", 0) >= 4, str(body.get("turns")))

    # Second call must be a no-op (anchor was reset).
    r2 = c.post(f"/api/v1/countries/{attacker.id}/collect-income/")
    check("  repeat collection is a no-op", r2.json().get("collected") is False,
          str(r2.json()))

    # ── Commanders ─────────────────────────────────────────────────────────
    r = c.post(f"/api/v1/countries/{attacker.id}/commanders/",
               data={"name": "Gen. Ike", "specialization": "ground"},
               content_type="application/json")
    body = r.json()
    check("POST /countries/{id}/commanders/ -> 201", r.status_code == 201, str(r.status_code))
    check("  fresh commander has 1.0 bonus", body.get("attack_bonus") == 1.0, str(body.get("attack_bonus")))

    # Levelling the commander must raise its bonuses.
    commander = Commander.objects.get(pk=body["id"])
    commander.level = 5
    commander.experience = 900
    commander.save()
    r = c.get(f"/api/v1/countries/{attacker.id}/commanders/")
    levelled = r.json()[0]
    check("  levelled commander gains attack bonus", levelled["attack_bonus"] > 1.0,
          str(levelled["attack_bonus"]))
    check("  levelled commander gains capacity", levelled["capacity"] > 80,
          str(levelled["capacity"]))

    r = c.get(f"/api/v1/countries/{attacker.id}/commanders/")
    check("GET /countries/{id}/commanders/ -> 200", r.status_code == 200)
    check("  commander listed", len(r.json()) == 1, str(len(r.json())))

    r = c.post(f"/api/v1/countries/{attacker.id}/commanders/",
               data={"name": "Bad", "specialization": "nonsense"},
               content_type="application/json")
    check("  invalid specialization rejected", r.status_code == 400, str(r.status_code))

    # ── Equipment catalog ──────────────────────────────────────────────────
    r = c.get("/api/v1/equipment-catalog/")
    check("GET /equipment-catalog/ -> 200", r.status_code == 200, str(r.status_code))
    check("  catalog returns a list", isinstance(r.json(), list), type(r.json()).__name__)

    r = c.get(f"/api/v1/equipment-catalog/?category={eq.category}")
    check("  catalog category filter works",
          all(i["category"] == eq.category for i in r.json()))

    r = c.get(f"/api/v1/countries/{attacker.id}/equipment-catalog/")
    body = r.json()
    check("GET /countries/{id}/equipment-catalog/ -> 200", r.status_code == 200)
    owned = next((i["owned"] for i in body if i["id"] == eq.id), None)
    check("  catalog reports owned qty", owned == 50, str(owned))

    # ── Market ─────────────────────────────────────────────────────────────
    r = c.post(f"/api/v1/countries/{attacker.id}/market/create/",
               data={"equipment_id": eq.id, "quantity": 10, "price_per_unit": 250.0},
               content_type="application/json")
    body = r.json()
    check("POST /countries/{id}/market/create/ -> 201", r.status_code == 201, str(r.status_code))
    offer_id = body.get("id")
    check("  stock was reserved", body.get("quantity_remaining") == 10, str(body))

    r = c.post(f"/api/v1/countries/{attacker.id}/market/create/",
               data={"equipment_id": eq.id, "quantity": 999, "price_per_unit": 10.0},
               content_type="application/json")
    check("  overselling rejected", r.status_code == 400, str(r.status_code))

    r = c.get(f"/api/v1/offers/?world_id={world.id}")
    body = r.json()
    check("GET /offers/ -> 200", r.status_code == 200, str(r.status_code))
    check("  offer listed", body.get("total") == 1, str(body.get("total")))
    check("  own offer not buyable", body["items"][0]["can_buy"] is False)

    c2 = authed_client(f"{uname}_b", "pw12345!")
    defender.treasury = 900_000.0
    defender.save()
    r = c2.post(f"/api/v1/countries/{defender.id}/market/buy/{offer_id}/",
                data={"quantity": 4}, content_type="application/json")
    body = r.json()
    check("POST market/buy/ -> 200", r.status_code == 200, str(r.status_code))
    check("  correct total charged", body.get("total_cost") == 1000.0, str(body.get("total_cost")))
    check("  partial fill tracked", body.get("quantity_remaining") == 6,
          str(body.get("quantity_remaining")))

    r = c.get(f"/api/v1/countries/{attacker.id}/inventory/")
    owned_now = next((i["quantity"] for i in r.json() if i["equipment_id"] == eq.id), 0)
    check("  seller stock debited", owned_now == 40, str(owned_now))

    # Buying your own offer must fail.
    r = c.post(f"/api/v1/countries/{attacker.id}/market/buy/{offer_id}/",
               data={"quantity": 1}, content_type="application/json")
    check("  self-buy rejected", r.status_code == 400, str(r.status_code))

    r = c.delete(f"/api/v1/countries/{attacker.id}/market/cancel/{offer_id}/")
    body = r.json()
    check("DELETE market/cancel/ -> 200", r.status_code == 200, str(r.status_code))
    check("  unsold stock returned", body.get("returned_quantity") == 6, str(body))

    r = c.get(f"/api/v1/countries/{attacker.id}/inventory/")
    owned_final = next((i["quantity"] for i in r.json() if i["equipment_id"] == eq.id), 0)
    check("  stock restored to 46", owned_final == 46, str(owned_final))

    # ── War overview / enemy provinces / province attack ───────────────────
    from game.models import War
    War.objects.create(world=world, attacker=attacker, defender=defender,
                       war_type="regular", status="active")
    attacker.at_war = True
    defender.at_war = True
    attacker.save()
    defender.save()

    r = c.get(f"/api/v1/countries/{attacker.id}/war-overview/")
    body = r.json()
    check("GET /countries/{id}/war-overview/ -> 200", r.status_code == 200, str(r.status_code))
    check("  war listed", len(body.get("wars", [])) == 1, str(len(body.get("wars", []))))
    check("  enemy identified", body["wars"][0]["enemy"]["name"] == defender.name)

    r = c.get(f"/api/v1/countries/{attacker.id}/enemy-provinces/{defender.id}/")
    body = r.json()
    check("GET /countries/{id}/enemy-provinces/{eid}/ -> 200", r.status_code == 200, str(r.status_code))
    check("  enemy province listed", body.get("total") == 1, str(body.get("total")))

    r = c.post(f"/api/v1/countries/{attacker.id}/province-attack/",
               data={"province_id": p_home.id}, content_type="application/json")
    check("  attacking own province rejected", r.status_code == 400, str(r.status_code))

    r = c.post(f"/api/v1/countries/{attacker.id}/province-attack/",
               data={"province_id": p_enemy.id}, content_type="application/json")
    body = r.json()
    check("POST /countries/{id}/province-attack/ -> 201", r.status_code == 201,
          f"{r.status_code} {body}")
    battle_id = body.get("battle_id")

    if battle_id:
        r = c.get(f"/api/v1/battles/{battle_id}/events/")
        check("GET /battles/{id}/events/ -> 200", r.status_code == 200, str(r.status_code))

        r = c.get(f"/api/v1/battles/{battle_id}/")
        check("GET /battles/{id}/ -> 200", r.status_code == 200, str(r.status_code))

        r = c.get(f"/api/v1/battles/?country_id={attacker.id}")
        check("GET /battles/ -> 200", r.status_code == 200, str(r.status_code))
        check("  battle in list", r.json().get("total", 0) >= 1, str(r.json().get("total")))

        # Second attack on the same enemy must be refused.
        r = c.post(f"/api/v1/countries/{attacker.id}/province-attack/",
                   data={"province_id": p_enemy.id}, content_type="application/json")
        check("  parallel battle refused", r.status_code == 400, str(r.status_code))

        r = c.get(f"/api/v1/battles/{battle_id}/report")
        check("GET /battles/{id}/report (no slash) -> 200", r.status_code == 200,
              str(r.status_code))

        r = c.post(f"/api/v1/battles/{battle_id}/command",
                   data={"command": "attack", "domain": "ground"},
                   content_type="application/json")
        check("POST /battles/{id}/command -> 200", r.status_code == 200,
              f"{r.status_code} {r.content[:160]}")
        check("  tactic recorded in orders", len(r.json().get("orders", [])) >= 1,
              str(r.json().get("orders")))

        r = c.post(f"/api/v1/battles/{battle_id}/command",
                   data={"command": "aggressive", "domain": "ground"},
                   content_type="application/json")
        check("  invalid tactic rejected", r.status_code == 400, str(r.status_code))

    # ── Auth enforcement ───────────────────────────────────────────────────
    anon = Client()
    r = anon.post(f"/api/v1/countries/{attacker.id}/collect-income/")
    check("collect-income requires auth", r.status_code == 401, str(r.status_code))
    r = anon.get(f"/api/v1/countries/{attacker.id}/commanders/")
    check("commanders requires auth", r.status_code == 401, str(r.status_code))
    # The country summary carries treasury and the income breakdown, so it
    # is private and must refuse anonymous callers.
    r = anon.get(f"/api/v1/countries/{attacker.id}/summary/")
    check("summary refuses anonymous", r.status_code in (401, 403), str(r.status_code))
    # The world map is a public board and must stay readable.
    r = anon.get(f"/api/v1/worlds/{world.id}/map/")
    check("world map stays publicly readable", r.status_code == 200, str(r.status_code))

    # ── Cleanup ────────────────────────────────────────────────────────────
    Battle = __import__("game.models", fromlist=["Battle"]).Battle
    Battle.objects.filter(world=world).delete()
    War.objects.filter(world=world).delete()
    Province.objects.filter(world=world).delete()
    Country.objects.filter(world=world).delete()
    world.delete()
    user.delete()
    user2.delete()

    # ── Report ─────────────────────────────────────────────────────────────
    failed = [r for r in results if r[0] == FAIL]
    print("\n" + "=" * 60)
    print(f"{len(results) - len(failed)}/{len(results)} checks passed")
    if failed:
        print("\nFAILURES:")
        for _, label, detail in failed:
            print(f"  - {label}: {detail}")
    print("=" * 60)
    return 1 if failed else 0


if __name__ == "__main__":
    raise SystemExit(main())
