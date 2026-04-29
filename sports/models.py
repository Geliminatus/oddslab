import uuid
from django.conf import settings
from django.db import models
from django.utils import timezone
from django.utils.translation import gettext_lazy as _


class Country(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_('name'), max_length=100)
    code = models.CharField(_('code'), max_length=3, unique=True)
    flag_url = models.URLField(_('flag URL'), blank=True)
    is_active = models.BooleanField(_('active'), default=True)

    class Meta:
        db_table = 'countries'
        verbose_name = _('country')
        verbose_name_plural = _('countries')
        ordering = ['name']

    def __str__(self):
        return self.name


class Sport(models.Model):
    SPORT_TYPES = [
        ('football', _('Football')),
        ('basketball', _('Basketball')),
        ('tennis', _('Tennis')),
        ('hockey', _('Hockey')),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(_('name'), max_length=100)
    slug = models.SlugField(unique=True)
    sport_type = models.CharField(max_length=20, choices=SPORT_TYPES, blank=True)
    icon = models.CharField(max_length=50, blank=True)
    is_active = models.BooleanField(_('active'), default=True)
    priority = models.PositiveSmallIntegerField(default=50)

    class Meta:
        db_table = 'sports'
        verbose_name = _('sport')
        verbose_name_plural = _('sports')
        ordering = ['priority', 'name']

    def __str__(self):
        return self.name


class League(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    country = models.ForeignKey(
        Country, on_delete=models.CASCADE, related_name='leagues', verbose_name=_('country')
    )
    sport = models.ForeignKey(
        Sport, on_delete=models.CASCADE, related_name='leagues', verbose_name=_('sport')
    )
    name = models.CharField(_('name'), max_length=200)
    slug = models.SlugField(unique=True)
    logo_url = models.URLField(_('logo URL'), blank=True)
    is_active = models.BooleanField(_('active'), default=True)
    priority = models.PositiveSmallIntegerField(default=50)

    class Meta:
        db_table = 'leagues'
        verbose_name = _('league')
        verbose_name_plural = _('leagues')
        ordering = ['priority', 'name']

    def __str__(self):
        return f'{self.country.name} — {self.name}'


class Competition(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    league = models.ForeignKey(
        League, on_delete=models.SET_NULL, null=True, blank=True,
        related_name='competitions', verbose_name=_('league'),
    )
    sport = models.ForeignKey(Sport, on_delete=models.CASCADE, related_name='competitions')
    name = models.CharField(max_length=200)
    slug = models.SlugField(unique=True)
    country = models.CharField(max_length=100, blank=True)
    logo_url = models.URLField(blank=True)
    provider_id = models.CharField(max_length=100, blank=True)
    is_active = models.BooleanField(default=True)
    priority = models.SmallIntegerField(default=50)

    class Meta:
        db_table = 'competitions'
        verbose_name = _('competition')
        verbose_name_plural = _('competitions')
        ordering = ['priority', 'name']

    def __str__(self):
        return self.name


class Team(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    name = models.CharField(max_length=200)
    short_name = models.CharField(max_length=50, blank=True)
    competition = models.ForeignKey(
        Competition, null=True, blank=True, on_delete=models.SET_NULL, related_name='teams'
    )
    country = models.CharField(max_length=100, blank=True)
    logo_url = models.URLField(blank=True)
    provider_id = models.CharField(max_length=100, blank=True)

    class Meta:
        db_table = 'teams'

    def __str__(self):
        return self.name


class Match(models.Model):
    STATUS_CHOICES = [
        ('scheduled', _('Scheduled')), ('live', _('Live')), ('finished', _('Finished')),
        ('postponed', _('Postponed')), ('cancelled', _('Cancelled')),
    ]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    competition = models.ForeignKey(Competition, on_delete=models.CASCADE, related_name='matches')
    home_team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='home_matches')
    away_team = models.ForeignKey(Team, on_delete=models.CASCADE, related_name='away_matches')
    kickoff_at = models.DateTimeField()
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='scheduled')
    minute = models.SmallIntegerField(null=True, blank=True)
    score_home = models.SmallIntegerField(null=True, blank=True)
    score_away = models.SmallIntegerField(null=True, blank=True)
    provider_id = models.CharField(max_length=100, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'matches'
        ordering = ['kickoff_at']
        indexes = [
            models.Index(fields=['kickoff_at', 'status']),
            models.Index(fields=['status']),
        ]

    def __str__(self):
        return f'{self.home_team} vs {self.away_team}'

    @property
    def score_display(self):
        if self.score_home is not None:
            return f'{self.score_home} - {self.score_away}'
        return None


class Market(models.Model):
    TYPE_CHOICES = [
        # Football
        ('1x2', '1X2'), ('double_chance', 'Double Chance'), ('over_under', 'Over/Under'),
        ('btts', 'BTTS'), ('handicap', 'Handicap'), ('correct_score', 'Correct Score'),
        ('htft', 'HT/FT'), ('first_goalscorer', 'First Goalscorer'), ('corners', 'Corners'),
        ('cards', 'Cards'), ('player_props', 'Player Props'), ('bet_builder', 'Bet Builder'),
        # Basketball
        ('moneyline', 'Moneyline'), ('spread', 'Spread'), ('total_points', 'Total Points'),
        ('quarter_winner', 'Quarter Winner'), ('half_winner', 'Half Winner'),
        # Tennis
        ('match_winner', 'Match Winner'), ('set_winner', 'Set Winner'),
        ('total_sets', 'Total Sets'), ('game_handicap', 'Game Handicap'),
        # Hockey
        ('puck_line', 'Puck Line'), ('period_winner', 'Period Winner'),
    ]
    STATUS_CHOICES = [('open', 'Open'), ('suspended', 'Suspended'), ('closed', 'Closed')]

    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    match = models.ForeignKey(Match, on_delete=models.CASCADE, related_name='markets')
    market_type = models.CharField(max_length=30, choices=TYPE_CHOICES)
    name = models.CharField(max_length=200)
    status = models.CharField(max_length=15, choices=STATUS_CHOICES, default='open')
    provider_id = models.CharField(max_length=100, blank=True)
    specifier = models.CharField(max_length=100, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'markets'
        indexes = [models.Index(fields=['match', 'status'])]

    def __str__(self):
        return self.name


class Selection(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    market = models.ForeignKey(Market, on_delete=models.CASCADE, related_name='selections')
    name = models.CharField(max_length=200)
    odds = models.DecimalField(max_digits=8, decimal_places=3)
    is_suspended = models.BooleanField(default=False)
    result = models.CharField(max_length=10, blank=True)
    provider_id = models.CharField(max_length=100, blank=True)
    updated_at = models.DateTimeField(auto_now=True)

    class Meta:
        db_table = 'selections'

    def __str__(self):
        return f'{self.name} @ {self.odds}'


class OddsHistory(models.Model):
    selection = models.ForeignKey(Selection, on_delete=models.CASCADE, related_name='odds_history')
    odds = models.DecimalField(max_digits=8, decimal_places=3)
    effective_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'odds_history'
        ordering = ['-effective_at']
        indexes = [models.Index(fields=['selection', 'effective_at'])]


class UserFavourite(models.Model):
    TARGET_CHOICES = [('team', 'Team'), ('competition', 'Competition'), ('league', 'League')]
    user = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name='favourites')
    target_type = models.CharField(max_length=15, choices=TARGET_CHOICES)
    target_id = models.UUIDField()
    created_at = models.DateTimeField(default=timezone.now)

    class Meta:
        db_table = 'user_favourites'
        unique_together = [('user', 'target_type', 'target_id')]
