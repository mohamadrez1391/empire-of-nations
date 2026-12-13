"""Diplomatic chamber logic.

Three functions, and only three:

* **Negotiations** — a directed proposal one nation can answer.
* **Official statements** — a declaration, broadcast or directed.
* **Documents** — reading the history of both.

Every rule lives here rather than in the view so the transitions are
validatable in one place:

* only the recipient may answer a negotiation, and only while it is open;
* an answer can be given once and never edited afterwards;
* a statement is never answerable, broadcast or not;
* a player may only see documents they sent, received, or that are public;
* withdrawing is only possible by the sender, and only while open.
"""
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from .models import Country, DiplomaticDocument, World

# Term templates offered in the chamber. These are the *shapes* a player
# can fill in; the submitted document stores whatever the player wrote.
NEGOTIATION_PRESETS = [
    {
        "key": "non_aggression",
        "title": "Non-Aggression Pact",
        "preamble": "The undersigned commit to a formal non-aggression pact.",
        "terms": [
            {"label": "Duration", "detail": "Ten years, renewable"},
            {"label": "Mutual assurance", "detail": "Neither party will open hostilities"},
            {"label": "Hotline", "detail": "Direct diplomatic channel remains open"},
        ],
    },
    {
        "key": "trade_agreement",
        "title": "Trade Agreement",
        "preamble": "The undersigned agree to a bilateral trade framework.",
        "terms": [
            {"label": "Tariff reduction", "detail": "Mutual reduction on scheduled goods"},
            {"label": "Transit rights", "detail": "Overland and maritime passage guaranteed"},
            {"label": "Duration", "detail": "Five years"},
        ],
    },
    {
        "key": "peace",
        "title": "Peace Terms",
        "preamble": "The undersigned propose terms to conclude hostilities.",
        "terms": [
            {"label": "Ceasefire", "detail": "Immediate and unconditional"},
            {"label": "Withdrawal", "detail": "Forces withdraw to prior positions"},
            {"label": "Reparations", "detail": "To be agreed separately"},
        ],
    },
    {
        "key": "alliance",
        "title": "Alliance Proposal",
        "preamble": "The undersigned propose a formal defensive alliance.",
        "terms": [
            {"label": "Mutual defence", "detail": "An attack on one is an attack on both"},
            {"label": "Command structure", "detail": "Joint operational command"},
            {"label": "Duration", "detail": "Twenty years"},
        ],
    },
    {
        "key": "embargo",
        "title": "Economic Embargo",
        "preamble": "The undersigned propose coordinated economic measures.",
        "terms": [
            {"label": "Scope", "detail": "All trade in scheduled goods"},
            {"label": "Duration", "detail": "Until compliance is demonstrated"},
            {"label": "Review", "detail": "Quarterly"},
        ],
    },
    {
        "key": "open_ended",
        "title": "Bilateral Understanding",
        "preamble": "The undersigned wish to record a bilateral understanding.",
        "terms": [],
    },
]

STATEMENT_TYPES = [
    {
        "key": "declaration",
        "title": "Declaration",
        "preamble": "A formal declaration issued to the world.",
    },
    {
        "key": "ultimatum",
        "title": "Ultimatum",
        "preamble": "A final warning before further measures.",
    },
    {
        "key": "reassurance",
        "title": "Reassurance",
        "preamble": "A public assurance of intent.",
    },
    {
        "key": "denouncement",
        "title": "Denouncement",
        "preamble": "A public condemnation of another nation's actions.",
    },
    {
        "key": "proclamation",
        "title": "Proclamation",
        "preamble": "A proclamation on matters of national policy.",
    },
]

MAX_SUBJECT = 200
MAX_BODY = 4000
MAX_TERMS = 12
MAX_DOCUMENTS_RETURNED = 200


def _clean_terms(raw):
    """Normalise proposed terms into a bounded list of clean strings."""
    if not isinstance(raw, list):
        return []
    out = []
    for item in raw[:MAX_TERMS]:
        if isinstance(item, str):
            label, detail = "", item
        elif isinstance(item, dict):
            label = str(item.get("label", ""))[:80]
            detail = str(item.get("detail", ""))[:200]
        else:
            continue
        label = label.strip()
        detail = detail.strip()
        if not label and not detail:
            continue
        out.append({"label": label, "detail": detail})
    return out


def _clean_text(value, limit):
    return str(value or "").strip()[:limit]


def available_partners(country):
    """Countries this player may open a negotiation with.

    Every other nation in the world is a valid partner. Relations and
    at-war state are reported alongside so the chamber can label them,
    but nothing is filtered out — the player may open talks with anyone.
    """
    from .models import DiplomaticRelation

    relations = {
        (r.source_id, r.target_id): r
        for r in DiplomaticRelation.objects.filter(
            Q(source=country) | Q(target=country)
        )
    }

    others = Country.objects.filter(world_id=country.world_id).exclude(id=country.id)
    out = []
    for other in others.select_related("owner"):
        forward = relations.get((country.id, other.id))
        reverse = relations.get((other.id, country.id))
        relation = forward or reverse
        out.append({
            "id": other.id,
            "name": other.name,
            "government_type": other.government_type,
            "is_player": other.owner_id is not None,
            "is_ai": other.owner_id is None,
            "at_war": other.at_war,
            "relation": relation.relation_type if relation else "neutral",
            "relation_status": relation.status if relation else None,
            "influence": other.influence,
        })
    out.sort(key=lambda c: (c["at_war"], -c["influence"], c["name"]))
    return out


@transaction.atomic
def create_negotiation(sender, recipient, subject, body, terms, location=""):
    """Place a negotiation on the table for another nation."""
    if recipient is None:
        raise ValueError("Choose a nation to negotiate with.")
    if recipient.world_id != sender.world_id:
        raise ValueError("That nation is not in your world.")
    if recipient.id == sender.id:
        raise ValueError("You cannot negotiate with yourself.")

    subject = _clean_text(subject, MAX_SUBJECT)
    body = _clean_text(body, MAX_BODY)
    if not subject:
        raise ValueError("A negotiation needs a subject.")
    if not body:
        raise ValueError("A negotiation needs a body.")

    # One open negotiation per pair per subject would be spammy, so the
    # cap is on concurrent open negotiations between the same two nations.
    open_count = DiplomaticDocument.objects.filter(
        kind="negotiation", status="open",
        sender=sender, recipient=recipient,
    ).count()
    if open_count >= 5:
        raise ValueError("You already have five open negotiations with that nation.")

    return DiplomaticDocument.objects.create(
        world_id=sender.world_id,
        kind="negotiation",
        status="open",
        sender=sender,
        recipient=recipient,
        subject=subject,
        body=body,
        terms=_clean_terms(terms),
        location=_clean_text(location, 100),
    )


@transaction.atomic
def create_statement(sender, subject, body, location="", is_public=True, recipient=None):
    """Publish a statement to the world, or direct one at a nation."""
    subject = _clean_text(subject, MAX_SUBJECT)
    body = _clean_text(body, MAX_BODY)
    if not subject:
        raise ValueError("A statement needs a headline.")
    if not body:
        raise ValueError("A statement needs a text.")

    if recipient is not None:
        if recipient.world_id != sender.world_id:
            raise ValueError("That nation is not in your world.")
        if recipient.id == sender.id:
            raise ValueError("You cannot address a statement to yourself.")
        is_public = False

    return DiplomaticDocument.objects.create(
        world_id=sender.world_id,
        kind="statement",
        # A statement is never answerable, so it is published on arrival.
        status="published",
        sender=sender,
        recipient=recipient,
        subject=subject,
        body=body,
        location=_clean_text(location, 100),
        is_public=is_public,
    )


@transaction.atomic
def respond_to_document(document, responder, accept, response_body=""):
    """Answer an open negotiation. Only the recipient may do this, once."""
    if not document.is_answerable:
        raise ValueError("This document cannot be answered.")
    if document.recipient_id != responder.id:
        raise ValueError("Only the receiving nation may respond.")
    if document.status != "open":
        raise ValueError("This negotiation has already been answered.")

    document.status = "accepted" if accept else "declined"
    document.response_body = _clean_text(response_body, MAX_BODY)
    document.responded_at = timezone.now()
    document.save(update_fields=["status", "response_body", "responded_at", "updated_at"])
    return document


@transaction.atomic
def withdraw_document(document, country):
    """Sender pulls back a negotiation that has not been answered."""
    if document.kind != "negotiation":
        raise ValueError("A published statement cannot be withdrawn.")
    if document.sender_id != country.id:
        raise ValueError("Only the sending nation may withdraw.")
    if document.status != "open":
        raise ValueError("This negotiation has already been answered.")

    document.status = "withdrawn"
    document.save(update_fields=["status", "updated_at"])
    return document


def visible_documents(country, kind=None, limit=MAX_DOCUMENTS_RETURNED):
    """Everything the player may read.

    Sent + received + public. Anything else in the world is invisible,
    which is what keeps private negotiations between two other players
    out of a third party's chamber.
    """
    qs = DiplomaticDocument.objects.filter(
        Q(sender=country) | Q(recipient=country) | Q(is_public=True, world_id=country.world_id)
    ).select_related("sender", "recipient", "world")

    if kind:
        qs = qs.filter(kind=kind)

    return list(qs.order_by("-created_at")[:limit])


def document_payload(document, viewer_country):
    """Serialised document, annotated with the viewer's relationship to it."""
    is_sender = document.sender_id == viewer_country.id
    is_recipient = document.recipient_id == viewer_country.id

    return {
        "id": document.id,
        "kind": document.kind,
        "status": document.status,
        "subject": document.subject,
        "body": document.body,
        "location": document.location,
        "terms": document.terms or [],
        "is_public": document.is_public,
        "created_at": document.created_at,
        "responded_at": document.responded_at,
        "response_body": document.response_body,
        "sender": {
            "id": document.sender_id,
            "name": document.sender.name,
            "government_type": document.sender.government_type,
            "influence": document.sender.influence,
        },
        "recipient": None if document.recipient_id is None else {
            "id": document.recipient_id,
            "name": document.recipient.name,
            "government_type": document.recipient.government_type,
            "influence": document.recipient.influence,
        },
        "world_id": document.world_id,
        # Viewer's relationship, used to decide which actions to show.
        "is_sender": is_sender,
        "is_recipient": is_recipient,
        "can_respond": document.is_answerable and is_recipient,
        "can_withdraw": (
            document.kind == "negotiation"
            and document.status == "open"
            and is_sender
        ),
    }


def chamber_payload(country):
    """One request that fills the whole chamber.

    Returns the partner list, the two document feeds and the open counts,
    so the client does not need three round trips to draw the first frame.
    """
    negotiations = [
        document_payload(d, country)
        for d in visible_documents(country, kind="negotiation")
    ]
    statements = [
        document_payload(d, country)
        for d in visible_documents(country, kind="statement")
    ]

    return {
        "country": {
            "id": country.id,
            "name": country.name,
            "government_type": country.government_type,
            "leader_name": country.leader_name,
            "influence": country.influence,
            "at_war": country.at_war,
        },
        "world_id": country.world_id,
        "partners": available_partners(country),
        "negotiations": negotiations,
        "statements": statements,
        "counts": {
            "negotiations": len(negotiations),
            "statements": len(statements),
            "awaiting_response": sum(
                1 for d in negotiations if d["status"] == "open"
            ),
            "open_received": sum(
                1 for d in negotiations
                if d["is_recipient"] and d["status"] == "open"
            ),
        },
        "presets": NEGOTIATION_PRESETS,
        "statement_types": STATEMENT_TYPES,
    }
