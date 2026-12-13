"""Game models for Django Admin - mirrors FastAPI models."""
from django.db import models


class World(models.Model):
    name = models.CharField(max_length=100)
    era = models.CharField(max_length=20, default="modern")
    turn = models.IntegerField(default=0)
    speed = models.IntegerField(default=1)
    is_private = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "World"
        verbose_name_plural = "Worlds"

    def __str__(self):
        return f"{self.name} ({self.era})"


class Country(models.Model):
    GOV_CHOICES = [
        ("republic", "Republic"),
        ("monarchy", "Monarchy"),
        ("dictatorship", "Dictatorship"),
        ("theocracy", "Theocracy"),
    ]
    world = models.ForeignKey(World, on_delete=models.CASCADE, related_name="admin_countries")
    owner = models.ForeignKey("auth.User", on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=100)
    leader_name = models.CharField(max_length=100, blank=True)
    government_type = models.CharField(max_length=20, choices=GOV_CHOICES, default="republic")
    population = models.IntegerField(default=1000000)
    treasury = models.FloatField(default=10000)
    energy = models.IntegerField(default=500)
    manpower = models.IntegerField(default=10000)
    gdp = models.FloatField(default=50000)
    technology_level = models.IntegerField(default=1)
    public_approval = models.FloatField(default=75)
    military_power = models.IntegerField(default=0)
    influence = models.IntegerField(default=50)
    tax_rate = models.FloatField(default=10)
    at_war = models.BooleanField(default=False)
    war_exhaustion = models.FloatField(default=0)

    class Meta:
        verbose_name = "Country"
        verbose_name_plural = "Countries"

    def __str__(self):
        return self.name


class Province(models.Model):
    world = models.ForeignKey(World, on_delete=models.CASCADE)
    owner = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True, blank=True)
    name = models.CharField(max_length=100, blank=True)
    x = models.IntegerField(default=0)
    y = models.IntegerField(default=0)
    width = models.IntegerField(default=80)
    height = models.IntegerField(default=60)
    defense_level = models.IntegerField(default=1)
    resource_bonus = models.FloatField(default=0)

    def __str__(self):
        return self.name or f"Province {self.id}"


class Building(models.Model):
    BUILDING_CHOICES = [
        ("factory", "Factory"),
        ("power_plant", "Power Plant"),
        ("refinery", "Refinery"),
        ("barracks", "Barracks"),
        ("research_center", "Research Center"),
        ("port", "Port"),
        ("airport", "Airport"),
    ]
    country = models.ForeignKey(Country, on_delete=models.CASCADE)
    kind = models.CharField(max_length=20, choices=BUILDING_CHOICES)
    quantity = models.IntegerField(default=1)

    def __str__(self):
        return f"{self.country.name} - {self.kind} x{self.quantity}"


class Unit(models.Model):
    UNIT_CHOICES = [
        ("infantry", "Infantry"),
        ("armor", "Armor"),
        ("artillery", "Artillery"),
        ("fighter", "Fighter"),
        ("naval", "Naval"),
    ]
    country = models.ForeignKey(Country, on_delete=models.CASCADE)
    unit_type = models.CharField(max_length=20, choices=UNIT_CHOICES)
    quantity = models.IntegerField(default=0)

    def __str__(self):
        return f"{self.country.name} - {self.unit_type} x{self.quantity}"


class ProvinceForce(models.Model):
    country = models.ForeignKey(Country, on_delete=models.CASCADE)
    province = models.ForeignKey(Province, on_delete=models.CASCADE)
    unit_type = models.CharField(max_length=20)
    quantity = models.IntegerField(default=0)


class DiplomaticRelation(models.Model):
    world = models.ForeignKey(World, on_delete=models.CASCADE)
    source = models.ForeignKey(Country, on_delete=models.CASCADE, related_name="relations_from")
    target = models.ForeignKey(Country, on_delete=models.CASCADE, related_name="relations_to")
    relation_type = models.CharField(max_length=20, default="neutral")
    status = models.CharField(max_length=20, default="active")
    trust_score = models.FloatField(default=0)


class Alliance(models.Model):
    world = models.ForeignKey(World, on_delete=models.CASCADE)
    name = models.CharField(max_length=100)
    founder = models.ForeignKey(Country, on_delete=models.CASCADE)
    description = models.TextField(blank=True)

    def __str__(self):
        return self.name


class AllianceMembership(models.Model):
    alliance = models.ForeignKey(Alliance, on_delete=models.CASCADE)
    country = models.ForeignKey(Country, on_delete=models.CASCADE)
    role = models.CharField(max_length=20, default="member")


class AllianceMessage(models.Model):
    alliance = models.ForeignKey(Alliance, on_delete=models.CASCADE)
    country = models.ForeignKey(Country, on_delete=models.CASCADE)
    message = models.TextField()
    created_at = models.DateTimeField(auto_now_add=True)


class OfficialStatement(models.Model):
    country = models.ForeignKey(Country, on_delete=models.CASCADE)
    title = models.CharField(max_length=200)
    body = models.TextField()
    is_public = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ResearchProject(models.Model):
    FIELD_CHOICES = [
        ("military", "Military"),
        ("economy", "Economy"),
        ("energy", "Energy"),
        ("medicine", "Medicine"),
        ("communications", "Communications"),
        ("industry", "Industry"),
    ]
    country = models.ForeignKey(Country, on_delete=models.CASCADE)
    field = models.CharField(max_length=20, choices=FIELD_CHOICES)
    level = models.IntegerField(default=1)
    progress = models.FloatField(default=0)
    required_points = models.FloatField(default=100)
    is_active = models.BooleanField(default=False)
    created_at = models.DateTimeField(auto_now_add=True)


class LiveEvent(models.Model):
    CATEGORY_CHOICES = [
        ("build", "Build"), ("recruit", "Recruit"), ("war", "War"),
        ("diplomacy", "Diplomacy"), ("research", "Research"),
        ("alliance", "Alliance"), ("market", "Market"), ("system", "System"),
    ]
    world = models.ForeignKey(World, on_delete=models.CASCADE)
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default="info")
    message = models.TextField()
    payload = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class CombatLog(models.Model):
    DOMAIN_CHOICES = [("land", "Land"), ("air", "Air"), ("sea", "Sea")]
    world = models.ForeignKey(World, on_delete=models.CASCADE)
    attacker = models.ForeignKey(Country, on_delete=models.CASCADE, related_name="attacks")
    defender = models.ForeignKey(Country, on_delete=models.CASCADE, related_name="defenses")
    winner = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True, blank=True, related_name="victories")
    domain = models.CharField(max_length=10, choices=DOMAIN_CHOICES, default="land")
    summary = models.TextField(blank=True)
    attacker_losses = models.JSONField(null=True, blank=True)
    defender_losses = models.JSONField(null=True, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)


class ArmyMovement(models.Model):
    STATUS_CHOICES = [("in_transit", "In Transit"), ("arrived", "Arrived"), ("cancelled", "Cancelled")]
    world = models.ForeignKey(World, on_delete=models.CASCADE)
    country = models.ForeignKey(Country, on_delete=models.CASCADE)
    from_province = models.ForeignKey(Province, on_delete=models.CASCADE, related_name="departures")
    to_province = models.ForeignKey(Province, on_delete=models.CASCADE, related_name="arrivals")
    unit_type = models.CharField(max_length=20)
    quantity = models.IntegerField()
    eta_turn = models.IntegerField()
    status = models.CharField(max_length=20, choices=STATUS_CHOICES, default="in_transit")
    created_at = models.DateTimeField(auto_now_add=True)


class CivilUnrest(models.Model):
    EVENT_CHOICES = [
        ("protest", "Protest"), ("strike", "Strike"),
        ("riot", "Riot"), ("revolution", "Revolution"),
    ]
    country = models.ForeignKey(Country, on_delete=models.CASCADE)
    event_type = models.CharField(max_length=20, choices=EVENT_CHOICES)
    severity = models.IntegerField(default=1)
    turns_remaining = models.IntegerField(default=3)
    suppression_cost = models.FloatField(default=0)
    effect_treasury = models.FloatField(default=0)
    effect_approval = models.FloatField(default=0)
    effect_manpower = models.IntegerField(default=0)
    effect_gdp = models.FloatField(default=0)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Civil Unrest"
        verbose_name_plural = "Civil Unrest Events"

    def __str__(self):
        return f"{self.country.name} - {self.event_type} (sev:{self.severity})"


class GlobalEvent(models.Model):
    EFFECT_CHOICES = [("positive", "Positive"), ("negative", "Negative"), ("neutral", "Neutral")]
    world = models.ForeignKey(World, on_delete=models.CASCADE)
    event_type = models.CharField(max_length=30)
    name_en = models.CharField(max_length=100)
    name_fa = models.CharField(max_length=100)
    description_en = models.TextField(blank=True)
    description_fa = models.TextField(blank=True)
    effect_type = models.CharField(max_length=10, choices=EFFECT_CHOICES, default="neutral")
    effect_treasury_mult = models.FloatField(default=1.0)
    effect_approval_mult = models.FloatField(default=0)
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
        verbose_name = "Global Event"
        verbose_name_plural = "Global Events"

    def __str__(self):
        return f"{self.name_en} ({self.event_type})"


class VictoryConfig(models.Model):
    world = models.ForeignKey(World, on_delete=models.CASCADE)
    military_threshold = models.FloatField(default=500)
    economic_threshold = models.FloatField(default=100000)
    alliance_threshold = models.IntegerField(default=5)
    tech_threshold = models.IntegerField(default=10)
    influence_threshold = models.IntegerField(default=500)
    max_turns = models.IntegerField(default=200)
    is_active = models.BooleanField(default=True)
    winner = models.ForeignKey(Country, on_delete=models.SET_NULL, null=True, blank=True)
    winner_type = models.CharField(max_length=20, blank=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        verbose_name = "Victory Config"
        verbose_name_plural = "Victory Configs"

    def __str__(self):
        return f"Victory - {self.world.name}"
