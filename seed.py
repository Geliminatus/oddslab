"""Run: python seed.py"""
import django, os, random
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'goalline.settings')
django.setup()

import random as rnd
from decimal import Decimal
from datetime import timedelta
from django.utils import timezone

from accounts.models import User, UserProfile
from sports.models import Country, Sport, League, Competition, Team, Match, Market, Selection
from tips.models import Tip
from wallet.models import LedgerEntry

rnd.seed(42)
now = timezone.now()

# ── helpers ──────────────────────────────────────────────────────────────────

def odds(lo, hi):
    return Decimal(str(round(rnd.uniform(lo, hi), 2)))

def get_or_make(model, lookup, **defaults):
    obj, _ = model.objects.update_or_create(**lookup, defaults=defaults)
    return obj

# ── sports ────────────────────────────────────────────────────────────────────
sports_cfg = [
    ('Football',   'football',   'football',   '⚽', 1),
    ('Basketball', 'basketball', 'basketball', '🏀', 2),
    ('Tennis',     'tennis',     'tennis',     '🎾', 3),
    ('Hockey',     'hockey',     'hockey',     '🏒', 4),
]
SP = {}
for name, slug, stype, icon, pri in sports_cfg:
    SP[slug] = get_or_make(Sport, {'slug': slug},
                           name=name, sport_type=stype, icon=icon, priority=pri)

# ── countries ─────────────────────────────────────────────────────────────────
countries_cfg = [
    ('England',       'ENG'),
    ('Spain',         'ESP'),
    ('Germany',       'DEU'),
    ('France',        'FRA'),
    ('Italy',         'ITA'),
    ('Tanzania',      'TZA'),
    ('United States', 'USA'),
    ('International', 'INT'),
    ('Africa',        'AFR'),
    ('Europe',        'EUR'),
    ('Kenya',         'KEN'),
    ('Australia',     'AUS'),
]
CT = {}
for name, code in countries_cfg:
    CT[code] = get_or_make(Country, {'code': code}, name=name)

# ── leagues ───────────────────────────────────────────────────────────────────
leagues_cfg = [
    # Football
    ('ENG', 'football', 'Premier League',            'premier-league',  1),
    ('ENG', 'football', 'FA Cup',                    'fa-cup',         10),
    ('ESP', 'football', 'La Liga',                   'la-liga',         2),
    ('ESP', 'football', 'Copa del Rey',               'copa-del-rey',   11),
    ('DEU', 'football', 'Bundesliga',                'bundesliga',       3),
    ('FRA', 'football', 'Ligue 1',                   'ligue-1',          4),
    ('ITA', 'football', 'Serie A',                   'serie-a',          5),
    ('TZA', 'football', 'Tanzania Premier League',   'tanzania-pl',      6),
    ('INT', 'football', 'UEFA Champions League',     'ucl',              7),
    ('INT', 'football', 'UEFA Europa League',        'uel',              8),
    ('AFR', 'football', 'AFCON Qualifiers',          'afcon-q',          9),
    ('INT', 'football', 'FIFA World Cup Qualifiers', 'wcq',              9),
    # Basketball
    ('USA', 'basketball', 'NBA',            'nba',           1),
    ('USA', 'basketball', 'NBA Playoffs',   'nba-playoffs',  2),
    ('EUR', 'basketball', 'EuroLeague',     'euroleague',    3),
    # Tennis
    ('INT', 'tennis', 'Wimbledon',      'wimbledon',      1),
    ('FRA', 'tennis', 'Roland Garros',  'roland-garros',  2),
    ('USA', 'tennis', 'US Open',        'us-open-tennis', 3),
    ('INT', 'tennis', 'ATP Tour',       'atp-tour',       4),
    # Hockey
    ('USA', 'hockey', 'NHL',                   'nhl',   1),
    ('INT', 'hockey', 'IIHF World Championship','iihf',  2),
]
LG = {}
for cc, sp, name, slug, pri in leagues_cfg:
    LG[slug] = get_or_make(League, {'slug': slug},
                           country=CT[cc], sport=SP[sp], name=name, priority=pri)

# ── competitions (one per league) ─────────────────────────────────────────────
# (league_slug, comp_name, comp_slug, country_str, priority)
comps_cfg = [
    ('premier-league',  'Premier League 2024/25',           'pl-2425',      'England',       1),
    ('fa-cup',          'FA Cup 2024/25',                   'fac-2425',     'England',      10),
    ('la-liga',         'La Liga 2024/25',                  'll-2425',      'Spain',         2),
    ('copa-del-rey',    'Copa del Rey 2024/25',             'cdr-2425',     'Spain',        11),
    ('bundesliga',      'Bundesliga 2024/25',               'bun-2425',     'Germany',       3),
    ('ligue-1',         'Ligue 1 2024/25',                  'l1-2425',      'France',        4),
    ('serie-a',         'Serie A 2024/25',                  'sa-2425',      'Italy',         5),
    ('tanzania-pl',     'Tanzania Premier League 2024/25',  'tzpl-2425',    'Tanzania',      6),
    ('ucl',             'UEFA Champions League 2024/25',    'ucl-2425',     'Europe',        7),
    ('uel',             'UEFA Europa League 2024/25',       'uel-2425',     'Europe',        8),
    ('afcon-q',         'AFCON Qualifiers 2025',            'afconq-2025',  'Africa',        9),
    ('wcq',             'World Cup Qualifiers 2026 Africa', 'wcq-2026',     'International', 9),
    ('nba',             'NBA 2024/25',                      'nba-2425',     'USA',           1),
    ('nba-playoffs',    'NBA Playoffs 2025',                'nbap-2025',    'USA',           2),
    ('euroleague',      'EuroLeague 2024/25',               'el-2425',      'Europe',        3),
    ('wimbledon',       'Wimbledon 2025',                   'wim-2025',     'England',       1),
    ('roland-garros',   'Roland Garros 2025',               'rg-2025',      'France',        2),
    ('us-open-tennis',  'US Open Tennis 2025',              'uso-2025',     'USA',           3),
    ('atp-tour',        'ATP Tour 2025',                    'atp-2025',     'International', 4),
    ('nhl',             'NHL 2024/25',                      'nhl-2425',     'USA',           1),
    ('iihf',            'IIHF World Championship 2025',     'iihf-2025',    'International', 2),
]

# rebuild slug→sport map from leagues_cfg
_l2sp = {lslug: SP[sp] for _, sp, _, lslug, _ in leagues_cfg}

COMP = {}
for lslug, cname, cslug, cstr, cpri in comps_cfg:
    COMP[cslug] = get_or_make(Competition, {'slug': cslug},
                              league=LG[lslug], sport=_l2sp[lslug],
                              name=cname, country=cstr, priority=cpri)

# Patch old-slug competitions that existed before leagues
old_patches = {
    'premier-league': ('pl-2425',  LG['premier-league']),
    'la-liga':        ('ll-2425',  LG['la-liga']),
    'serie-a':        ('sa-2425',  LG['serie-a']),
    'bundesliga':     ('bun-2425', LG['bundesliga']),
    'ligue-1':        ('l1-2425',  LG['ligue-1']),
    'ucl':            ('ucl-2425', LG['ucl']),
    'tanzania-pl':    ('tzpl-2425',LG['tanzania-pl']),
}
for old_slug, (new_slug, league) in old_patches.items():
    Competition.objects.filter(slug=old_slug).update(league=league)

# ── teams ─────────────────────────────────────────────────────────────────────
def make_team(name, short, comp_slug=None, country_code=None):
    t, _ = Team.objects.update_or_create(
        name=name,
        defaults={
            'short_name': short,
            'competition': COMP.get(comp_slug),
            'country': CT[country_code].name if country_code else '',
        }
    )
    return t

T = {}
football_teams = [
    # Premier League
    ('Arsenal',            'Arsenal',  'pl-2425',  'ENG'),
    ('Liverpool',          'Liverpool','pl-2425',  'ENG'),
    ('Manchester City',    'Man City', 'pl-2425',  'ENG'),
    ('Chelsea',            'Chelsea',  'pl-2425',  'ENG'),
    ('Tottenham Hotspur',  'Spurs',    'pl-2425',  'ENG'),
    ('Manchester United',  'Man Utd',  'pl-2425',  'ENG'),
    # La Liga
    ('Real Madrid',        'Real Madrid','ll-2425', 'ESP'),
    ('Barcelona',          'Barça',    'll-2425',  'ESP'),
    ('Atletico Madrid',    'Atletico', 'll-2425',  'ESP'),
    ('Sevilla',            'Sevilla',  'll-2425',  'ESP'),
    # Bundesliga
    ('Bayern Munich',      'Bayern',   'bun-2425', 'DEU'),
    ('Borussia Dortmund',  'BVB',      'bun-2425', 'DEU'),
    ('RB Leipzig',         'RB Leipzig','bun-2425','DEU'),
    ('Bayer Leverkusen',   'Leverkusen','bun-2425','DEU'),
    # Ligue 1
    ('PSG',                'PSG',      'l1-2425',  'FRA'),
    ('Marseille',          'Marseille','l1-2425',  'FRA'),
    ('Lyon',               'Lyon',     'l1-2425',  'FRA'),
    ('Monaco',             'Monaco',   'l1-2425',  'FRA'),
    # Serie A
    ('Juventus',           'Juve',     'sa-2425',  'ITA'),
    ('AC Milan',           'Milan',    'sa-2425',  'ITA'),
    ('Inter Milan',        'Inter',    'sa-2425',  'ITA'),
    ('Napoli',             'Napoli',   'sa-2425',  'ITA'),
    # Tanzania
    ('Simba SC',           'Simba',    'tzpl-2425','TZA'),
    ('Young Africans',     'Yanga',    'tzpl-2425','TZA'),
    ('Coastal Union',      'Coastal',  'tzpl-2425','TZA'),
    ('Azam FC',            'Azam',     'tzpl-2425','TZA'),
    # National teams
    ('Tanzania',           'TZA',      None,       'TZA'),
    ('Kenya',              'KEN',      None,       'KEN'),
    ('Uganda',             'UGA',      None,       None),
    ('Ethiopia',           'ETH',      None,       None),
    ('Zambia',             'ZAM',      None,       None),
]
for name, short, cs, cc in football_teams:
    T[name] = make_team(name, short, cs, cc)

nba_teams = [
    ('Los Angeles Lakers',   'Lakers',   'nba-2425', 'USA'),
    ('Boston Celtics',       'Celtics',  'nba-2425', 'USA'),
    ('Golden State Warriors','Warriors', 'nba-2425', 'USA'),
    ('Miami Heat',           'Heat',     'nba-2425', 'USA'),
    ('Chicago Bulls',        'Bulls',    'nba-2425', 'USA'),
    ('Milwaukee Bucks',      'Bucks',    'nba-2425', 'USA'),
    ('Phoenix Suns',         'Suns',     'nbap-2025','USA'),
    ('Brooklyn Nets',        'Nets',     'nbap-2025','USA'),
]
for name, short, cs, cc in nba_teams:
    T[name] = make_team(name, short, cs, cc)

tennis_players = [
    ('Novak Djokovic',   'Djokovic'),
    ('Carlos Alcaraz',   'Alcaraz'),
    ('Jannik Sinner',    'Sinner'),
    ('Daniil Medvedev',  'Medvedev'),
    ('Rafael Nadal',     'Nadal'),
    ('Iga Swiatek',      'Swiatek'),
    ('Aryna Sabalenka',  'Sabalenka'),
    ('Elena Rybakina',   'Rybakina'),
]
for name, short in tennis_players:
    T[name] = make_team(name, short)

nhl_teams = [
    ('Toronto Maple Leafs',  'Toronto', 'nhl-2425', 'USA'),
    ('Montreal Canadiens',   'Montreal','nhl-2425', None),
    ('Boston Bruins',        'Boston',  'nhl-2425', 'USA'),
    ('New York Rangers',     'Rangers', 'nhl-2425', 'USA'),
    ('Chicago Blackhawks',   'Chicago', 'nhl-2425', 'USA'),
    ('Detroit Red Wings',    'Detroit', 'nhl-2425', 'USA'),
]
for name, short, cs, cc in nhl_teams:
    T[name] = make_team(name, short, cs, cc)

# ── matches ───────────────────────────────────────────────────────────────────
def make_match(cslug, home, away, hours, status='scheduled',
               sh=None, sa=None, minute=None):
    m, _ = Match.objects.get_or_create(
        competition=COMP[cslug], home_team=T[home], away_team=T[away],
        defaults={
            'kickoff_at': now + timedelta(hours=hours),
            'status': status, 'score_home': sh, 'score_away': sa, 'minute': minute,
        }
    )
    return m

M = {}
# Football – Premier League
M['ars_liv']   = make_match('pl-2425', 'Arsenal',           'Liverpool',        2)
M['mci_che']   = make_match('pl-2425', 'Manchester City',   'Chelsea',          5)
M['tot_mnu']   = make_match('pl-2425', 'Tottenham Hotspur', 'Manchester United',18)
# Football – La Liga
M['rm_barca']  = make_match('ll-2425', 'Real Madrid',       'Barcelona',       24)
M['atm_sev']   = make_match('ll-2425', 'Atletico Madrid',   'Sevilla',         30)
# Football – Bundesliga
M['bay_bvb']   = make_match('bun-2425','Bayern Munich',     'Borussia Dortmund',48)
M['rbl_lev']   = make_match('bun-2425','RB Leipzig',        'Bayer Leverkusen', 52)
# Football – Ligue 1 (LIVE)
M['psg_mar']   = make_match('l1-2425', 'PSG',               'Marseille',        0,
                             'live', 2, 0, 72)
# Football – Serie A
M['juv_mil']   = make_match('sa-2425', 'Juventus',          'AC Milan',        36)
M['int_nap']   = make_match('sa-2425', 'Inter Milan',       'Napoli',          40)
# Football – Tanzania PL
M['sim_yan']   = make_match('tzpl-2425','Simba SC',         'Young Africans',   6)
M['coa_aza']   = make_match('tzpl-2425','Coastal Union',    'Azam FC',         12)
# Football – UCL
M['rm_bay']    = make_match('ucl-2425','Real Madrid',       'Bayern Munich',    3)
M['ars_int']   = make_match('ucl-2425','Arsenal',           'Inter Milan',      3)
M['mci_psg']   = make_match('ucl-2425','Manchester City',   'PSG',             26)
# Football – International
M['tz_ken']    = make_match('wcq-2026','Tanzania',          'Kenya',           48)
M['zam_eth']   = make_match('wcq-2026','Zambia',            'Ethiopia',        72)
M['tz_uga']    = make_match('afconq-2025','Tanzania',       'Uganda',          96)
# Basketball – NBA  (Bulls vs Bucks is LIVE)
M['lak_cel']   = make_match('nba-2425','Los Angeles Lakers','Boston Celtics',   4)
M['war_hea']   = make_match('nba-2425','Golden State Warriors','Miami Heat',    8)
M['bul_buc']   = make_match('nba-2425','Chicago Bulls',     'Milwaukee Bucks',  0,
                             'live', 88, 92, 36)
M['sun_net']   = make_match('nbap-2025','Phoenix Suns',     'Brooklyn Nets',   24)
# Tennis
M['djok_alc']  = make_match('wim-2025','Novak Djokovic',    'Carlos Alcaraz',   6)
M['sin_med']   = make_match('wim-2025','Jannik Sinner',     'Daniil Medvedev', 10)
M['swi_sab']   = make_match('rg-2025', 'Iga Swiatek',       'Aryna Sabalenka',  4)
# Hockey
M['tor_mon']   = make_match('nhl-2425','Toronto Maple Leafs','Montreal Canadiens',7)
M['bos_ran']   = make_match('nhl-2425','Boston Bruins',     'New York Rangers', 11)

# ── markets & selections ──────────────────────────────────────────────────────
def sel(market, name, lo, hi):
    Selection.objects.get_or_create(
        market=market, name=name, defaults={'odds': odds(lo, hi)}
    )

def football_markets(match):
    m1, _ = Market.objects.get_or_create(match=match, market_type='1x2',
                                          defaults={'name': '1X2 Match Result'})
    sel(m1, 'Home Win', 1.50, 3.50)
    sel(m1, 'Draw',     2.80, 3.60)
    sel(m1, 'Away Win', 1.70, 3.50)

    m2, _ = Market.objects.get_or_create(match=match, market_type='over_under',
                                          defaults={'name': 'Over/Under 2.5 Goals',
                                                    'specifier': 'total=2.5'})
    sel(m2, 'Over 2.5',  1.65, 2.20)
    sel(m2, 'Under 2.5', 1.65, 2.20)

    m3, _ = Market.objects.get_or_create(match=match, market_type='btts',
                                          defaults={'name': 'Both Teams to Score'})
    sel(m3, 'Yes', 1.55, 2.10)
    sel(m3, 'No',  1.75, 2.20)

    m4, _ = Market.objects.get_or_create(match=match, market_type='double_chance',
                                          defaults={'name': 'Double Chance'})
    sel(m4, '1X', 1.10, 1.45)
    sel(m4, '12', 1.20, 1.55)
    sel(m4, 'X2', 1.30, 1.75)

def basketball_markets(match):
    m1, _ = Market.objects.get_or_create(match=match, market_type='moneyline',
                                          defaults={'name': 'Moneyline'})
    sel(m1, f'{match.home_team.short_name} Win', 1.60, 2.40)
    sel(m1, f'{match.away_team.short_name} Win', 1.60, 2.40)

    sp = rnd.choice([3.5, 5.5, 7.5, 10.5])
    m2, _ = Market.objects.get_or_create(match=match, market_type='spread',
                                          defaults={'name': f'Spread ({sp:g})',
                                                    'specifier': f'spread={sp}'})
    sel(m2, f'Home -{sp:g}', 1.85, 1.95)
    sel(m2, f'Away +{sp:g}', 1.85, 1.95)

    tot = rnd.choice([210.5, 215.5, 220.5, 225.5])
    m3, _ = Market.objects.get_or_create(match=match, market_type='total_points',
                                          defaults={'name': f'Total Points {tot:g}',
                                                    'specifier': f'total={tot}'})
    sel(m3, f'Over {tot:g}',  1.85, 1.95)
    sel(m3, f'Under {tot:g}', 1.85, 1.95)

def tennis_markets(match):
    h = match.home_team.short_name or match.home_team.name
    a = match.away_team.short_name or match.away_team.name
    m1, _ = Market.objects.get_or_create(match=match, market_type='match_winner',
                                          defaults={'name': 'Match Winner'})
    sel(m1, h, 1.40, 2.80)
    sel(m1, a, 1.40, 2.80)

    m2, _ = Market.objects.get_or_create(match=match, market_type='total_sets',
                                          defaults={'name': 'Total Sets'})
    sel(m2, 'Over 3.5',  1.60, 2.20)
    sel(m2, 'Under 3.5', 1.65, 2.10)

def hockey_markets(match):
    m1, _ = Market.objects.get_or_create(match=match, market_type='1x2',
                                          defaults={'name': 'Moneyline (1X2)'})
    sel(m1, 'Home Win', 1.75, 2.80)
    sel(m1, 'Draw',     4.00, 5.50)
    sel(m1, 'Away Win', 1.75, 2.80)

    m2, _ = Market.objects.get_or_create(match=match, market_type='puck_line',
                                          defaults={'name': 'Puck Line (-1.5)',
                                                    'specifier': 'spread=1.5'})
    sel(m2, 'Home -1.5', 1.65, 2.10)
    sel(m2, 'Away +1.5', 1.65, 2.10)

    m3, _ = Market.objects.get_or_create(match=match, market_type='over_under',
                                          defaults={'name': 'Over/Under 5.5 Goals',
                                                    'specifier': 'total=5.5'})
    sel(m3, 'Over 5.5',  1.85, 1.95)
    sel(m3, 'Under 5.5', 1.85, 1.95)

football_comps = {'pl-2425','fac-2425','ll-2425','cdr-2425','bun-2425','l1-2425',
                  'sa-2425','tzpl-2425','ucl-2425','uel-2425','afconq-2025','wcq-2026'}
basketball_comps = {'nba-2425','nbap-2025','el-2425'}
tennis_comps = {'wim-2025','rg-2025','uso-2025','atp-2025'}
hockey_comps = {'nhl-2425','iihf-2025'}

for match in Match.objects.select_related('competition').filter(
        status__in=['scheduled', 'live']):
    slug = match.competition.slug
    if slug in football_comps:
        football_markets(match)
    elif slug in basketball_comps:
        basketball_markets(match)
    elif slug in tennis_comps:
        tennis_markets(match)
    elif slug in hockey_comps:
        hockey_markets(match)

# ── tips ──────────────────────────────────────────────────────────────────────
tips_data = [
    # ── free tips ─────────────────────────────────────────────────────────────
    dict(mk='ars_liv', mtype='over_under', pred='Over 2.5 Goals', o='1.85',
         conf=4, ttype='free', price='0', analyst='GoalLine Pro',
         reason='Both Arsenal and Liverpool average 3+ goals in recent head-to-heads.'),
    dict(mk='lak_cel', mtype='moneyline', pred='Boston Celtics Win', o='1.90',
         conf=3, ttype='free', price='0', analyst='Hoops Expert',
         reason='Celtics have the best home record in the East this season.'),
    dict(mk='djok_alc', mtype='match_winner', pred='Carlos Alcaraz Win', o='2.10',
         conf=3, ttype='free', price='0', analyst='Tennis Insider',
         reason='Alcaraz has been dominant on grass this year with 8 straight wins.'),
    dict(mk='sim_yan', mtype='btts', pred='Both Teams to Score: Yes', o='1.75',
         conf=4, ttype='free', price='0', analyst='Swahili Sports',
         reason='The Kariakoo Derby consistently delivers goals from both sides.'),
    dict(mk='tor_mon', mtype='over_under', pred='Over 5.5 Goals', o='1.90',
         conf=3, ttype='free', price='0', analyst='Puck Analyst',
         reason='Toronto vs Montreal fixtures have averaged 6.2 goals in their last 5 NHL meetings.'),
    # ── paid tips ─────────────────────────────────────────────────────────────
    dict(mk='rm_barca', mtype='1x2', pred='Real Madrid Win — El Clásico', o='2.20',
         conf=5, ttype='paid', price='1000', analyst='La Liga Expert',
         reason='Real Madrid are 5W-1D-0L in home El Clásicos at the Bernabéu since 2019. '
                'Key injury to Pedri and Gavi fitness concerns weaken Barça\'s press.'),
    dict(mk='rm_bay', mtype='1x2', pred='Both Teams Score — UCL Clash', o='1.70',
         conf=5, ttype='paid', price='1500', analyst='UCL Specialist',
         reason='Advanced stats (xG, shot quality) put this at 89% probability. '
                'Neither team has kept a clean sheet in the last 5 UCL knockout games.'),
    dict(mk='sun_net', mtype='spread', pred='Phoenix Suns -7.5', o='1.90',
         conf=4, ttype='paid', price='1000', analyst='NBA Guru',
         reason='Suns are 9-2 ATS at home this playoffs. Booker is averaging 34 PPG in '
                'this series and the Nets have the worst road defensive rating remaining.'),
    dict(mk='tz_ken', mtype='1x2', pred='Tanzania Win (WCQ)', o='2.40',
         conf=4, ttype='paid', price='1000', analyst='East Africa Scout',
         reason='Taifa Stars have won their last 4 home WCQ qualifiers. Mbwana Samatta '
                'returns from injury and Kenya are missing three first-choice defenders.'),
    dict(mk='swi_sab', mtype='match_winner', pred='Iga Swiatek Win', o='1.65',
         conf=5, ttype='paid', price='1200', analyst='Clay Court Analyst',
         reason='Swiatek has not lost at Roland Garros in 3 years (26-0 record). '
                'She leads head-to-head vs Sabalenka 5-1 on clay surfaces.'),
]

for td in tips_data:
    match = M.get(td['mk'])
    if not match:
        continue
    Tip.objects.get_or_create(
        match=match, prediction=td['pred'],
        defaults=dict(
            market_type=td['mtype'],
            odds=Decimal(td['o']),
            confidence=td['conf'],
            tip_type=td['ttype'],
            price=Decimal(td['price']),
            analyst_name=td['analyst'],
            reasoning=td['reason'],
        )
    )

# ── users ─────────────────────────────────────────────────────────────────────
if not User.objects.filter(phone='+255700000001').exists():
    u = User.objects.create_user(
        phone='+255700000001', email='demo@goalline.tz', password='Demo1234!',
        date_of_birth='1990-01-15', kyc_tier=2, status='active',
        phone_verified=True, email_verified=True,
    )
    UserProfile.objects.create(user=u, full_name='Demo User')
    LedgerEntry.objects.create(
        user=u, account='cash', direction='credit', amount=Decimal('500000'),
        currency='TZS', entry_type='deposit', reference='seed-deposit',
        idempotency_key='seed-initial-deposit',
    )
    print('Created demo user: phone=+255700000001, password=Demo1234!, balance=500,000 TZS')

if not User.objects.filter(phone='+255000000000').exists():
    admin = User.objects.create_superuser(
        phone='+255000000000', email='admin@goalline.tz', password='Admin1234!'
    )
    UserProfile.objects.create(user=admin, full_name='Super Admin')
    print('Created admin: phone=+255000000000, password=Admin1234!')

print('\nSeed complete:')
print(f'  Sports:       {Sport.objects.count()}')
print(f'  Countries:    {Country.objects.count()}')
print(f'  Leagues:      {League.objects.count()}')
print(f'  Competitions: {Competition.objects.count()}')
print(f'  Teams:        {Team.objects.count()}')
print(f'  Matches:      {Match.objects.count()}')
print(f'  Markets:      {Market.objects.count()}')
print(f'  Selections:   {Selection.objects.count()}')
print(f'  Tips:         {Tip.objects.count()}')
print(f'  Users:        {User.objects.count()}')
