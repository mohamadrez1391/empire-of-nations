"""Game models - Django ORM."""
from django.db import models
from django.conf import settings


class World(models.Model):
    STATUS_CHOICES = [
        ('draft', 'Draft'),
        ('active', 'Active'),
        ('completed', 'Completed'),
        ('paused', 'Paused'),
    ]
    name = models.CharField(max_length=100)
    era = models.CharField(max_length=20, default='modern')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='draft')
    description = models.TextField(blank=True, default='')
    max_players = models.IntegerField(default=0)
    turn = models.IntegerField(default=0)
    speed = models.IntegerField(default=1)
    is_private = models.BooleanField(default=False)
    game_start_hour = models.IntegerField(default=9)   # game day start (Iran time, 0-23)
    game_end_hour = models.IntegerField(default=3)     # game day end (Iran time, 0-23)
    hours_per_day = models.IntegerField(default=3)     # real hours per game turn
    total_days = models.IntegerField(default=4)        # total real-world days
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'worlds'

    def __str__(self):
        return self.name


class Country(models.Model):
    STATUS_CHOICES = [
        ('available', 'Available'),
        ('taken', 'Taken'),
        ('locked', 'Locked'),
    ]
    world = models.ForeignKey(World, on_delete=models.CASCADE, related_name='countries')
    owner = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.SET_NULL, null=True, blank=True, related_name='countries')
    name = models.CharField(max_length=100)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='available')
    leader_name = models.CharField(max_length=100, blank=True, null=True)
    government_type = models.CharField(max_length=20, default='republic')
    population = models.IntegerField(default=1000000)
    treasury = models.FloatField(default=1000000000.0)
    energy = models.IntegerField(default=500)
    manpower = models.IntegerField(default=1000000000)
    gdp = models.FloatField(default=50000.0)
    technology_level = models.IntegerField(default=1)
    public_approval = models.FloatField(default=75.0)
    military_power = models.IntegerField(default=0)
    influence = models.IntegerField(default=50)
    tax_rate = models.FloatField(default=10.0)
    at_war = models.BooleanField(default=False)
    war_exhaustion = models.FloatField(default=0.0)
    last_attack_turn = models.IntegerField(default=0)
    # Offline income accrual — timestamp of the last collection or world advance.
    last_income_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'countries'

    def __str__(self):
        return self.name


class Province(models.Model):
    TERRAIN_CHOICES = [
        ('plains', 'Plains'),
        ('grassland', 'Grassland'),
        ('forest', 'Forest'),
        ('hills', 'Hills'),
        ('mountain', 'Mountain'),
        ('desert', 'Desert'),
        ('marsh', 'Marshland'),
        ('urban', 'Urban'),
        ('coastal', 'Coastal'),
        ('river_valley', 'River Valley'),
        ('tundra', 'Tundra'),
        ('jungle', 'Jungle'),
    ]

    world = models.ForeignKey(World, on_delete=models.CASCADE, related_name='provinces')
    owner = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True, blank=True, related_name='provinces')
    name = models.CharField(max_length=100, blank=True, null=True)
    x = models.IntegerField(default=0)
    y = models.IntegerField(default=0)
    width = models.IntegerField(default=80)
    height = models.IntegerField(default=60)
    defense_level = models.IntegerField(default=1)
    resource_bonus = models.FloatField(default=0.0)
    # Map-first: terrain drives combat modifiers, movement cost and income.
    terrain = models.CharField(max_length=20, choices=TERRAIN_CHOICES, default='plains')
    # Adjacency graph for multi-hop movement / supply pathfinding.
    neighbors = models.ManyToManyField('self', blank=True, symmetrical=True)
    # Natural Earth ISO code used to join the client-side GeoJSON.
    iso_code = models.CharField(max_length=10, blank=True, default='')

    class Meta:
        db_table = 'provinces'


class Building(models.Model):
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='buildings')
    kind = models.CharField(max_length=20)
    quantity = models.IntegerField(default=1)

    class Meta:
        db_table = 'buildings'
        unique_together = ['country', 'kind']


class Unit(models.Model):
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='units')
    unit_type = models.CharField(max_length=20)
    quantity = models.IntegerField(default=0)

    class Meta:
        db_table = 'units'
        unique_together = ['country', 'unit_type']


class ProvinceForce(models.Model):
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='province_forces')
    province = models.ForeignKey(Province, on_delete=models.CASCADE, related_name='forces')
    unit_type = models.CharField(max_length=20)
    quantity = models.IntegerField(default=0)

    class Meta:
        db_table = 'province_forces'
        unique_together = ['country', 'province', 'unit_type']


class DiplomaticRelation(models.Model):
    world = models.ForeignKey(World, on_delete=models.CASCADE)
    source = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='relations_as_source')
    target = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='relations_as_target')
    relation_type = models.CharField(max_length=20, default='neutral')
    status = models.CharField(max_length=20, default='active')
    trust_score = models.FloatField(default=0.0)

    class Meta:
        db_table = 'diplomatic_relations'


class Alliance(models.Model):
    world = models.ForeignKey(World, on_delete=models.CASCADE, related_name='alliances')
    name = models.CharField(max_length=100)
    founder = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='founded_alliances')
    description = models.TextField(blank=True, default='')

    class Meta:
        db_table = 'alliances'


class AllianceMembership(models.Model):
    alliance = models.ForeignKey(Alliance, on_delete=models.CASCADE, related_name='memberships')
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='alliance_memberships')
    role = models.CharField(max_length=20, default='member')

    class Meta:
        db_table = 'alliance_memberships'
        unique_together = ['alliance', 'country']


class AllianceMessage(models.Model):
    alliance = models.ForeignKey(Alliance, on_delete=models.CASCADE, related_name='messages')
    country = models.ForeignKey(Country, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'alliance_messages'


class ResearchProject(models.Model):
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='research_projects')
    field = models.CharField(max_length=20)
    level = models.IntegerField(default=1)
    progress = models.FloatField(default=0.0)
    required_points = models.FloatField(default=100.0)
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'research_projects'


class LiveEvent(models.Model):
    world = models.ForeignKey(World, on_delete=models.CASCADE, related_name='events')
    category = models.CharField(max_length=20, default='info')
    message = models.TextField()
    payload = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'live_events'


class CombatLog(models.Model):
    world = models.ForeignKey(World, on_delete=models.CASCADE)
    attacker = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='attacks_as_attacker')
    defender = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='attacks_as_defender')
    winner = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True, blank=True, related_name='attacks_won')
    domain = models.CharField(max_length=10, default='land')
    summary = models.TextField(blank=True, null=True)
    attacker_losses = models.JSONField(null=True, blank=True)
    defender_losses = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'combat_logs'


class ArmyMovement(models.Model):
    world = models.ForeignKey(World, on_delete=models.CASCADE)
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='movements')
    from_province = models.ForeignKey(Province, on_delete=models.CASCADE, related_name='movements_from')
    to_province = models.ForeignKey(Province, on_delete=models.CASCADE, related_name='movements_to')
    unit_type = models.CharField(max_length=20)
    quantity = models.IntegerField()
    eta_turn = models.IntegerField()
    status = models.CharField(max_length=20, default='in_transit')
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'army_movements'


class CivilUnrest(models.Model):
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='unrests')
    event_type = models.CharField(max_length=20)
    severity = models.IntegerField(default=1)
    turns_remaining = models.IntegerField(default=3)
    suppression_cost = models.FloatField(default=0.0)
    effect_treasury = models.FloatField(default=0.0)
    effect_approval = models.FloatField(default=0.0)
    effect_gdp = models.FloatField(default=0.0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'civil_unrest'


class GlobalEvent(models.Model):
    world = models.ForeignKey(World, on_delete=models.CASCADE, related_name='global_events')
    event_type = models.CharField(max_length=30)
    name_en = models.CharField(max_length=100)
    name_fa = models.CharField(max_length=100)
    description_en = models.TextField(blank=True, null=True)
    description_fa = models.TextField(blank=True, null=True)
    effect_type = models.CharField(max_length=10, default='neutral')
    effect_treasury_mult = models.FloatField(default=1.0)
    effect_approval_mult = models.FloatField(default=0.0)
    effect_gdp_mult = models.FloatField(default=1.0)
    effect_military_mult = models.FloatField(default=1.0)
    effect_research_mult = models.FloatField(default=1.0)
    effect_manpower_mult = models.FloatField(default=1.0)
    bonus_resources = models.JSONField(null=True, blank=True)
    bonus_tech_level = models.IntegerField(default=0)
    duration_turns = models.IntegerField(default=1)
    turns_remaining = models.IntegerField(default=1)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'global_events'


class VictoryConfig(models.Model):
    world = models.OneToOneField(World, on_delete=models.CASCADE, related_name='victory_config')
    military_threshold = models.FloatField(default=500.0)
    economic_threshold = models.FloatField(default=100000.0)
    alliance_threshold = models.IntegerField(default=5)
    tech_threshold = models.IntegerField(default=10)
    influence_threshold = models.IntegerField(default=500)
    max_turns = models.IntegerField(default=200)
    is_active = models.BooleanField(default=True)
    winner = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True, blank=True)
    winner_type = models.CharField(max_length=20, blank=True, null=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'victory_configs'


class DiplomaticLetter(models.Model):
    TYPE_CHOICES = [
        ('declaration', 'Official Declaration'),
        ('alliance_request', 'Alliance Request'),
        ('negotiation', 'Negotiation Request'),
        ('peace_offer', 'Peace Offer'),
        ('trade_offer', 'Trade Offer'),
        ('ultimatum', 'Ultimatum'),
        ('message', 'Message'),
    ]
    world = models.ForeignKey(World, on_delete=models.CASCADE, related_name='diplomatic_letters')
    sender = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='sent_letters')
    recipient = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='received_letters', null=True, blank=True)
    letter_type = models.CharField(max_length=20, choices=TYPE_CHOICES, default='message')
    subject = models.CharField(max_length=200)
    body = models.TextField()
    location = models.CharField(max_length=100, blank=True, default='')
    is_read = models.BooleanField(default=False)
    is_public = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'diplomatic_letters'
        ordering = ['-created_at']


# ══════════════════════════════════════════════════════════════════════════════
# DIPLOMATIC CHAMBER
# ══════════════════════════════════════════════════════════════════════════════

class DiplomaticDocument(models.Model):
    """A document placed on the diplomatic table.

    Two kinds only, matching the chamber's two writing functions:

    ``negotiation``
        Directed at one other nation and answerable. Carries a list of
        proposed terms and moves through open -> accepted / declined /
        withdrawn. Only the recipient may answer, and only once.

    ``statement``
        A public declaration. Optionally addressed to a nation, but
        broadcast to the whole world by default and never answerable.

    The status rules are enforced in game/diplomacy.py rather than here so
    the transitions can be validated in one readable place.
    """

    KIND_CHOICES = [
        ('negotiation', 'Negotiation'),
        ('statement', 'Official Statement'),
    ]
    STATUS_CHOICES = [
        ('open', 'Awaiting Response'),
        ('accepted', 'Accepted'),
        ('declined', 'Declined'),
        ('withdrawn', 'Withdrawn'),
        ('published', 'Published'),
    ]

    world = models.ForeignKey(World, on_delete=models.CASCADE, related_name='diplomatic_documents')
    kind = models.CharField(max_length=20, choices=KIND_CHOICES, default='negotiation')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='open')

    sender = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='diplomatic_documents_sent')
    # Null for a broadcast statement.
    recipient = models.ForeignKey(
        Country, on_delete=models.CASCADE, related_name='diplomatic_documents_received',
        null=True, blank=True,
    )

    subject = models.CharField(max_length=200)
    body = models.TextField()
    # The room the document was signed in, e.g. "Geneva Chamber".
    location = models.CharField(max_length=100, blank=True, default='')

    # Negotiations only: [{"label": "...", "detail": "..."}, ...]
    terms = models.JSONField(default=list, blank=True)

    # The recipient's answer.
    response_body = models.TextField(blank=True, default='')
    responded_at = models.DateTimeField(null=True, blank=True)

    # A statement can be broadcast to the whole world.
    is_public = models.BooleanField(default=False)
    is_read = models.BooleanField(default=False)

    created_at = models.DateTimeField(auto_now_add=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'diplomatic_documents'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['world', 'kind', '-created_at']),
            models.Index(fields=['recipient', 'status']),
        ]

    def __str__(self):
        return f"{self.get_kind_display()}: {self.subject}"

    @property
    def is_answerable(self):
        """Only an open, directed negotiation can be answered."""
        return self.kind == 'negotiation' and self.status == 'open' and self.recipient_id is not None


# ══════════════════════════════════════════════════════════════════════════════
# UNIFIED INFRASTRUCTURE SYSTEM
# ══════════════════════════════════════════════════════════════════════════════

class CountryInfrastructure(models.Model):
    """Unified infrastructure for countries - economic & welfare."""
    CATEGORY_CHOICES = [
        ('economic', 'Economic Infrastructure'),
        ('welfare', 'Welfare Infrastructure'),
    ]
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='infrastructures')
    infra_type = models.CharField(max_length=50)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='economic')
    level = models.IntegerField(default=1)
    daily_income = models.FloatField(default=0.0)
    approval_bonus = models.FloatField(default=0.0)
    is_active = models.BooleanField(default=True)
    built_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'country_infrastructures'
        unique_together = ['country', 'infra_type']

    def __str__(self):
        return f"{self.country.name} - {self.infra_type} (Lv.{self.level})"


# ══════════════════════════════════════════════════════════════════════════════
# WAR & BATTLE SYSTEM
# ══════════════════════════════════════════════════════════════════════════════


class War(models.Model):
    """War between two countries in a world."""
    WAR_TYPE_CHOICES = [
        ('regular', 'Regular War'),
        ('nuclear', 'Nuclear War'),
    ]
    STATUS_CHOICES = [
        ('declared', 'Declared'),
        ('active', 'Active'),
        ('paused', 'Paused'),
        ('resolved', 'Resolved'),
    ]
    
    world = models.ForeignKey(World, on_delete=models.CASCADE, related_name='wars')
    attacker = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='wars_as_attacker')
    defender = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='wars_as_defender')
    war_type = models.CharField(max_length=20, choices=WAR_TYPE_CHOICES, default='regular')
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='declared')
    declared_at = models.DateTimeField(auto_now_add=True)
    peace_offered_at = models.DateTimeField(null=True, blank=True)
    peace_accepted_at = models.DateTimeField(null=True, blank=True)
    
    class Meta:
        db_table = 'wars'
        unique_together = ['attacker', 'defender', 'world']
    
    def __str__(self):
        return f"War: {self.attacker.name} vs {self.defender.name}"


class Commander(models.Model):
    """A military commander that can be assigned to battle fronts."""
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='commanders')
    name = models.CharField(max_length=100)
    level = models.IntegerField(default=1)
    specialization = models.CharField(max_length=20, default='ground')  # ground, air, naval
    experience = models.IntegerField(default=0)
    assigned = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'commanders'

    def __str__(self):
        return f"{self.name} (Lv.{self.level} {self.specialization})"

    @property
    def capacity(self):
        return 80 + (self.level - 1) * 4

    @property
    def attack_bonus(self):
        return 1.0 + (self.level - 1) * 0.08 + (self.experience / 1000) * 0.1

    @property
    def defense_bonus(self):
        return 1.0 + (self.level - 1) * 0.06 + (self.experience / 1000) * 0.08

    @property
    def morale_bonus(self):
        return 1.0 + (self.level - 1) * 0.05 + (self.experience / 1000) * 0.05


class Battle(models.Model):
    """A specific battle within a war — extended with engine state."""
    STATUS_CHOICES = [
        ('deployment', 'Deployment'),
        ('active', 'Active'),
        ('resolved', 'Resolved'),
        ('cancelled', 'Cancelled'),
    ]
    PHASE_CHOICES = [
        ('deployment', 'Deployment'),
        ('opening', 'Opening'),
        ('main', 'Main'),
        ('breakthrough', 'Breakthrough'),
        ('resolution', 'Resolution'),
        ('cancelled', 'Cancelled'),
    ]

    war = models.ForeignKey(War, on_delete=models.CASCADE, related_name='battles')
    world = models.ForeignKey(World, on_delete=models.CASCADE, related_name='battles', null=True, blank=True)
    attacker = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='battles_as_attacker', null=True, blank=True)
    defender = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='battles_as_defender', null=True, blank=True)
    province = models.ForeignKey(Province, on_delete=models.SET_NULL, null=True, blank=True, related_name='battles')
    winner = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True, blank=True, related_name='battles_won')
    front = models.CharField(max_length=30, default='')
    domain = models.CharField(max_length=10, choices=[('land', 'Land'), ('air', 'Air'), ('naval', 'Naval')], default='land')
    terrain = models.CharField(max_length=20, default='plains')
    phase = models.CharField(max_length=20, choices=PHASE_CHOICES, default='deployment')
    tick = models.IntegerField(default=0)
    max_ticks = models.IntegerField(default=12)
    seed = models.IntegerField(default=0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='deployment')
    started_at = models.DateTimeField(auto_now_add=True)
    ended_at = models.DateTimeField(null=True, blank=True)
    resolved_at = models.DateTimeField(null=True, blank=True)

    # Engine state (JSON)
    deployment = models.JSONField(default=dict, blank=True)
    front_state = models.JSONField(default=dict, blank=True)
    battle_events = models.JSONField(default=list, blank=True)
    logistics = models.JSONField(default=dict, blank=True)
    orders = models.JSONField(default=list, blank=True)
    result = models.JSONField(default=dict, blank=True)

    class Meta:
        db_table = 'battles'

    def __str__(self):
        return f"Battle {self.id} - {self.get_domain_display()} {self.front}"


class BattleFront(models.Model):
    """A front line within a battle."""
    STATUS_CHOICES = [
        ('advancing', 'Advancing'),
        ('stable', 'Stable'),
        ('contested', 'Contested'),
        ('retreating', 'Retreating'),
        ('collapsing', 'Collapsing'),
        ('captured', 'Captured'),
    ]
    
    battle = models.ForeignKey(Battle, on_delete=models.CASCADE, related_name='fronts')
    front_name = models.CharField(max_length=50)
    front_type = models.CharField(max_length=20)  # Northern, Southern, Eastern, Western, Coastal, Air, Naval
    side = models.CharField(max_length=10, choices=[('attacker', 'Attacker'), ('defender', 'Defender')])
    
    # Strength metrics
    attacker_strength = models.FloatField(default=0.0)
    defender_strength = models.FloatField(default=0.0)
    progress = models.FloatField(default=0.0)  # -1 to 1, negative = retreating, positive = advancing
    morale = models.FloatField(default=100.0)
    supply = models.FloatField(default=100.0)
    terrain_modifier = models.FloatField(default=1.0)
    
    # Command
    commander = models.ForeignKey(Commander, on_delete=models.SET_NULL, null=True, blank=True, related_name='assigned_fronts')
    casualties = models.FloatField(default=0.0)
    reserve = models.FloatField(default=0.0)
    
    # Support
    air_support = models.FloatField(default=0.0)  # % air superiority contribution
    artillery_support = models.FloatField(default=0.0)
    
    class Meta:
        db_table = 'battle_fronts'
        unique_together = ['battle', 'front_name', 'side']
    
    def __str__(self):
        return f"{self.front_name} ({self.get_side_display()})"


class BattleUnit(models.Model):
    """A unit deployed in a battle front."""
    SIDE_CHOICES = [
        ('attacker', 'Attacker'),
        ('defender', 'Defender'),
    ]
    
    unit_type = models.CharField(max_length=20)
    side = models.CharField(max_length=10, choices=SIDE_CHOICES, default='attacker')
    quantity = models.IntegerField(default=0)
    power = models.FloatField(default=0.0)
    damage_state = models.CharField(max_length=20, default='NORMAL')
    
    # Resource tracking
    fuel = models.FloatField(default=100.0)
    ammunition = models.FloatField(default=100.0)
    supply = models.FloatField(default=100.0)
    morale = models.FloatField(default=100.0)
    
    # Position on battlefield
    x = models.FloatField(default=0.0)
    y = models.FloatField(default=0.0)
    rotation = models.FloatField(default=0.0)
    
    # Hit locations damage
    front_damage = models.FloatField(default=0.0)  # 0-1
    side_damage = models.FloatField(default=0.0)
    rear_damage = models.FloatField(default=0.0)
    turret_damage = models.FloatField(default=0.0)
    track_damage = models.FloatField(default=0.0)
    engine_damage = models.FloatField(default=0.0)
    ammo_damage = models.FloatField(default=0.0)
    optics_damage = models.FloatField(default=0.0)
    
    # Commander assignment
    commander = models.ForeignKey(Commander, on_delete=models.SET_NULL, null=True, blank=True, related_name='battle_units')
    
    # Which front
    front = models.ForeignKey(BattleFront, on_delete=models.CASCADE, related_name='units')
    battle = models.ForeignKey(Battle, on_delete=models.CASCADE, related_name='units')
    
    class Meta:
        db_table = 'battle_units'
    
    def __str__(self):
        return f"{self.unit_type} ×{self.quantity} - {self.front.front_name} ({self.get_side_display()})"


class BattleDeployment(models.Model):
    """Equipment deployment to a front."""
    battle = models.ForeignKey(Battle, on_delete=models.CASCADE, related_name='deployments')
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='battle_deployments')
    equipment = models.ForeignKey('MilitaryEquipment', on_delete=models.CASCADE, related_name='battle_deployments')
    domain = models.CharField(max_length=10, choices=[('land', 'Land'), ('air', 'Air'), ('naval', 'Naval')])
    quantity = models.IntegerField(default=0)
    deployed_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'battle_deployments'
    
    def __str__(self):
        return f"{self.equipment.name} ×{self.quantity} - {self.get_domain_display()}"


class BattleEvent(models.Model):
    """Events logged during a battle."""
    EVENT_TYPES = [
        ('deployment', 'Deployment'),
        ('attack', 'Attack'),
        ('destroy', 'Destruction'),
        ('critical', 'Critical Damage'),
        ('retreat', 'Retreat'),
        ('reinforce', 'Reinforcement'),
        ('front_advance', 'Front Advance'),
        ('province_capture', 'Province Capture'),
        ('air_superiority', 'Air Superiority'),
        ('naval_superiority', 'Naval Superiority'),
        ('commander_defeated', 'Commander Defeated'),
    ]
    
    battle = models.ForeignKey(Battle, on_delete=models.CASCADE, related_name='events')
    front = models.ForeignKey(BattleFront, on_delete=models.SET_NULL, null=True, blank=True)
    event_type = models.CharField(max_length=30, choices=EVENT_TYPES)
    tick = models.IntegerField(default=0)
    message = models.TextField()
    details = models.JSONField(null=True, blank=True)
    
    class Meta:
        db_table = 'battle_events'
        ordering = ['tick', 'id']
    
    def __str__(self):
        return f"T{self.tick}: {self.message}"


class BattleDamage(models.Model):
    """Damage records for battle units."""
    battle_unit = models.ForeignKey(BattleUnit, on_delete=models.CASCADE, related_name='damage_records')
    damage_type = models.CharField(max_length=20)  # NORMAL, LIGHT_DAMAGE, DAMAGED, HEAVILY_DAMAGED, CRITICAL, DISABLED, DESTROYED, WRECK
    damage_value = models.FloatField(default=0.0)
    component = models.CharField(max_length=20, default='')  # front, side, rear, turret, track, engine, ammo, optics
    cause = models.CharField(max_length=50, blank=True, default='')
    tick = models.IntegerField(default=0)
    
    class Meta:
        db_table = 'battle_damage'
    
    def __str__(self):
        return f"T{self.tick}: {self.damage_type} on {self.component}"


class BattleCasualty(models.Model):
    """Casualty records for battle."""
    battle = models.ForeignKey(Battle, on_delete=models.CASCADE, related_name='casualties')
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='battle_casualties')
    unit_type = models.CharField(max_length=20)
    quantity_lost = models.IntegerField(default=0)
    damage_state_before = models.CharField(max_length=20, default='NORMAL')
    tick = models.IntegerField(default=0
)
    
    class Meta:
        db_table = 'battle_casualties'


class BattleSupply(models.Model):
    """Supply tracking for a battle front."""
    battle_front = models.ForeignKey(BattleFront, on_delete=models.CASCADE, related_name='supply_records')
    supply_level = models.FloatField(default=100.0)  # 0-100
    supply_source = models.CharField(max_length=30, default='')  # roads, ports, infrastructure
    turns_until_shortage = models.IntegerField(default=0)
    
    class Meta:
        db_table = 'battle_supply'


class BattleProvince(models.Model):
    """Province-level battle tracking."""
    battle_front = models.ForeignKey(BattleFront, on_delete=models.CASCADE, related_name='provinces')
    province = models.ForeignKey(Province, on_delete=models.CASCADE, related_name='battle_provinces')
    controller = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True, blank=True, related_name='controlled_battle_provinces')
    progress = models.FloatField(default=0.0)  # -1 to 1
    is_capital = models.BooleanField(default=False)
    
    class Meta:
        db_table = 'battle_provinces'


class CommanderAssignment(models.Model):
    """Commander assignment to a front."""
    battle_front = models.ForeignKey(BattleFront, on_delete=models.CASCADE, related_name='commander_assignments')
    commander = models.ForeignKey(Commander, on_delete=models.CASCADE, related_name='assignments')
    command_capacity = models.IntegerField(default=50)
    assigned_at = models.DateTimeField(auto_now_add=True)
    
    class Meta:
        db_table = 'commander_assignments'


# ══════════════════════════════════════════════════════════════════════════════
# LEGACY INFRASTRUCTURE & ECONOMY MODELS (kept for migration compatibility)
# ══════════════════════════════════════════════════════════════════════════════

class PowerPlant(models.Model):
    """Power plant - generates energy for the nation."""
    PLANT_TYPES = [
        ('coal', 'Coal'),
        ('gas', 'Natural Gas'),
        ('nuclear', 'Nuclear'),
        ('solar', 'Solar'),
        ('hydro', 'Hydroelectric'),
        ('oil', 'Oil-Fired'),
    ]
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='power_plants')
    name = models.CharField(max_length=100, blank=True, default='')
    plant_type = models.CharField(max_length=10, choices=PLANT_TYPES, default='coal')
    level = models.IntegerField(default=1)
    energy_output = models.FloatField(default=100.0)
    fuel_cost_per_turn = models.FloatField(default=20.0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'power_plants'


class Mine(models.Model):
    """Mining facility for resource extraction."""
    RESOURCE_TYPES = [
        ('iron', 'Iron Ore'),
        ('coal', 'Coal'),
        ('copper', 'Copper'),
        ('uranium', 'Uranium'),
        ('rare_earth', 'Rare Earth'),
        ('gold', 'Gold'),
    ]
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='mines')
    name = models.CharField(max_length=100, blank=True, default='')
    resource_type = models.CharField(max_length=15, choices=RESOURCE_TYPES, default='iron')
    level = models.IntegerField(default=1)
    daily_output = models.FloatField(default=30.0)
    is_active = models.BooleanField(default=True)
    maintenance_cost = models.FloatField(default=80.0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'mines'


class DefenseFactory(models.Model):
    """Military-industrial complex - produces weapons and equipment."""
    PRODUCT_TYPES = [
        ('small_arms', 'Small Arms & Ammunition'),
        ('tanks', 'Tanks & armored vehicles'),
        ('artillery', 'Artillery & rocket systems'),
        ('aircraft', 'Military aircraft'),
        ('ships', 'Naval vessels'),
        ('missiles', 'Missiles & rocket systems'),
        ('drones', 'UAV / Drones'),
        ('electronics', 'Military electronics & comms'),
    ]
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='defense_factories')
    name = models.CharField(max_length=100, blank=True, default='')
    product_type = models.CharField(max_length=15, choices=PRODUCT_TYPES, default='small_arms')
    level = models.IntegerField(default=1)
    production_rate = models.FloatField(default=10.0)
    is_active = models.BooleanField(default=True)
    maintenance_cost = models.FloatField(default=200.0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'defense_factories'


class TradeRoute(models.Model):
    """International trade route between two countries."""
    world = models.ForeignKey(World, on_delete=models.CASCADE, related_name='trade_routes')
    source = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='trade_routes_as_source')
    destination = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='trade_routes_as_destination')
    resource_type = models.CharField(max_length=15)
    quantity_per_turn = models.IntegerField(default=10)
    price_per_unit = models.FloatField(default=10.0)
    is_active = models.BooleanField(default=True)
    duration_turns = models.IntegerField(default=10)
    turns_remaining = models.IntegerField(default=10)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'trade_routes'


class Sanction(models.Model):
    """Economic sanctions against a country."""
    world = models.ForeignKey(World, on_delete=models.CASCADE, related_name='sanctions')
    source = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='sanctions_imposed')
    target = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='sanctions_received')
    sanction_type = models.CharField(max_length=20, default='economic')
    description = models.TextField(blank=True, default='')
    effect_treasury_mult = models.FloatField(default=0.8)
    effect_trade_mult = models.FloatField(default=0.5)
    duration_turns = models.IntegerField(default=5)
    turns_remaining = models.IntegerField(default=5)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'sanctions'


class NuclearProgram(models.Model):
    """Nuclear weapons program."""
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='nuclear_programs')
    stage = models.CharField(max_length=20, default='research')
    warhead_count = models.IntegerField(default=0)
    delivery_system = models.CharField(max_length=20, blank=True, default='')
    is_active = models.BooleanField(default=False)
    research_progress = models.FloatField(default=0.0)
    required_research = models.FloatField(default=500.0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'nuclear_programs'


class Satellite(models.Model):
    """Space program / satellite system."""
    SATELLITE_TYPES = [
        ('recon', 'Reconnaissance'),
        ('comms', 'Communications'),
        ('gps', 'Navigation/GPS'),
        ('weather', 'Weather'),
        ('military', 'Military'),
    ]
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='satellites')
    name = models.CharField(max_length=100)
    satellite_type = models.CharField(max_length=10, choices=SATELLITE_TYPES, default='recon')
    level = models.IntegerField(default=1)
    is_operational = models.BooleanField(default=False)
    orbit_turn = models.IntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'satellites'


# ══════════════════════════════════════════════════════════════════════════════
# MILITARY EQUIPMENT SYSTEM
# ══════════════════════════════════════════════════════════════════════════════

class MilitaryEquipment(models.Model):
    """Admin-defined military equipment available for purchase."""
    CATEGORY_CHOICES = [
        ('infantry', 'Infantry & Personnel'),
        ('armor', 'Armored Vehicles & Tanks'),
        ('artillery', 'Artillery & Fire Support'),
        ('air_defense', 'Air Defense Systems'),
        ('air_force', 'Air Force (Fighters, Bombers, Helicopters)'),
        ('drones', 'UAVs & Drones'),
        ('navy', 'Naval Vessels'),
        ('missiles', 'Missiles & Strategic Weapons'),
        ('cyber', 'Cyber Warfare'),
        ('special', 'Special Operations'),
        ('space', 'Space & Satellite'),
        ('defense', 'Defensive Structures'),
    ]
    name = models.CharField(max_length=200)
    name_fa = models.CharField(max_length=200, blank=True, default='')
    category = models.CharField(max_length=15, choices=CATEGORY_CHOICES, default='infantry')
    price = models.FloatField(default=100.0)
    power = models.IntegerField(default=10)
    defense = models.IntegerField(default=0)
    speed = models.IntegerField(default=0)
    range_km = models.IntegerField(default=0)
    quantity_per_purchase = models.IntegerField(default=1)
    energy_cost = models.FloatField(default=0.0)
    manpower_cost = models.IntegerField(default=0)
    description = models.TextField(blank=True, default='')
    description_fa = models.TextField(blank=True, default='')
    era = models.CharField(max_length=20, default='modern')
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'military_equipment'
        ordering = ['category', 'price']

    def __str__(self):
        return f"{self.name} ({self.category})"


class CountryInventory(models.Model):
    """Tracks equipment owned by a country."""
    country = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='inventory')
    equipment = models.ForeignKey(MilitaryEquipment, on_delete=models.CASCADE, related_name='owners')
    quantity = models.IntegerField(default=0)
    purchased_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'country_inventory'
        unique_together = ['country', 'equipment']


# ══════════════════════════════════════════════════════════════════════════════
# MARKET SYSTEM
# ══════════════════════════════════════════════════════════════════════════════

class MarketOffer(models.Model):
    """A player-to-player market listing selling military equipment."""
    STATUS_CHOICES = [
        ('active', 'Active'),
        ('partially_filled', 'Partially Filled'),
        ('filled', 'Filled'),
        ('cancelled', 'Cancelled'),
        ('expired', 'Expired'),
    ]

    world = models.ForeignKey(World, on_delete=models.CASCADE, related_name='market_offers')
    seller = models.ForeignKey(Country, on_delete=models.CASCADE, related_name='market_offers_sold')
    buyer = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True, blank=True, related_name='market_offers_bought')
    equipment = models.ForeignKey(MilitaryEquipment, on_delete=models.CASCADE, related_name='market_offers')
    quantity = models.IntegerField(default=1)
    quantity_filled = models.IntegerField(default=0)
    price_per_unit = models.FloatField(default=0.0)
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default='active')
    expires_at_turn = models.IntegerField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'market_offers'
        ordering = ['-created_at']

    def __str__(self):
        return f"{self.seller.name} sells {self.quantity}x {self.equipment.name} @ {self.price_per_unit}"

    @property
    def quantity_remaining(self):
        return max(0, self.quantity - self.quantity_filled)

    @property
    def total_price(self):
        return round(self.price_per_unit * self.quantity, 2)
