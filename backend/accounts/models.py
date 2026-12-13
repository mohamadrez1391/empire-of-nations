"""Custom User model plus the account-hub tables.

The progression, achievement and notification tables exist so the Player
HQ has real structures to read and write. Nothing here invents values: a
player with no :class:`PlayerProgress` row is reported by the API as
``implemented: False`` rather than being shown a fake level.
"""
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone


class User(AbstractUser):
    display_name = models.CharField(max_length=100, blank=True, null=True)
    language = models.CharField(max_length=5, default='en')

    class Meta:
        db_table = 'users'

    def __str__(self):
        return self.username


class PlayerProgress(models.Model):
    """Per-account level, experience and currencies.

    A row is only created once the account has actually earned something,
    so its absence is a truthful signal that progression is not in play
    yet rather than a missing default.
    """
    user = models.OneToOneField(User, on_delete=models.CASCADE, related_name='progress')
    level = models.IntegerField(default=1)
    xp = models.IntegerField(default=0)
    xp_to_next = models.IntegerField(default=1000)
    # Diamonds are the premium currency; soft_currency is earned in game.
    diamonds = models.IntegerField(default=0)
    soft_currency = models.IntegerField(default=0)
    rank_points = models.IntegerField(default=0)
    last_xp_at = models.DateTimeField(null=True, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'player_progress'

    def __str__(self):
        return f"{self.user.username} L{self.level}"


class Achievement(models.Model):
    """Definition of an award a player can unlock."""
    TIER_CHOICES = [
        ('bronze', 'Bronze'),
        ('silver', 'Silver'),
        ('gold', 'Gold'),
        ('platinum', 'Platinum'),
    ]

    key = models.SlugField(max_length=60, unique=True)
    name = models.CharField(max_length=120)
    description = models.TextField(blank=True, default='')
    tier = models.CharField(max_length=20, choices=TIER_CHOICES, default='bronze')
    xp_reward = models.IntegerField(default=0)
    diamond_reward = models.IntegerField(default=0)
    # Optional trigger rule, stored as JSON so the criteria live with the
    # award instead of being hard-coded in the API layer.
    criteria = models.JSONField(default=dict, blank=True)
    is_active = models.BooleanField(default=True)
    created_at = models.DateTimeField(auto_now_add=True)

    class Meta:
        db_table = 'achievements'
        ordering = ['tier', 'name']

    def __str__(self):
        return f"{self.name} ({self.tier})"


class UserAchievement(models.Model):
    """A player's progress toward one achievement."""
    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='achievements')
    achievement = models.ForeignKey(Achievement, on_delete=models.CASCADE, related_name='holders')
    progress = models.IntegerField(default=0)
    unlocked_at = models.DateTimeField(null=True, blank=True)

    class Meta:
        db_table = 'user_achievements'
        unique_together = ['user', 'achievement']
        ordering = ['-unlocked_at', 'achievement__name']

    def __str__(self):
        state = 'unlocked' if self.unlocked_at else f"{self.progress}%"
        return f"{self.user.username} - {self.achievement.name} ({state})"


class Notification(models.Model):
    """Per-account inbox item shown in the HQ."""
    CATEGORY_CHOICES = [
        ('system', 'System'),
        ('war', 'War'),
        ('economy', 'Economy'),
        ('diplomacy', 'Diplomacy'),
        ('military', 'Military'),
        ('reward', 'Reward'),
    ]

    user = models.ForeignKey(User, on_delete=models.CASCADE, related_name='notifications')
    category = models.CharField(max_length=20, choices=CATEGORY_CHOICES, default='system')
    title = models.CharField(max_length=160)
    body = models.TextField(blank=True, default='')
    # Optional deep link into the game, e.g. /battle/12.
    link = models.CharField(max_length=200, blank=True, default='')
    is_read = models.BooleanField(default=False)
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'notifications'
        ordering = ['-created_at']
        indexes = [
            models.Index(fields=['user', '-created_at']),
            models.Index(fields=['user', 'is_read']),
        ]

    def __str__(self):
        return f"{self.user.username}: {self.title}"
