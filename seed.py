"""Run: python manage.py shell < seed.py"""
import django, os, sys
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'goalline.settings')
django.setup()

from django.utils import timezone
from datetime import timedelta
from decimal import Decimal

from accounts.models import User, UserProfile
from sports.models import Sport, Competition, Team, Match, Market, Selection

# --- Sport ---
football, _ = Sport.objects.get_or_create(name='Football', slug='football')

# --- Competitions ---
comps_data = [
    ('Premier League', 'premier-league', 'England', 1),
    ('La Liga', 'la-liga', 'Spain', 2),
    ('Serie A', 'serie-a', 'Italy', 3),
    ('Bundesliga', 'bundesliga', 'Germany', 4),
    ('Ligue 1', 'ligue-1', 'France', 5),
    ('UEFA Champions League', 'ucl', 'Europe', 6),
    ('Tanzania Premier League', 'tanzania-pl', 'Tanzania', 7),
]
comps = {}
for name, slug, country, priority in comps_data:
    c, _ = Competition.objects.get_or_create(
        slug=slug, defaults=dict(sport=football, name=name, country=country, priority=priority)
    )
    comps[slug] = c

# --- Teams ---
teams_data = {
    'premier-league': [
        ('Manchester City', 'Man City'), ('Arsenal', 'Arsenal'),
        ('Liverpool', 'Liverpool'), ('Chelsea', 'Chelsea'),
    ],
    'la-liga': [('Real Madrid', 'Real Madrid'), ('Barcelona', 'Barça')],
    'ucl': [],
}

teams = {}
for slug, tlist in teams_data.items():
    for name, short in tlist:
        t, _ = Team.objects.get_or_create(name=name, defaults={'short_name': short, 'competition': comps[slug]})
        teams[name] = t

# Ensure all needed teams exist
for name, short in [('Borussia Dortmund', 'BVB'), ('Bayern Munich', 'Bayern'),
                     ('PSG', 'PSG'), ('Marseille', 'Marseille'), ('Juventus', 'Juve'), ('AC Milan', 'Milan')]:
    t, _ = Team.objects.get_or_create(name=name, defaults={'short_name': short})
    teams[name] = t

now = timezone.now()

def make_match(comp_slug, home, away, hours_offset, status='scheduled', score_home=None, score_away=None, minute=None):
    m, _ = Match.objects.get_or_create(
        competition=comps[comp_slug],
        home_team=teams[home],
        away_team=teams[away],
        defaults={
            'kickoff_at': now + timedelta(hours=hours_offset),
            'status': status,
            'score_home': score_home,
            'score_away': score_away,
            'minute': minute,
        }
    )
    return m

matches = [
    make_match('premier-league', 'Arsenal', 'Liverpool', 2),
    make_match('premier-league', 'Manchester City', 'Chelsea', 5),
    make_match('ucl', 'Real Madrid', 'Borussia Dortmund', 48),
    make_match('la-liga', 'Barcelona', 'Real Madrid', 24),
    make_match('ucl', 'Bayern Munich', 'PSG', 'live' and 0.5 or 72, status='live', score_home=1, score_away=0, minute=67),
]
# Fix: last one is live
live_match = Match.objects.filter(home_team=teams['Bayern Munich']).first()
if live_match:
    live_match.status = 'live'; live_match.score_home = 1; live_match.score_away = 0; live_match.minute = 67
    live_match.kickoff_at = now - timedelta(hours=1); live_match.save()

def add_markets(match):
    m1, _ = Market.objects.get_or_create(match=match, market_type='1x2', defaults={'name': '1X2 Match Result'})
    for name, odds in [('Home', Decimal('2.10')), ('Draw', Decimal('3.40')), ('Away', Decimal('3.50'))]:
        Selection.objects.get_or_create(market=m1, name=name, defaults={'odds': odds})

    m2, _ = Market.objects.get_or_create(match=match, market_type='over_under', defaults={'name': 'Over/Under 2.5 Goals', 'specifier': 'total=2.5'})
    for name, odds in [('Over 2.5', Decimal('1.85')), ('Under 2.5', Decimal('1.95'))]:
        Selection.objects.get_or_create(market=m2, name=name, defaults={'odds': odds})

    m3, _ = Market.objects.get_or_create(match=match, market_type='btts', defaults={'name': 'Both Teams to Score'})
    for name, odds in [('Yes', Decimal('1.70')), ('No', Decimal('2.10'))]:
        Selection.objects.get_or_create(market=m3, name=name, defaults={'odds': odds})

    m4, _ = Market.objects.get_or_create(match=match, market_type='double_chance', defaults={'name': 'Double Chance'})
    for name, odds in [('1X', Decimal('1.25')), ('12', Decimal('1.40')), ('X2', Decimal('1.75'))]:
        Selection.objects.get_or_create(market=m4, name=name, defaults={'odds': odds})

for match in Match.objects.all():
    add_markets(match)

# --- Users ---
if not User.objects.filter(phone='+255700000001').exists():
    u = User.objects.create_user(
        phone='+255700000001', email='demo@goalline.tz', password='Demo1234!',
        date_of_birth='1990-01-15', kyc_tier=2, status='active',
        phone_verified=True, email_verified=True,
    )
    UserProfile.objects.create(user=u, full_name='Demo User')
    from wallet.models import LedgerEntry
    LedgerEntry.objects.create(
        user=u, account='cash', direction='credit', amount=Decimal('500000'),
        currency='TZS', entry_type='deposit', reference='seed-deposit',
        idempotency_key='seed-initial-deposit',
    )
    print(f'Created demo user: phone=+255700000001, password=Demo1234!, balance=500,000 TZS')

if not User.objects.filter(phone='+255000000000').exists():
    admin = User.objects.create_superuser(
        phone='+255000000000', email='admin@goalline.tz', password='Admin1234!'
    )
    UserProfile.objects.create(user=admin, full_name='Super Admin')
    print('Created admin: phone=+255000000000, password=Admin1234!')

print(f'\nSeed complete:')
print(f'  Competitions: {Competition.objects.count()}')
print(f'  Teams: {Team.objects.count()}')
print(f'  Matches: {Match.objects.count()}')
print(f'  Markets: {Market.objects.count()}')
print(f'  Selections: {Selection.objects.count()}')
print(f'  Users: {User.objects.count()}')
