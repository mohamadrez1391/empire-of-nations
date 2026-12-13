"""Diplomatic chamber tests.

Covers the three functions and, more importantly, the rules that keep the
chamber private: only the recipient may answer, an answer is final, a
negotiation between two other players must be invisible, and no player
may read another player's chamber.

Run with:  venv\\Scripts\\python.exe test_diplomatic_chamber.py
"""
import os
import sys
import django

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
os.environ.setdefault("DJANGO_SETTINGS_MODULE", "empire.settings")
django.setup()

from django.contrib.auth import get_user_model
from rest_framework.test import APIClient

from game.models import Country, DiplomaticDocument, World

PASS, FAIL = 0, 0
FAILURES = []


def check(label, condition, detail=""):
    global PASS, FAIL
    if condition:
        PASS += 1
        print(f"  ok   {label}")
    else:
        FAIL += 1
        FAILURES.append(f"{label} {detail}")
        print(f"  FAIL {label} {detail}")


def client_for(user):
    c = APIClient()
    c.force_authenticate(user=user)
    return c


def section(title):
    print(f"\n{title}")
    print("-" * len(title))


def main():
    User = get_user_model()

    # Fresh, isolated world so the test never touches production data.
    world = World.objects.create(name="Chamber Test World", status="paused", turn=1)

    alice = User.objects.create_user(username="dc_alice", password="pw-alice-123")
    bob = User.objects.create_user(username="dc_bob", password="pw-bob-123")
    eve = User.objects.create_user(username="dc_eve", password="pw-eve-123")

    a = Country.objects.create(world=world, name="Testland", owner=alice, influence=50)
    b = Country.objects.create(world=world, name="Otherside", owner=bob, influence=40)
    c = Country.objects.create(world=world, name="Thirdparty", owner=eve, influence=30)
    ai = Country.objects.create(world=world, name="Neutralia", owner=None, influence=10)

    ca, cb, cc = client_for(alice), client_for(bob), client_for(eve)

    section("Chamber opens with real data")
    r = ca.get(f"/api/v1/countries/{a.id}/diplomacy/chamber/")
    check("chamber 200", r.status_code == 200, r.status_code)
    body = r.json()
    check("returns our nation", body["country"]["name"] == "Testland")
    check("lists every other nation as a partner",
          {p["name"] for p in body["partners"]} == {"Otherside", "Thirdparty", "Neutralia"},
          [p["name"] for p in body["partners"]])
    check("AI nation is labelled", any(p["is_ai"] for p in body["partners"]))
    check("presets are served", len(body["presets"]) >= 5)
    check("statement types are served", len(body["statement_types"]) >= 4)
    check("starts with no documents",
          body["counts"]["negotiations"] == 0 and body["counts"]["statements"] == 0)

    section("Anonymous and cross-player access is refused")
    anon = APIClient()
    check("anonymous chamber 401", anon.get(f"/api/v1/countries/{a.id}/diplomacy/chamber/").status_code == 401)
    r = cc.get(f"/api/v1/countries/{a.id}/diplomacy/chamber/")
    check("other player cannot open my chamber", r.status_code == 404, r.status_code)
    r = cc.post(f"/api/v1/countries/{a.id}/diplomacy/negotiations/",
                {"recipient_id": b.id, "subject": "x", "body": "y"}, format="json")
    check("other player cannot send as my nation", r.status_code == 404, r.status_code)

    section("Negotiations persist and are readable")
    r = ca.post(f"/api/v1/countries/{a.id}/diplomacy/negotiations/", {
        "recipient_id": b.id,
        "subject": "Trade Framework",
        "body": "We propose reduced tariffs.",
        "terms": [{"label": "Duration", "detail": "Five years"}],
        "location": "The Diplomatic Chamber",
    }, format="json")
    check("negotiation created 201", r.status_code == 201, r.status_code)
    negotiation = r.json()
    check("stored as open", negotiation["status"] == "open")
    check("recipient recorded", negotiation["recipient"]["name"] == "Otherside")
    check("terms persisted", negotiation["terms"][0]["label"] == "Duration")
    check("flagged as answerable for us? no — we are the sender",
          negotiation["can_respond"] is False and negotiation["is_sender"] is True)
    check("persisted in the database",
          DiplomaticDocument.objects.filter(id=negotiation["id"]).count() == 1)

    r = cb.get(f"/api/v1/countries/{b.id}/diplomacy/chamber/")
    check("recipient sees it in their chamber",
          any(d["id"] == negotiation["id"] for d in r.json()["negotiations"]))
    check("recipient can answer it",
          any(d["can_respond"] for d in r.json()["negotiations"]))
    check("open_received counted", r.json()["counts"]["open_received"] == 1)

    section("Only the recipient may answer")
    r = ca.post(f"/api/v1/diplomacy/documents/{negotiation['id']}/",
                {"action": "respond", "accept": True}, format="json")
    check("sender cannot accept their own negotiation", r.status_code == 400, r.status_code)

    r = cc.post(f"/api/v1/diplomacy/documents/{negotiation['id']}/",
                {"action": "respond", "accept": True}, format="json")
    check("a third party cannot answer it", r.status_code == 404, r.status_code)

    section("Answers are final")
    r = cb.post(f"/api/v1/diplomacy/documents/{negotiation['id']}/", {
        "action": "respond", "accept": True, "response_body": "Agreed.",
    }, format="json")
    check("recipient accepted 200", r.status_code == 200, r.status_code)
    check("status is accepted", r.json()["status"] == "accepted")
    check("answer persisted", r.json()["response_body"] == "Agreed.")
    check("responded_at recorded", r.json()["responded_at"] is not None)

    r = cb.post(f"/api/v1/diplomacy/documents/{negotiation['id']}/",
                {"action": "respond", "accept": False}, format="json")
    check("cannot answer twice", r.status_code == 400, r.status_code)
    check("status unchanged after the second attempt",
          DiplomaticDocument.objects.get(id=negotiation["id"]).status == "accepted")

    section("Withdrawing is the sender's, and only while open")
    r = ca.post(f"/api/v1/countries/{a.id}/diplomacy/negotiations/", {
        "recipient_id": b.id, "subject": "Second", "body": "More talks.",
    }, format="json")
    second = r.json()
    r = cb.post(f"/api/v1/diplomacy/documents/{second['id']}/",
                {"action": "withdraw"}, format="json")
    check("recipient cannot withdraw", r.status_code == 400, r.status_code)
    r = ca.post(f"/api/v1/diplomacy/documents/{second['id']}/",
                {"action": "withdraw"}, format="json")
    check("sender can withdraw 200", r.status_code == 200, r.status_code)
    check("status is withdrawn", r.json()["status"] == "withdrawn")
    r = ca.post(f"/api/v1/diplomacy/documents/{second['id']}/",
                {"action": "withdraw"}, format="json")
    check("cannot withdraw twice", r.status_code == 400, r.status_code)

    section("Private negotiations stay private")
    r = cc.get(f"/api/v1/countries/{c.id}/diplomacy/chamber/")
    check("third party's chamber excludes it",
          not any(d["id"] == negotiation["id"] for d in r.json()["negotiations"]))
    r = cc.get(f"/api/v1/diplomacy/documents/{negotiation['id']}/")
    check("third party cannot read it directly (404)", r.status_code == 404, r.status_code)
    r = ca.get(f"/api/v1/countries/{a.id}/diplomacy/documents/")
    check("sender still has it in their history",
          any(d["id"] == negotiation["id"] for d in r.json()))

    section("Statements are published, never answerable")
    r = ca.post(f"/api/v1/countries/{a.id}/diplomacy/statements/", {
        "subject": "Declaration of Sovereignty", "body": "We affirm our borders.",
    }, format="json")
    check("broadcast statement created 201", r.status_code == 201, r.status_code)
    broadcast = r.json()
    check("broadcast has no recipient", broadcast["recipient"] is None)
    check("broadcast is public", broadcast["is_public"] is True)
    check("statement is published, not open", broadcast["status"] == "published")
    check("statement is not answerable", broadcast["can_respond"] is False)

    r = cb.post(f"/api/v1/diplomacy/documents/{broadcast['id']}/",
                {"action": "respond", "accept": True}, format="json")
    check("nobody can answer a statement", r.status_code == 400, r.status_code)
    r = ca.post(f"/api/v1/diplomacy/documents/{broadcast['id']}/",
                {"action": "withdraw"}, format="json")
    check("a published statement cannot be withdrawn", r.status_code == 400, r.status_code)

    r = cc.get(f"/api/v1/countries/{c.id}/diplomacy/chamber/")
    check("broadcast reaches every nation",
          any(d["id"] == broadcast["id"] for d in r.json()["statements"]))

    section("A directed statement is private to the two parties")
    r = ca.post(f"/api/v1/countries/{a.id}/diplomacy/statements/", {
        "subject": "Between us", "body": "A private word.",
        "recipient_id": b.id, "is_public": True,
    }, format="json")
    directed = r.json()
    check("directed statement created 201", r.status_code == 201, r.status_code)
    check("addressing a nation forces it private", directed["is_public"] is False)
    r = cc.get(f"/api/v1/countries/{c.id}/diplomacy/chamber/")
    check("third party does not see it",
          not any(d["id"] == directed["id"] for d in r.json()["statements"]))
    r = cb.get(f"/api/v1/countries/{b.id}/diplomacy/chamber/")
    check("addressed nation does see it",
          any(d["id"] == directed["id"] for d in r.json()["statements"]))

    section("The combined record holds both kinds")
    r = ca.get(f"/api/v1/countries/{a.id}/diplomacy/documents/")
    kinds = {d["kind"] for d in r.json()}
    check("record contains both kinds", kinds == {"negotiation", "statement"}, kinds)
    check("record is newest first",
          [d["created_at"] for d in r.json()] == sorted(
              [d["created_at"] for d in r.json()], reverse=True))
    r = ca.get(f"/api/v1/countries/{a.id}/diplomacy/documents/?kind=negotiation")
    check("record filters by kind", {d["kind"] for d in r.json()} == {"negotiation"})
    r = ca.get(f"/api/v1/countries/{a.id}/diplomacy/documents/?kind=nonsense")
    check("unknown kind rejected", r.status_code == 400, r.status_code)

    section("Input is validated")
    r = ca.post(f"/api/v1/countries/{a.id}/diplomacy/negotiations/",
                {"subject": "No recipient", "body": "x"}, format="json")
    check("negotiation without a recipient refused", r.status_code == 400, r.status_code)
    r = ca.post(f"/api/v1/countries/{a.id}/diplomacy/negotiations/",
                {"recipient_id": a.id, "subject": "Self", "body": "x"}, format="json")
    check("cannot negotiate with yourself", r.status_code == 400, r.status_code)
    r = ca.post(f"/api/v1/countries/{a.id}/diplomacy/negotiations/",
                {"recipient_id": 999999, "subject": "Ghost", "body": "x"}, format="json")
    check("unknown recipient refused", r.status_code == 400, r.status_code)
    r = ca.post(f"/api/v1/countries/{a.id}/diplomacy/statements/",
                {"subject": "", "body": "no headline"}, format="json")
    check("statement without a headline refused", r.status_code == 400, r.status_code)
    r = ca.post(f"/api/v1/countries/{a.id}/diplomacy/statements/",
                {"subject": "No body", "body": "  "}, format="json")
    check("statement without a body refused", r.status_code == 400, r.status_code)

    r = ca.post(f"/api/v1/countries/{a.id}/diplomacy/negotiations/", {
        "recipient_id": b.id, "subject": "Overlong",
        "body": "x" * 9000,
        "terms": [{"label": f"L{i}", "detail": "d"} for i in range(40)],
    }, format="json")
    check("over-long body is truncated, not rejected", r.status_code == 201, r.status_code)
    check("body capped at 4000", len(r.json()["body"]) == 4000)
    check("terms capped at 12", len(r.json()["terms"]) == 12, len(r.json()["terms"]))

    # Clean up the isolated world.
    world.delete()
    User.objects.filter(username__in=["dc_alice", "dc_bob", "dc_eve"]).delete()

    print("\n" + "=" * 60)
    print(f"  {PASS} passed, {FAIL} failed")
    if FAILURES:
        for f in FAILURES:
            print(f"  - {f}")
    print("=" * 60)
    return 1 if FAIL else 0


if __name__ == "__main__":
    sys.exit(main())
