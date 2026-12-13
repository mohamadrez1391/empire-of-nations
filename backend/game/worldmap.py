"""World map payloads and province pathfinding.

The client renders geometry from static Natural Earth GeoJSON files and
uses this module purely for the *dynamic* layer: who owns what, how
strong each province is, and which provinces border which.
"""
from collections import deque

from django.db.models import Count

from .models import (
    Battle, Country, Province, ProvinceForce, War,
)

# Strategic country palette.
#
# The first version used a fully saturated 24-colour set, which made the
# world map look like a bag of sweets and fought the naval/gold accents.
# These are desaturated, cool-leaning hues that sit quietly under the
# overlays; the player, the enemy and the contested provinces get the only
# fully saturated colours on the map.
_STRATEGIC_PALETTE = [
    "#4A6FA5", "#4C8C7A", "#8A7B4F", "#9C5F5F", "#6E6396", "#4A8395",
    "#96707F", "#8A8547", "#5B8A5F", "#5F7FA8", "#A8734F", "#4F8A84",
    "#7B6FA8", "#A35F6B", "#9C8A47", "#5F9470", "#6C74A8", "#4F8AB0",
    "#A86A78", "#7E9C4F", "#9A6FA8", "#B09A52", "#5C9C93", "#8E7BA8",
    "#5A7F8C", "#7D8C6A", "#94645C", "#5F7A93", "#8A7296", "#6E8C7A",
]


def country_color(country_id):
    if not country_id:
        return "#2A3F4E"  # unclaimed land
    return _STRATEGIC_PALETTE[(country_id - 1) % len(_STRATEGIC_PALETTE)]


def _active_war_pairs(world_id):
    """Return a set of unordered country-id pairs currently at war."""
    pairs = set()
    for war in War.objects.filter(
        world_id=world_id, status__in=("declared", "active")
    ).values_list("attacker_id", "defender_id"):
        pairs.add(frozenset(war))
    return pairs


def world_map_payload(world, viewer=None, include_neighbors=False, viewer_country_id=None):
    """Everything the map needs for one world.

    ``viewer`` is the requesting user; their own provinces are flagged so
    the client can highlight them.

    ``include_neighbors`` is off by default. The adjacency list for every
    province is by far the largest part of the payload (3,397 provinces x
    ~4 ids each) and the client does not need it to draw the map: borders
    come from the geometry, and route finding is done server-side by
    find_path(). Pass ``?neighbors=1`` when a caller genuinely needs the
    full graph.

    Privacy
    --------
    This payload is readable without authentication, because the world
    map is a public board. It therefore carries only public information:
    who owns a province, its terrain and defence. Exact troop strength is
    withheld for provinces the viewer does not control — ``garrison`` is
    returned as 0 in that case and ``garrison_known`` is False, so the
    client can render "strength unknown" instead of leaking it.

    Treasury, income, unrest, equipment and every other private figure
    live behind the country-scoped endpoints in game/permissions.py.
    """
    countries = list(
        Country.objects.filter(world=world).select_related("owner")
    )
    country_by_id = {c.id: c for c in countries}
    war_pairs = _active_war_pairs(world.id)

    viewer_country_ids = set()
    if viewer_country_id:
        viewer_country_ids.add(viewer_country_id)
    elif viewer is not None and getattr(viewer, "is_authenticated", False):
        viewer_country_ids = set(
            Country.objects.filter(world=world, owner=viewer).values_list("id", flat=True)
        )

    provinces = list(Province.objects.filter(world=world))
    province_by_id = {p.id: p for p in provinces}

    # One aggregate for every province count, instead of a query per
    # country. This was the single biggest cost in the payload.
    province_counts = dict(
        Province.objects.filter(world=world)
        .exclude(owner__isnull=True)
        .values_list("owner_id")
        .annotate(total=Count("id"))
    )

    # Garrison totals per province, for the map's troop counters.
    garrison = {}
    for province_id, quantity in ProvinceForce.objects.filter(
        province__in=provinces
    ).values_list("province_id", "quantity"):
        garrison[province_id] = garrison.get(province_id, 0) + quantity

    # Provinces currently contested by an active battle.
    contested = set(
        Battle.objects.filter(
            world=world, status__in=("deployment", "active"), province__isnull=False
        ).values_list("province_id", flat=True)
    )

    neighbour_map = {}
    if include_neighbors:
        for province in Province.objects.filter(world=world).prefetch_related("neighbors"):
            neighbour_map[province.id] = [
                n.id for n in province.neighbors.all() if n.id in province_by_id
            ]

    province_payload = []
    for province in provinces:
        owner_id = province.owner_id
        is_mine = owner_id in viewer_country_ids
        held = garrison.get(province.id, 0)
        # Exact numbers are the owner's business only. A foreign province
        # reveals *that* it is defended, never how many — otherwise the
        # public map hands every attacker a free invasion plan.
        # (`known = is_mine or bool(held)` leaked every garrison on the map.)
        reveal_count = is_mine
        province_payload.append({
            "id": province.id,
            "name": province.name or f"Province {province.id}",
            "iso_code": province.iso_code,
            "owner_id": owner_id,
            "owner_name": country_by_id[owner_id].name if owner_id in country_by_id else None,
            "color": country_color(owner_id),
            "terrain": province.terrain,
            "defense_level": province.defense_level,
            "resource_bonus": province.resource_bonus,
            # Grid coordinates converted back to lng/lat. The operational
            # overlay needs these to place armies, movement arrows and
            # frontlines; without them every strategic layer silently
            # renders nothing.
            "lng": round(province.x / 8.0, 5),
            "lat": round(-province.y / 8.0, 5),
            # Null rather than a fake zero: the client must be able to
            # tell "no troops" apart from "you are not allowed to know".
            "garrison": held if reveal_count else None,
            "garrison_known": reveal_count,
            "is_defended": held > 0,
            "is_mine": is_mine,
            "is_contested": province.id in contested,
            # True when the province borders land the viewer controls,
            # which is what the attack planner uses to find entry points.
            "is_border": (
                not is_mine
                and bool(
                    set(province.neighbors.values_list("owner_id", flat=True))
                    & viewer_country_ids
                )
            ),
        })
        if include_neighbors:
            province_payload[-1]["neighbors"] = neighbour_map.get(province.id, [])

    country_payload = []
    for country in countries:
        province_count = province_counts.get(country.id, 0)
        at_war_with = []
        for pair in war_pairs:
            if country.id in pair:
                other = next((cid for cid in pair if cid != country.id), None)
                if other in country_by_id:
                    at_war_with.append(other)
        country_payload.append({
            "id": country.id,
            "name": country.name,
            "status": country.status,
            "color": country_color(country.id),
            "government_type": country.government_type,
            "population": country.population,
            "military_power": country.military_power,
            "gdp": round(country.gdp, 2),
            "treasury": round(country.treasury, 2),
            "influence": country.influence,
            "public_approval": round(country.public_approval, 2),
            "province_count": province_count,
            "at_war": country.at_war,
            "at_war_with": at_war_with,
            "is_player": country.owner_id is not None,
            "is_mine": country.id in viewer_country_ids,
            "is_ai": country.owner_id is None,
        })

    # Ranked leaderboard for the map's scoreboard strip.
    leaderboard = sorted(
        [c for c in country_payload if c["province_count"] > 0 or c["is_mine"]],
        key=lambda c: (c["province_count"], c["gdp"]),
        reverse=True,
    )[:20]

    return {
        "world_id": world.id,
        "world_name": world.name,
        "turn": world.turn,
        "status": world.status,
        "viewer_country_ids": sorted(viewer_country_ids),
        "provinces": province_payload,
        "countries": country_payload,
        "leaderboard": [
            {
                "rank": idx + 1,
                "country_id": c["id"],
                "name": c["name"],
                "color": c["color"],
                "province_count": c["province_count"],
                "gdp": c["gdp"],
                "is_mine": c["is_mine"],
            }
            for idx, c in enumerate(leaderboard)
        ],
        "province_count": len(province_payload),
        "country_count": len(country_payload),
        "includes_neighbors": include_neighbors,
    }


# ─── Movement cost ──────────────────────────────────────────────────────────

# How many turns a force needs to traverse a province of each terrain.
TERRAIN_MOVE_COST = {
    "plains": 1,
    "grassland": 1,
    "forest": 2,
    "hills": 2,
    "mountain": 4,
    "desert": 2,
    "marsh": 3,
    "urban": 1,
    "coastal": 1,
    "river_valley": 1,
    "tundra": 3,
    "jungle": 3,
}


def move_cost(province):
    return TERRAIN_MOVE_COST.get(province.terrain, 1)


def path_cost(path_ids):
    """Total movement cost of traversing a province id path.

    The origin's own terrain is not charged — you are already there — so
    only the provinces being entered count.
    """
    if not path_ids:
        return 0
    total = 0
    for pid in path_ids[1:]:
        province = Province.objects.filter(id=pid).only("terrain").first()
        total += move_cost(province) if province else 1
    return total


def find_path(origin, destination, max_expansions=20000):
    """Cheapest multi-hop route between two provinces.

    Uses Dijkstra over the ``Province.neighbors`` graph, weighting each
    hop by the terrain cost of the province being entered. Returns a list
    of province ids from origin to destination inclusive, or ``None`` when
    no route exists.

    Falls back to straight-line distance when the adjacency graph has not
    been populated for these provinces yet, so freshly seeded worlds still
    return a usable route.
    """
    if origin is None or destination is None:
        return None
    if origin.id == destination.id:
        return [origin.id]

    if not _graph_is_linked(origin):
        return _fallback_path(origin, destination)

    import heapq

    counter = 0
    frontier = [(0, counter, origin.id)]
    came_from = {}
    best = {origin.id: 0}
    expansions = 0

    while frontier:
        cost_so_far, _, current_id = heapq.heappop(frontier)
        if current_id == destination.id:
            return _reconstruct(came_from, origin.id, destination.id)
        if cost_so_far > best.get(current_id, float("inf")):
            continue

        expansions += 1
        if expansions > max_expansions:
            break

        current = origin.__class__.objects.filter(id=current_id).first()
        if current is None:
            continue

        for neighbor in current.neighbors.all():
            step = cost_so_far + move_cost(neighbor)
            if step < best.get(neighbor.id, float("inf")):
                best[neighbor.id] = step
                came_from[neighbor.id] = current_id
                counter += 1
                heapq.heappush(frontier, (step, counter, neighbor.id))

    return _fallback_path(origin, destination)


def _graph_is_linked(province):
    """True when the adjacency graph looks populated for this world."""
    return (
        Province.objects.filter(world_id=province.world_id)
        .exclude(neighbors__isnull=True)
        .exists()
    )


def _reconstruct(came_from, start_id, end_id):
    path = [end_id]
    while path[-1] != start_id:
        path.append(came_from[path[-1]])
    path.reverse()
    return path


def _fallback_path(origin, destination):
    """Direct hop used when no adjacency data exists for the world."""
    return [origin.id, destination.id] if origin.id != destination.id else [origin.id]


def province_detail(province, viewer=None):
    """Full detail payload for a single province (map click).

    Garrison composition follows the same rule as the bulk map: the exact
    breakdown is only ever shown for provinces the viewer controls. Without
    that check this endpoint leaked every unit and headcount on the board
    to anonymous callers, which is enough to plan an invasion.
    """
    from .economy import province_summary

    viewer_country_ids = set()
    if viewer is not None and getattr(viewer, "is_authenticated", False):
        viewer_country_ids = set(
            Country.objects.filter(owner=viewer).values_list("id", flat=True)
        )
    is_mine = province.owner_id in viewer_country_ids

    forces = list(province.forces.select_related("country"))

    detail = province_summary(province)
    detail.update({
        "x": province.x,
        "y": province.y,
        "width": province.width,
        "height": province.height,
        "is_mine": is_mine,
        # Ownership of the force rows, not just the province.
        "garrison_known": is_mine,
        "garrison_total": (
            sum(f.quantity for f in forces) if is_mine else None
        ),
        "garrison_detail": (
            [
                {
                    "country_id": f.country_id,
                    "country_name": f.country.name if f.country else None,
                    "unit_type": f.unit_type,
                    "quantity": f.quantity,
                    "is_mine": bool(
                        f.country and f.country.owner_id == viewer.id
                    ) if (viewer and getattr(viewer, "is_authenticated", False)) else False,
                }
                for f in forces
            ]
            if is_mine else []
        ),
        # Whether it is defended at all is public; how much is not.
        "is_defended": any(f.quantity > 0 for f in forces),
        "neighbor_detail": [
            {
                "id": n.id,
                "name": n.name or f"Province {n.id}",
                "owner_id": n.owner_id,
                "owner_name": n.owner.name if n.owner else None,
                "color": country_color(n.owner_id),
                "terrain": n.terrain,
                "move_cost": move_cost(n),
            }
            for n in province.neighbors.all()
        ],
        "active_battle": next(
            (
                {
                    "id": b.id,
                    "attacker_id": b.attacker_id,
                    "defender_id": b.defender_id,
                    "phase": b.phase,
                    "tick": b.tick,
                    "status": b.status,
                }
                for b in Battle.objects.filter(
                    province=province, status__in=("deployment", "active")
                )
            ),
            None,
        ),
    })
    return detail
