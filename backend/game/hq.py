"""Player HQ aggregation.

Serves the account hub in one request. Every figure here is read from a
real table. Systems whose gameplay rules are not implemented yet are
reported as ``implemented: False`` with a null value, so the UI can show
an honest "not yet in play" state instead of inventing numbers.
"""
from django.db.models import Count, Q, Sum
from django.utils import timezone

from accounts.models import Notification, PlayerProgress, UserAchievement, User

from .models import (
    AllianceMembership, Battle, Country, LiveEvent, Province, ProvinceForce,
    Unit, War, World,
)


def _player_countries(user):
    return Country.objects.filter(owner=user).select_related("world")


def _world_entry(country):
    """One row per world the player holds a country in."""
    world = country.world
    forces = ProvinceForce.objects.filter(country=country)
    troops = forces.aggregate(total=Sum("quantity"))["total"] or 0
    provinces = Province.objects.filter(owner=country).count()
    wars = War.objects.filter(
        world=world, status__in=("declared", "active")
    ).filter(models_q(country))
    battles = Battle.objects.filter(
        world=world, status__in=("deployment", "active")
    ).filter(models_q(country))

    return {
        "world_id": world.id,
        "world_name": world.name,
        "world_status": world.status,
        "world_turn": world.turn,
        "country_id": country.id,
        "country_name": country.name,
        "country_status": country.status,
        "government_type": country.government_type,
        "leader_name": country.leader_name,
        # Whether the player may still pick a different country here.
        # A country is locked in as soon as it is claimed; the UI uses
        # this to hide the picker rather than to allow switching.
        "country_locked": True,
        "province_count": provinces,
        "garrisoned_troops": troops,
        "standing_units": Unit.objects.filter(country=country).aggregate(
            total=Sum("quantity"))["total"] or 0,
        "treasury": round(country.treasury, 2),
        "gdp": round(country.gdp, 2),
        "population": country.population,
        "military_power": country.military_power,
        "influence": country.influence,
        "public_approval": round(country.public_approval, 2),
        "technology_level": country.technology_level,
        "at_war": country.at_war,
        "war_exhaustion": round(country.war_exhaustion, 2),
        "active_wars": wars.count(),
        "active_battles": battles.count(),
        "alliance": _alliance_of(country),
        "last_income_at": country.last_income_at,
    }


def _alliance_of(country):
    membership = AllianceMembership.objects.filter(country=country).first()
    if membership is None:
        return None
    return {
        "id": membership.alliance_id,
        "name": membership.alliance.name,
        "role": membership.role,
    }


def models_q(country):
    from django.db.models import Q

    return Q(attacker=country) | Q(defender=country)


def playtime_seconds(user):
    """Total playtime, derived from real activity timestamps.

    The platform has no session log yet, so this measures the span from
    account creation to now rather than pretending to know active time.
    It is reported under ``measured: "account_age"`` so the UI can label it
    honestly rather than presenting it as precise playtime.
    """
    if not user.date_joined:
        return None
    delta = timezone.now() - user.date_joined
    return {
        "seconds": int(delta.total_seconds()),
        "method": "account_age",
        "precise": False,
    }


def progression(user):
    """Account progression, if the progression tables exist.

    These models back the level/XP/diamonds surface. When they are absent
    the endpoint reports them as not implemented rather than returning
    zeros that would look like real data.
    """
    progress = PlayerProgress.objects.filter(user=user).first()
    if progress is None:
        return {
            "implemented": False,
            "level": None,
            "xp": None,
            "xp_to_next": None,
            "diamonds": None,
            "soft_currency": None,
        }

    return {
        "implemented": True,
        "level": progress.level,
        "xp": progress.xp,
        "xp_to_next": progress.xp_to_next,
        "diamonds": progress.diamonds,
        "soft_currency": progress.soft_currency,
        "rank_points": progress.rank_points,
    }


def achievements(user):
    rows = UserAchievement.objects.filter(user=user).select_related("achievement")
    return {
        "unlocked": [
            {
                "id": r.achievement_id,
                "name": r.achievement.name,
                "description": r.achievement.description,
                "tier": r.achievement.tier,
                "unlocked_at": r.unlocked_at,
                "progress": r.progress,
            }
            for r in rows if r.unlocked_at is not None
        ],
        "in_progress": [
            {
                "id": r.achievement_id,
                "name": r.achievement.name,
                "progress": r.progress,
            }
            for r in rows if r.unlocked_at is None
        ],
        "implemented": True,
    }


def player_hq_payload(user):
    """The full account-hub payload."""
    countries = list(_player_countries(user))
    worlds = [_world_entry(c) for c in countries]

    # Worlds the player can still join: active, and without a country yet.
    claimed_world_ids = {c.world_id for c in countries}
    joinable = list(
        World.objects.filter(status="active")
        .exclude(id__in=claimed_world_ids)
        .annotate(
            # The filter must traverse the relation; `owner` alone would
            # be resolved against World and raise FieldError.
            player_count=Count("countries", filter=Q(countries__owner__isnull=False)),
            province_count=Count("provinces"),
        )
        .values("id", "name", "era", "status", "turn", "max_players",
                "is_private", "created_at", "player_count", "province_count")[:50]
    )

    notifications = list(
        Notification.objects.filter(user=user, is_read=False)
        .order_by("-created_at")[:20]
    )

    stats = {
        "worlds_joined": len({c.world_id for c in countries}),
        "countries_held": len(countries),
        "provinces_held": Province.objects.filter(owner__in=countries).count(),
        "total_treasury": round(sum(c.treasury for c in countries), 2),
        "total_gdp": round(sum(c.gdp for c in countries), 2),
        "total_population": sum(c.population for c in countries),
        "total_military_power": sum(c.military_power for c in countries),
        "total_troops": (
            ProvinceForce.objects.filter(country__in=countries)
            .aggregate(total=Sum("quantity"))["total"] or 0
        ),
        "active_wars": sum(w["active_wars"] for w in worlds),
        "active_battles": sum(w["active_battles"] for w in worlds),
        "battles_fought": Battle.objects.filter(
            attacker__in=countries
        ).count() + Battle.objects.filter(defender__in=countries).count(),
    }

    # Recent world activity, for the HQ feed.
    feed = list(
        LiveEvent.objects.filter(
            world_id__in={c.world_id for c in countries}
        ).order_by("-created_at")[:15]
    )

    return {
        "player": {
            "id": user.id,
            "username": user.username,
            "display_name": getattr(user, "display_name", None) or user.username,
            "email": getattr(user, "email", None),
            "is_superuser": user.is_superuser,
            "date_joined": user.date_joined,
            "last_login": user.last_login,
            "language": getattr(user, "language", "en"),
        },
        "progression": progression(user),
        "playtime": playtime_seconds(user),
        "stats": stats,
        "worlds": worlds,
        "joinable_worlds": joinable,
        "notifications": [
            {
                "id": n.id,
                "category": n.category,
                "title": n.title,
                "body": n.body,
                "created_at": n.created_at,
            }
            for n in notifications
        ],
        "unread_notifications": len(notifications),
        "achievements": achievements(user),
        "feed": [
            {
                "id": e.id,
                "category": e.category,
                "message": e.message,
                "created_at": e.created_at,
            }
            for e in feed
        ],
    }
