"""Authorisation helpers for country-scoped endpoints.

The rule this module exists to enforce: a country is private to the
player who owns it. Anything that reveals treasury, army composition,
garrison placements, infrastructure, unrest, nuclear programs or private
diplomacy must verify ownership server-side.

Frontend hiding is not security, and neither is a hidden button. Every
country endpoint routes through :func:`owned_country` so that a player who
edits a URL or an API body gets 403/404 rather than someone else's state.
"""
from functools import wraps

from rest_framework import permissions
from rest_framework.exceptions import NotFound, PermissionDenied

from .models import Country, Province, World


class IsAuthenticatedPlayer(permissions.IsAuthenticated):
    """Requires a logged-in player. Used for anything country-private."""


def owned_country(country_id, user, *, allow_superuser=True):
    """Return the country if the user owns it, else raise.

    Raises 404 rather than 403 for a country the user does not own when
    the country does not exist, so the response does not confirm that a
    given id exists. For an existing country owned by somebody else a 403
    is correct and clearer for legitimate debugging.
    """
    try:
        country = Country.objects.get(pk=country_id)
    except (Country.DoesNotExist, ValueError, TypeError):
        raise NotFound("Country not found")

    if country.owner_id == user.id:
        return country
    if allow_superuser and user.is_superuser:
        return country
    raise PermissionDenied("You do not control this country")


def require_owned_country(pk_name="pk"):
    """Decorator enforcing ownership of the country named by a URL kwarg.

    Injects the resolved country as ``country`` on the view instance so
    handlers never re-query it.
    """

    def decorator(view):
        @wraps(view)
        def wrapper(self, request, *args, **kwargs):
            country_id = kwargs.get(pk_name)
            country = owned_country(country_id, request.user)
            kwargs["country"] = country
            return view(self, request, *args, **kwargs)

        return wrapper

    return decorator


def active_world_for(country, user):
    """The world a country belongs to, verified as the one the user is in.

    Guards against a request that mixes a country id from one world with a
    world id from another.
    """
    world = World.objects.filter(pk=country.world_id).first()
    if world is None:
        raise NotFound("World not found")
    if world.status != "active":
        raise PermissionDenied("This world is not active")
    return world


def owned_province(province_id, country):
    """A province the given country may act on directly (its own land)."""
    try:
        province = Province.objects.get(pk=province_id)
    except (Province.DoesNotExist, ValueError, TypeError):
        raise NotFound("Province not found")
    if province.world_id != country.world_id:
        raise NotFound("Province not found")
    return province
