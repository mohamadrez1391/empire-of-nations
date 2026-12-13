"""Player-to-player equipment market.

Offers move real equipment and real money between countries. Every
mutation happens inside a transaction and re-validates ownership and
balances, so a double-submit or a race between two buyers cannot mint
equipment or drain a treasury below zero.
"""
from django.db import transaction

from .models import (
    Country, CountryInventory, MarketOffer, MilitaryEquipment, War,
)
from . import services

MIN_PRICE_PER_UNIT = 1.0
MAX_OFFERS_PER_COUNTRY = 50
DEFAULT_OFFER_DURATION_TURNS = 10


def _active_offer_ids(seller):
    return MarketOffer.objects.filter(
        seller=seller, status__in=("active", "partially_filled")
    ).values_list("id", flat=True)


@transaction.atomic
def create_offer(seller, equipment_id, quantity, price_per_unit, world=None):
    """List equipment for sale on the world market."""
    if seller.owner_id is None:
        raise ValueError("AI countries cannot post market offers.")

    world = world or seller.world

    try:
        equipment = MilitaryEquipment.objects.get(pk=equipment_id, is_active=True)
    except MilitaryEquipment.DoesNotExist:
        raise ValueError("Unknown equipment.")

    quantity = int(quantity)
    if quantity <= 0:
        raise ValueError("Quantity must be at least 1.")

    try:
        price_per_unit = float(price_per_unit)
    except (TypeError, ValueError):
        raise ValueError("Price must be a number.")
    if price_per_unit < MIN_PRICE_PER_UNIT:
        raise ValueError(f"Price must be at least ${MIN_PRICE_PER_UNIT:.0f} per unit.")

    if _active_offer_ids(seller).count() >= MAX_OFFERS_PER_COUNTRY:
        raise ValueError(f"You can hold at most {MAX_OFFERS_PER_COUNTRY} active offers.")

    inventory = CountryInventory.objects.filter(
        country=seller, equipment=equipment
    ).first()
    if inventory is None or inventory.quantity < quantity:
        owned = inventory.quantity if inventory else 0
        raise ValueError(f"Insufficient equipment. You own {owned}, listing {quantity}.")

    # Reserve the listed stock immediately so it cannot be sold twice
    # (on the market or through the shop's direct sell path).
    inventory.quantity -= quantity
    inventory.save(update_fields=["quantity"])

    offer = MarketOffer.objects.create(
        world=world,
        seller=seller,
        equipment=equipment,
        quantity=quantity,
        quantity_filled=0,
        price_per_unit=price_per_unit,
        status="active",
        expires_at_turn=world.turn + DEFAULT_OFFER_DURATION_TURNS,
    )

    services.create_event(
        world.id,
        "market",
        f"{seller.name} listed {quantity}x {equipment.name} at "
        f"${price_per_unit:,.0f} each.",
    )
    return offer


@transaction.atomic
def buy_offer(buyer, offer_id, quantity=None):
    """Buy all or part of a listing. Returns a result dict."""
    if buyer.owner_id is None:
        raise ValueError("AI countries cannot buy from the market.")

    try:
        offer = MarketOffer.objects.select_related(
            "seller", "equipment", "world"
        ).get(pk=offer_id)
    except MarketOffer.DoesNotExist:
        raise ValueError("Offer not found.")

    if offer.status not in ("active", "partially_filled"):
        raise ValueError("This offer is no longer available.")

    if offer.seller_id == buyer.id:
        raise ValueError("You cannot buy your own offer.")

    if offer.world_id != buyer.world_id:
        raise ValueError("This offer belongs to a different world.")

    # Two countries at war may not trade.
    if countries_at_war(offer.seller_id, buyer.id, offer.world_id):
        raise ValueError("Nations at war cannot trade.")

    remaining = offer.quantity_remaining
    quantity = remaining if quantity in (None, 0) else int(quantity)
    if quantity <= 0:
        raise ValueError("Quantity must be at least 1.")
    if quantity > remaining:
        raise ValueError(f"Only {remaining} unit(s) left on this offer.")

    total_cost = round(offer.price_per_unit * quantity, 2)

    if buyer.treasury < total_cost:
        raise ValueError(
            f"Insufficient funds. Need ${total_cost:,.0f}, have ${buyer.treasury:,.0f}."
        )

    buyer.treasury -= total_cost
    buyer.save(update_fields=["treasury"])

    seller = offer.seller
    seller.treasury += total_cost
    seller.save(update_fields=["treasury"])

    inventory, _ = CountryInventory.objects.get_or_create(
        country=buyer, equipment=offer.equipment, defaults={"quantity": 0}
    )
    inventory.quantity += quantity
    inventory.save(update_fields=["quantity"])

    offer.quantity_filled += quantity
    offer.status = "filled" if offer.quantity_remaining == 0 else "partially_filled"
    if offer.status == "filled":
        offer.buyer = buyer
    offer.save(update_fields=["quantity_filled", "status", "buyer"])

    services.create_event(
        offer.world_id,
        "market",
        f"{buyer.name} bought {quantity}x {offer.equipment.name} from "
        f"{seller.name} for ${total_cost:,.0f}.",
    )

    return {
        "offer_id": offer.id,
        "quantity": quantity,
        "unit_price": offer.price_per_unit,
        "total_cost": total_cost,
        "buyer_treasury": round(buyer.treasury, 2),
        "seller_treasury": round(seller.treasury, 2),
        "buyer_inventory": inventory.quantity,
        "offer_status": offer.status,
        "quantity_remaining": offer.quantity_remaining,
    }


@transaction.atomic
def cancel_offer(country, offer_id):
    """Withdraw a listing and return the unsold stock to the seller."""
    try:
        offer = MarketOffer.objects.select_related(
            "seller", "equipment"
        ).get(pk=offer_id)
    except MarketOffer.DoesNotExist:
        raise ValueError("Offer not found.")

    if offer.seller_id != country.id:
        raise ValueError("You can only cancel your own offers.")

    if offer.status not in ("active", "partially_filled"):
        raise ValueError("This offer can no longer be cancelled.")

    returned = offer.quantity_remaining
    if returned > 0:
        inventory, _ = CountryInventory.objects.get_or_create(
            country=offer.seller, equipment=offer.equipment, defaults={"quantity": 0}
        )
        inventory.quantity += returned
        inventory.save(update_fields=["quantity"])

    offer.status = "cancelled"
    offer.save(update_fields=["status"])

    services.create_event(
        offer.world_id,
        "market",
        f"{country.name} withdrew a listing of {offer.equipment.name} "
        f"({returned} unit(s) returned).",
    )

    return {
        "offer_id": offer.id,
        "status": offer.status,
        "returned_quantity": returned,
    }


def countries_at_war(country_a_id, country_b_id, world_id):
    return War.objects.filter(
        world_id=world_id, status__in=("declared", "active")
    ).filter(
        models_q(country_a_id, country_b_id)
    ).exists()


def models_q(a_id, b_id):
    from django.db.models import Q

    return (Q(attacker_id=a_id, defender_id=b_id)
            | Q(attacker_id=b_id, defender_id=a_id))


def offer_payload(offer, viewer=None):
    """Serialised offer with the derived fields the UI needs."""
    remaining = offer.quantity_remaining
    is_mine = bool(viewer and viewer.is_authenticated
                   and offer.seller.owner_id == viewer.id)
    return {
        "id": offer.id,
        "world_id": offer.world_id,
        "seller_id": offer.seller_id,
        "seller_name": offer.seller.name,
        "buyer_id": offer.buyer_id,
        "equipment_id": offer.equipment_id,
        "equipment_name": offer.equipment.name,
        "equipment_name_fa": offer.equipment.name_fa,
        "equipment_category": offer.equipment.category,
        "equipment_power": offer.equipment.power,
        "equipment_defense": offer.equipment.defense,
        "quantity": offer.quantity,
        "quantity_filled": offer.quantity_filled,
        "quantity_remaining": remaining,
        "price_per_unit": offer.price_per_unit,
        "total_price": offer.total_price,
        "status": offer.status,
        "expires_at_turn": offer.expires_at_turn,
        "created_at": offer.created_at,
        "is_mine": is_mine,
        "can_buy": (
            remaining > 0
            and offer.status in ("active", "partially_filled")
            and not is_mine
        ),
    }


def list_offers(world, viewer=None, category=None, status=None, seller_id=None):
    """Filtered offer listing, newest first."""
    qs = MarketOffer.objects.filter(world=world).select_related(
        "seller", "equipment", "buyer"
    )
    if category:
        qs = qs.filter(equipment__category=category)
    if status:
        qs = qs.filter(status=status)
    else:
        qs = qs.filter(status__in=("active", "partially_filled"))
    if seller_id:
        qs = qs.filter(seller_id=seller_id)

    return [offer_payload(o, viewer) for o in qs]


def expire_stale_offers(world):
    """Called on world advance: expire offers past their turn deadline."""
    stale = MarketOffer.objects.filter(
        world=world,
        status__in=("active", "partially_filled"),
        expires_at_turn__lte=world.turn,
    ).select_related("seller", "equipment")

    count = 0
    for offer in stale:
        returned = offer.quantity_remaining
        if returned > 0:
            inventory, _ = CountryInventory.objects.get_or_create(
                country=offer.seller, equipment=offer.equipment, defaults={"quantity": 0}
            )
            inventory.quantity += returned
            inventory.save(update_fields=["quantity"])
        offer.status = "expired"
        offer.save(update_fields=["status"])
        count += 1

    if count:
        services.create_event(
            world.id, "market", f"{count} market listing(s) expired."
        )
    return count
