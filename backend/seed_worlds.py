"""One-time seed script: creates 4 scenario Worlds and historically-plausible
Countries per world. Idempotent (re-runnable) via dedup checks.

Run from backend dir with PYTHONPATH set to the backend folder, then:
  ./venv/Scripts/python.exe seed_worlds.py
"""
import asyncio
import hashlib
import random

from sqlalchemy import select, text

from app.core.database import async_session, engine
from app.models.game import World, Country


# ---------------------------------------------------------------------------
# Deterministic helpers (stable across reruns so values stay consistent)
# ---------------------------------------------------------------------------
def _rng(name: str) -> random.Random:
    seed = int(hashlib.sha256(name.encode()).hexdigest()[:16], 16)
    return random.Random(seed)


RESOURCE_POOL = [
    "oil", "steel", "coal", "iron", "gold", "uranium", "wheat", "rubber",
    "timber", "natural_gas", "diamonds", "silver", "copper", "aluminum",
    "rare_earth", "fish", "textiles", "electronics", "tech",
]

PER_CAPITA = {
    "ww1":      {"major": 3500, "regional": 2200, "minor": 1400},
    "ww2":      {"major": 7000, "regional": 3500, "minor": 1800},
    "cold_war": {"major": 9000, "regional": 4000, "minor": 2000},
    "modern":   {"major": 55000, "regional": 18000, "minor": 6000},
}
TREASURY_RATIO = {"major": 0.15, "regional": 0.08, "minor": 0.04}
MIL_FRAC = {"major": 0.07, "regional": 0.025, "minor": 0.008}
TECH_BASE = {"ww1": 2, "ww2": 4, "cold_war": 6, "modern": 10}
TIER_TECH_OFFSET = {"major": 2, "regional": 1, "minor": 0}
TIER_INFL = {"major": (70, 100), "regional": (30, 60), "minor": (10, 35)}
TIER_STAB = {"major": (55, 95), "regional": (40, 90), "minor": (30, 85)}
TIER_APPR = {"major": (55, 95), "regional": (45, 92), "minor": (40, 90)}
TIER_TAX = {"major": (12, 35), "regional": (8, 38), "minor": (5, 40)}

TIER_STATUS = {
    "major": "Leading global power of the era",
    "regional": "Significant regional power",
    "minor": "Minor state",
}


def _build_country(spec: dict, era: str, majors: list):
    name = spec["name"]
    pop = spec["pop"]
    tier = spec.get("tier", "regional")
    r = _rng(name + era)

    gdp_billions = pop * PER_CAPITA[era][tier] / 1e9
    treasury = gdp_billions * 1e9 * TREASURY_RATIO[tier]
    manpower = int(pop * r.uniform(0.18, 0.25))
    military_power = int(pop * MIL_FRAC[tier])
    tech = min(15, TECH_BASE[era] + TIER_TECH_OFFSET[tier] + r.randint(0, 1))
    infl = r.randint(*TIER_INFL[tier])
    stab = float(r.randint(*TIER_STAB[tier]))
    appr = float(r.randint(*TIER_APPR[tier]))
    tax = round(r.uniform(*TIER_TAX[tier]), 1)

    resources = spec.get("resources") or [
        r.choice(RESOURCE_POOL) for _ in range(r.randint(2, 4))
    ]
    # alliances: pick 0-2 from the world's major powers (excluding self)
    pool = [m for m in majors if m != name]
    alliances = []
    if pool:
        r.shuffle(pool)
        for m in pool:
            if len(alliances) >= 2:
                break
            if r.random() < 0.3:
                alliances.append(m)

    meta = {
        "resources": resources,
        "historical_status": spec.get("status", TIER_STATUS[tier]),
        "alliances": alliances,
    }

    return Country(
        name=name,
        code=spec.get("code"),
        flag=spec.get("flag"),
        capital=spec.get("capital"),
        leader_name=spec.get("leader"),
        government_type=spec.get("gov"),
        stability=stab,
        meta=meta,
        population=pop,
        treasury=round(treasury, 2),
        manpower=manpower,
        gdp=round(gdp_billions, 2),
        technology_level=tech,
        public_approval=appr,
        military_power=military_power,
        influence=infl,
        tax_rate=tax,
        at_war=False,
        war_exhaustion=0.0,
    )


# ---------------------------------------------------------------------------
# World specifications
# ---------------------------------------------------------------------------
WORLD_SPECS = [
    {
        "name": "WORLD WAR I",
        "era": "ww1",
        "start_year": 1914,
        "end_year": 1918,
        "description": (
            "The Great War (1914-1918): a global conflict centered in Europe "
            "between the Allies and the Central Powers, reshaping empires and "
            "ushering in modern industrial warfare."
        ),
        "theme": {"primary": "#b08d57", "accent": "#8a6d3b", "background": "#1a1714"},
        "major_powers": [
            "United Kingdom", "France", "German Empire", "Russian Empire",
            "Austria-Hungary", "United States", "Italy", "Ottoman Empire",
        ],
        "countries": [
            {"name": "United Kingdom", "code": "GBR", "flag": "🇬🇧", "capital": "London", "gov": "monarchy", "pop": 45_000_000, "tier": "major", "leader": "George V", "status": "Leading Allied naval and imperial power"},
            {"name": "France", "code": "FRA", "flag": "🇫🇷", "capital": "Paris", "gov": "republic", "pop": 40_000_000, "tier": "major", "leader": "Raymond Poincaré", "status": "Principal Allied land power on the Western Front"},
            {"name": "German Empire", "code": "DEU", "flag": "🇩🇪", "capital": "Berlin", "gov": "monarchy", "pop": 65_000_000, "tier": "major", "leader": "Wilhelm II", "status": "Central Powers leader"},
            {"name": "Russian Empire", "code": "RUS", "flag": "🇷🇺", "capital": "Petrograd", "gov": "monarchy", "pop": 170_000_000, "tier": "major", "leader": "Nicholas II", "status": "Vast Eastern Front belligerent"},
            {"name": "Austria-Hungary", "code": "AUT", "flag": "🇦🇹", "capital": "Vienna", "gov": "monarchy", "pop": 50_000_000, "tier": "major", "leader": "Franz Joseph I", "status": "Central Powers multi-ethnic empire"},
            {"name": "United States", "code": "USA", "flag": "🇺🇸", "capital": "Washington D.C.", "gov": "republic", "pop": 98_000_000, "tier": "major", "leader": "Woodrow Wilson", "status": "Late-entrant Allied industrial giant"},
            {"name": "Italy", "code": "ITA", "flag": "🇮🇹", "capital": "Rome", "gov": "monarchy", "pop": 36_000_000, "tier": "major", "leader": "Victor Emmanuel III", "status": "Allied power from 1915"},
            {"name": "Ottoman Empire", "code": "TUR", "flag": "🇹🇷", "capital": "Constantinople", "gov": "monarchy", "pop": 24_000_000, "tier": "major", "leader": "Mehmed V", "status": "Central Powers, contested Middle East"},
            {"name": "Belgium", "code": "BEL", "flag": "🇧🇪", "capital": "Brussels", "gov": "monarchy", "pop": 7_500_000, "tier": "regional", "leader": "Albert I", "status": "Invaded Allied nation"},
            {"name": "Serbia", "code": "SRB", "flag": "🇷🇸", "capital": "Belgrade", "gov": "monarchy", "pop": 4_500_000, "tier": "minor", "leader": "Peter I", "status": "Flashpoint of the conflict"},
            {"name": "Japan", "code": "JPN", "flag": "🇯🇵", "capital": "Tokyo", "gov": "monarchy", "pop": 53_000_000, "tier": "regional", "leader": "Yoshihito", "status": "Allied power in the Pacific"},
            {"name": "Canada", "code": "CAN", "flag": "🇨🇦", "capital": "Ottawa", "gov": "monarchy", "pop": 7_800_000, "tier": "regional", "leader": "Robert Borden", "status": "British dominion contributor"},
            {"name": "Australia", "code": "AUS", "flag": "🇦🇺", "capital": "Canberra", "gov": "monarchy", "pop": 4_900_000, "tier": "minor", "leader": "Andrew Fisher", "status": "British dominion contributor"},
            {"name": "British Raj", "code": "IND", "flag": "🇮🇳", "capital": "Delhi", "gov": "monarchy", "pop": 315_000_000, "tier": "regional", "leader": "George V (Emperor)", "status": "Crown jewel of the British Empire"},
            {"name": "Romania", "code": "ROU", "flag": "🇷🇴", "capital": "Bucharest", "gov": "monarchy", "pop": 7_200_000, "tier": "minor", "leader": "Ferdinand I", "status": "Allied Balkan state"},
            {"name": "Bulgaria", "code": "BGR", "flag": "🇧🇬", "capital": "Sofia", "gov": "monarchy", "pop": 4_300_000, "tier": "minor", "leader": "Ferdinand I", "status": "Central Powers Balkan ally"},
            {"name": "Greece", "code": "GRC", "flag": "🇬🇷", "capital": "Athens", "gov": "monarchy", "pop": 4_800_000, "tier": "minor", "leader": "Constantine I", "status": "Allied Balkan state"},
            {"name": "Portugal", "code": "PRT", "flag": "🇵🇹", "capital": "Lisbon", "gov": "republic", "pop": 6_000_000, "tier": "minor", "leader": "Bernardino Machado", "status": "Allied Atlantic power"},
        ],
    },
    {
        "name": "WORLD WAR II",
        "era": "ww2",
        "start_year": 1939,
        "end_year": 1945,
        "description": (
            "The Second World War (1939-1945): the deadliest conflict in human "
            "history, pitting the Allies against the Axis across Europe, Africa, "
            "Asia and the Pacific, ending with the dawn of the nuclear age."
        ),
        "theme": {"primary": "#c0392b", "accent": "#7f8c8d", "background": "#1b1111"},
        "major_powers": [
            "United States", "Nazi Germany", "Soviet Union", "United Kingdom",
            "France", "Italy", "Japan", "China",
        ],
        "countries": [
            {"name": "United States", "code": "USA", "flag": "🇺🇸", "capital": "Washington D.C.", "gov": "republic", "pop": 132_000_000, "tier": "major", "leader": "Franklin D. Roosevelt", "status": "Allied industrial and atomic superpower"},
            {"name": "Nazi Germany", "code": "DEU", "flag": "🇩🇪", "capital": "Berlin", "gov": "dictatorship", "pop": 80_000_000, "tier": "major", "leader": "Adolf Hitler", "status": "Axis hegemon of Europe"},
            {"name": "Soviet Union", "code": "SUN", "flag": "🇷🇺", "capital": "Moscow", "gov": "communism", "pop": 170_000_000, "tier": "major", "leader": "Joseph Stalin", "status": "Eastern Front colossus"},
            {"name": "United Kingdom", "code": "GBR", "flag": "🇬🇧", "capital": "London", "gov": "monarchy", "pop": 48_000_000, "tier": "major", "leader": "Winston Churchill", "status": "Allied bulwark against the Axis"},
            {"name": "France", "code": "FRA", "flag": "🇫🇷", "capital": "Paris", "gov": "republic", "pop": 42_000_000, "tier": "major", "leader": "Charles de Gaulle", "status": "Liberated Allied founder"},
            {"name": "Italy", "code": "ITA", "flag": "🇮🇹", "capital": "Rome", "gov": "dictatorship", "pop": 44_000_000, "tier": "major", "leader": "Benito Mussolini", "status": "Axis Mediterranean power"},
            {"name": "Japan", "code": "JPN", "flag": "🇯🇵", "capital": "Tokyo", "gov": "monarchy", "pop": 73_000_000, "tier": "major", "leader": "Hirohito", "status": "Axis Pacific empire"},
            {"name": "China", "code": "CHN", "flag": "🇨🇳", "capital": "Chongqing", "gov": "republic", "pop": 460_000_000, "tier": "major", "leader": "Chiang Kai-shek", "status": "Allied Asian theater giant"},
            {"name": "Poland", "code": "POL", "flag": "🇵🇱", "capital": "Warsaw", "gov": "republic", "pop": 35_000_000, "tier": "regional", "leader": "Władysław Sikorski", "status": "Invaded Allied nation"},
            {"name": "Canada", "code": "CAN", "flag": "🇨🇦", "capital": "Ottawa", "gov": "monarchy", "pop": 11_000_000, "tier": "regional", "leader": "William Lyon Mackenzie King", "status": "Allied dominion contributor"},
            {"name": "Australia", "code": "AUS", "flag": "🇦🇺", "capital": "Canberra", "gov": "monarchy", "pop": 7_000_000, "tier": "minor", "leader": "John Curtin", "status": "Allied Pacific contributor"},
            {"name": "British Raj", "code": "IND", "flag": "🇮🇳", "capital": "Delhi", "gov": "monarchy", "pop": 390_000_000, "tier": "regional", "leader": "George VI (Emperor)", "status": "Crucial Allied manpower source"},
            {"name": "New Zealand", "code": "NZL", "flag": "🇳🇿", "capital": "Wellington", "gov": "monarchy", "pop": 1_600_000, "tier": "minor", "leader": "Peter Fraser", "status": "Allied Pacific contributor"},
            {"name": "South Africa", "code": "ZAF", "flag": "🇿🇦", "capital": "Pretoria", "gov": "republic", "pop": 10_000_000, "tier": "minor", "leader": "Jan Smuts", "status": "Allied African contributor"},
            {"name": "Brazil", "code": "BRA", "flag": "🇧🇷", "capital": "Rio de Janeiro", "gov": "republic", "pop": 41_000_000, "tier": "regional", "leader": "Getúlio Vargas", "status": "Allied South American power"},
            {"name": "Netherlands", "code": "NLD", "flag": "🇳🇱", "capital": "Amsterdam", "gov": "monarchy", "pop": 9_000_000, "tier": "minor", "leader": "Wilhelmina", "status": "Invaded Allied nation"},
            {"name": "Belgium", "code": "BEL", "flag": "🇧🇪", "capital": "Brussels", "gov": "monarchy", "pop": 8_400_000, "tier": "minor", "leader": "Leopold III", "status": "Invaded Allied nation"},
            {"name": "Norway", "code": "NOR", "flag": "🇳🇴", "capital": "Oslo", "gov": "monarchy", "pop": 3_000_000, "tier": "minor", "leader": "Haakon VII", "status": "Invaded Allied nation"},
            {"name": "Denmark", "code": "DNK", "flag": "🇩🇰", "capital": "Copenhagen", "gov": "monarchy", "pop": 3_800_000, "tier": "minor", "leader": "Christian X", "status": "Invaded neutral-turned-Allied"},
            {"name": "Finland", "code": "FIN", "flag": "🇫🇮", "capital": "Helsinki", "gov": "republic", "pop": 3_700_000, "tier": "minor", "leader": "Carl Gustaf Mannerheim", "status": "Defender against Soviet expansion"},
            {"name": "Greece", "code": "GRC", "flag": "🇬🇷", "capital": "Athens", "gov": "republic", "pop": 7_200_000, "tier": "minor", "leader": "Ioannis Metaxas", "status": "Allied Balkan defender"},
            {"name": "Yugoslavia", "code": "YUG", "flag": "🇷🇸", "capital": "Belgrade", "gov": "monarchy", "pop": 16_000_000, "tier": "minor", "leader": "Peter II", "status": "Invaded Allied Balkan state"},
            {"name": "Romania", "code": "ROU", "flag": "🇷🇴", "capital": "Bucharest", "gov": "monarchy", "pop": 20_000_000, "tier": "regional", "leader": "Ion Antonescu", "status": "Contested Axis-aligned state"},
            {"name": "Mexico", "code": "MEX", "flag": "🇲🇽", "capital": "Mexico City", "gov": "republic", "pop": 19_000_000, "tier": "minor", "leader": "Manuel Ávila Camacho", "status": "Sympathetic neutral supplier"},
        ],
    },
    {
        "name": "COLD WAR",
        "era": "cold_war",
        "start_year": 1947,
        "end_year": 1991,
        "description": (
            "The Cold War (1947-1991): a decades-long geopolitical standoff "
            "between the Western bloc led by the United States and the Eastern "
            "bloc led by the Soviet Union, defined by proxy wars, nuclear "
            "deterrence and ideological competition."
        ),
        "theme": {"primary": "#2980b9", "accent": "#16a085", "background": "#0f1620"},
        "major_powers": [
            "United States", "Soviet Union", "China", "United Kingdom",
            "France", "West Germany",
        ],
        "countries": [
            {"name": "United States", "code": "USA", "flag": "🇺🇸", "capital": "Washington D.C.", "gov": "republic", "pop": 248_000_000, "tier": "major", "leader": "Ronald Reagan", "status": "Leader of the Western bloc"},
            {"name": "Soviet Union", "code": "SUN", "flag": "🇷🇺", "capital": "Moscow", "gov": "communism", "pop": 290_000_000, "tier": "major", "leader": "Mikhail Gorbachev", "status": "Leader of the Eastern bloc"},
            {"name": "China", "code": "CHN", "flag": "🇨🇳", "capital": "Beijing", "gov": "communism", "pop": 1_100_000_000, "tier": "major", "leader": "Deng Xiaoping", "status": "Rising communist giant"},
            {"name": "United Kingdom", "code": "GBR", "flag": "🇬🇧", "capital": "London", "gov": "monarchy", "pop": 57_000_000, "tier": "major", "leader": "Margaret Thatcher", "status": "Western European ally"},
            {"name": "France", "code": "FRA", "flag": "🇫🇷", "capital": "Paris", "gov": "republic", "pop": 56_000_000, "tier": "major", "leader": "François Mitterrand", "status": "Western European ally"},
            {"name": "West Germany", "code": "DEU", "flag": "🇩🇪", "capital": "Bonn", "gov": "republic", "pop": 62_000_000, "tier": "major", "leader": "Helmut Kohl", "status": "Western European economic power"},
            {"name": "East Germany", "code": "DDR", "flag": "🇩🇪", "capital": "East Berlin", "gov": "communism", "pop": 16_000_000, "tier": "regional", "leader": "Erich Honecker", "status": "Eastern European satellite"},
            {"name": "Cuba", "code": "CUB", "flag": "🇨🇺", "capital": "Havana", "gov": "communism", "pop": 10_000_000, "tier": "regional", "leader": "Fidel Castro", "status": "Soviet ally in the Americas"},
            {"name": "North Korea", "code": "PRK", "flag": "🇰🇵", "capital": "Pyongyang", "gov": "communism", "pop": 22_000_000, "tier": "regional", "leader": "Kim Il-sung", "status": "Isolated communist state"},
            {"name": "South Korea", "code": "KOR", "flag": "🇰🇷", "capital": "Seoul", "gov": "republic", "pop": 43_000_000, "tier": "regional", "leader": "Roh Tae-woo", "status": "US-aligned industrializing state"},
            {"name": "North Vietnam", "code": "VNM", "flag": "🇻🇳", "capital": "Hanoi", "gov": "communism", "pop": 34_000_000, "tier": "regional", "leader": "Ho Chi Minh", "status": "Communist proxy-war front"},
            {"name": "Poland", "code": "POL", "flag": "🇵🇱", "capital": "Warsaw", "gov": "communism", "pop": 38_000_000, "tier": "regional", "leader": "Wojciech Jaruzelski", "status": "Eastern European satellite"},
            {"name": "Czechoslovakia", "code": "CSK", "flag": "🇨🇿", "capital": "Prague", "gov": "communism", "pop": 16_000_000, "tier": "minor", "leader": "Gustáv Husák", "status": "Eastern European satellite"},
            {"name": "Egypt", "code": "EGY", "flag": "🇪🇬", "capital": "Cairo", "gov": "republic", "pop": 52_000_000, "tier": "regional", "leader": "Hosni Mubarak", "status": "Non-aligned Middle Eastern power"},
            {"name": "India", "code": "IND", "flag": "🇮🇳", "capital": "New Delhi", "gov": "republic", "pop": 820_000_000, "tier": "regional", "leader": "Rajiv Gandhi", "status": "Non-aligned emerging giant"},
            {"name": "Japan", "code": "JPN", "flag": "🇯🇵", "capital": "Tokyo", "gov": "monarchy", "pop": 123_000_000, "tier": "regional", "leader": "Akihito", "status": "US-aligned economic powerhouse"},
        ],
    },
    {
        "name": "MODERN WORLD",
        "era": "modern",
        "start_year": 2025,
        "end_year": None,
        "description": (
            "The Modern World (2025-present): a multipolar global order of "
            "sovereign nations competing through economics, technology, "
            "diplomacy and military strength in an interconnected era."
        ),
        "theme": {"primary": "#27ae60", "accent": "#1abc9c", "background": "#0e1a14"},
        "major_powers": [
            "United States", "China", "Russia", "India", "Germany",
            "United Kingdom", "France", "Japan",
        ],
        "countries": [
            {"name": "United States", "code": "USA", "flag": "🇺🇸", "capital": "Washington D.C.", "gov": "republic", "pop": 340_000_000, "tier": "major", "leader": "Joe Biden", "status": "Preeminent global superpower"},
            {"name": "China", "code": "CHN", "flag": "🇨🇳", "capital": "Beijing", "gov": "communism", "pop": 1_410_000_000, "tier": "major", "leader": "Xi Jinping", "status": "Rising global superpower"},
            {"name": "Russia", "code": "RUS", "flag": "🇷🇺", "capital": "Moscow", "gov": "republic", "pop": 144_000_000, "tier": "major", "leader": "Vladimir Putin", "status": "Eurasian great power"},
            {"name": "India", "code": "IND", "flag": "🇮🇳", "capital": "New Delhi", "gov": "republic", "pop": 1_430_000_000, "tier": "major", "leader": "Narendra Modi", "status": "Fast-growing regional hegemon"},
            {"name": "Germany", "code": "DEU", "flag": "🇩🇪", "capital": "Berlin", "gov": "republic", "pop": 84_000_000, "tier": "major", "leader": "Olaf Scholz", "status": "Lead economy of Europe"},
            {"name": "United Kingdom", "code": "GBR", "flag": "🇬🇧", "capital": "London", "gov": "monarchy", "pop": 68_000_000, "tier": "major", "leader": "Rishi Sunak", "status": "Global financial power"},
            {"name": "France", "code": "FRA", "flag": "🇫🇷", "capital": "Paris", "gov": "republic", "pop": 68_000_000, "tier": "major", "leader": "Emmanuel Macron", "status": "Lead military power of Europe"},
            {"name": "Japan", "code": "JPN", "flag": "🇯🇵", "capital": "Tokyo", "gov": "monarchy", "pop": 124_000_000, "tier": "major", "leader": "Fumio Kishida", "status": "Advanced technological economy"},
            {"name": "Canada", "code": "CAN", "flag": "🇨🇦", "capital": "Ottawa", "gov": "monarchy", "pop": 40_000_000, "tier": "regional", "leader": "Justin Trudeau", "status": "G7 industrialized democracy"},
            {"name": "Brazil", "code": "BRA", "flag": "🇧🇷", "capital": "Brasília", "gov": "republic", "pop": 216_000_000, "tier": "regional", "leader": "Luiz Inácio Lula da Silva", "status": "Lead power of South America"},
            {"name": "Mexico", "code": "MEX", "flag": "🇲🇽", "capital": "Mexico City", "gov": "republic", "pop": 130_000_000, "tier": "regional", "leader": "Andrés Manuel López Obrador", "status": "Key North American economy"},
            {"name": "Argentina", "code": "ARG", "flag": "🇦🇷", "capital": "Buenos Aires", "gov": "republic", "pop": 46_000_000, "tier": "regional", "leader": "Javier Milei", "status": "Major South American economy"},
            {"name": "Australia", "code": "AUS", "flag": "🇦🇺", "capital": "Canberra", "gov": "monarchy", "pop": 27_000_000, "tier": "regional", "leader": "Anthony Albanese", "status": "Pacific developed democracy"},
            {"name": "South Korea", "code": "KOR", "flag": "🇰🇷", "capital": "Seoul", "gov": "republic", "pop": 52_000_000, "tier": "regional", "leader": "Yoon Suk-yeol", "status": "High-tech industrial power"},
            {"name": "Italy", "code": "ITA", "flag": "🇮🇹", "capital": "Rome", "gov": "republic", "pop": 59_000_000, "tier": "regional", "leader": "Giorgia Meloni", "status": "Major European economy"},
            {"name": "Spain", "code": "ESP", "flag": "🇪🇸", "capital": "Madrid", "gov": "monarchy", "pop": 48_000_000, "tier": "regional", "leader": "Pedro Sánchez", "status": "Major European economy"},
            {"name": "Turkey", "code": "TUR", "flag": "🇹🇷", "capital": "Ankara", "gov": "republic", "pop": 86_000_000, "tier": "regional", "leader": "Recep Tayyip Erdoğan", "status": "Pivotal Eurasian power"},
            {"name": "Iran", "code": "IRN", "flag": "🇮🇷", "capital": "Tehran", "gov": "theocracy", "pop": 89_000_000, "tier": "regional", "leader": "Ali Khamenei", "status": "Regional power of the Middle East"},
            {"name": "Saudi Arabia", "code": "SAU", "flag": "🇸🇦", "capital": "Riyadh", "gov": "monarchy", "pop": 37_000_000, "tier": "regional", "leader": "Mohammed bin Salman", "status": "Lead Gulf oil power"},
            {"name": "Israel", "code": "ISR", "flag": "🇮🇱", "capital": "Jerusalem", "gov": "republic", "pop": 10_000_000, "tier": "regional", "leader": "Benjamin Netanyahu", "status": "Advanced military regional power"},
            {"name": "Egypt", "code": "EGY", "flag": "🇪🇬", "capital": "Cairo", "gov": "republic", "pop": 114_000_000, "tier": "regional", "leader": "Abdel Fattah el-Sisi", "status": "Lead Arab state"},
            {"name": "South Africa", "code": "ZAF", "flag": "🇿🇦", "capital": "Pretoria", "gov": "republic", "pop": 60_000_000, "tier": "regional", "leader": "Cyril Ramaphosa", "status": "Lead power of Africa"},
            {"name": "Nigeria", "code": "NGA", "flag": "🇳🇬", "capital": "Abuja", "gov": "republic", "pop": 227_000_000, "tier": "regional", "leader": "Bola Tinubu", "status": "Most populous African state"},
            {"name": "Indonesia", "code": "IDN", "flag": "🇮🇩", "capital": "Jakarta", "gov": "republic", "pop": 280_000_000, "tier": "regional", "leader": "Joko Widodo", "status": "Lead Southeast Asian power"},
            {"name": "Pakistan", "code": "PAK", "flag": "🇵🇰", "capital": "Islamabad", "gov": "republic", "pop": 240_000_000, "tier": "regional", "leader": "Shehbaz Sharif", "status": "South Asian nuclear state"},
            {"name": "Vietnam", "code": "VNM", "flag": "🇻🇳", "capital": "Hanoi", "gov": "communism", "pop": 100_000_000, "tier": "regional", "leader": "Tô Lâm", "status": "Rising Southeast Asian economy"},
            {"name": "Poland", "code": "POL", "flag": "🇵🇱", "capital": "Warsaw", "gov": "republic", "pop": 38_000_000, "tier": "regional", "leader": "Donald Tusk", "status": "Lead Central European power"},
            {"name": "Ukraine", "code": "UKR", "flag": "🇺🇦", "capital": "Kyiv", "gov": "republic", "pop": 38_000_000, "tier": "regional", "leader": "Volodymyr Zelenskyy", "status": "Contested Eastern European state"},
            {"name": "Thailand", "code": "THA", "flag": "🇹🇭", "capital": "Bangkok", "gov": "monarchy", "pop": 72_000_000, "tier": "regional", "leader": "Maha Vajiralongkorn", "status": "Southeast Asian regional player"},
            {"name": "Philippines", "code": "PHL", "flag": "🇵🇭", "capital": "Manila", "gov": "republic", "pop": 117_000_000, "tier": "regional", "leader": "Bongbong Marcos", "status": "Archipelagic Pacific state"},
        ],
    },
]


# ---------------------------------------------------------------------------
# Ensure the live DB has every column the models declare (the running DB may
# predate the newer columns). Only ADDS missing columns; never drops/alters
# existing ones. This does not touch models, schemas or API code.
# ---------------------------------------------------------------------------
async def ensure_schema():
    from sqlalchemy import inspect as sa_inspect
    async with engine.begin() as conn:
        for table in (World.__table__, Country.__table__):
            res = await conn.execute(text(f"PRAGMA table_info('{table.name}')"))
            existing = {row[1] for row in res}
            for col in table.columns:
                if col.name in existing:
                    continue
                ddl = col.type.compile(engine.dialect)
                stmt = text(
                    f'ALTER TABLE "{table.name}" ADD COLUMN "{col.name}" {ddl}'
                )
                await conn.execute(stmt)
                print(f"[schema] added column {table.name}.{col.name} ({ddl})")


# ---------------------------------------------------------------------------
# Seeding logic
# ---------------------------------------------------------------------------
async def seed():
    await ensure_schema()
    async with async_session() as db:
        total_inserted = 0
        summary = []

        for spec in WORLD_SPECS:
            # --- Idempotent world lookup / creation ---
            result = await db.execute(
                select(World).where(World.name == spec["name"])
            )
            world = result.scalar_one_or_none()

            if world is None:
                world = World(
                    name=spec["name"],
                    era=spec["era"],
                    turn=0,
                    speed=1,
                    is_private=False,
                    description=spec.get("description", ""),
                    start_year=spec.get("start_year"),
                    end_year=spec.get("end_year"),
                    major_powers=spec.get("major_powers"),
                    theme=spec.get("theme"),
                )
                db.add(world)
                await db.commit()
                await db.refresh(world)
                print(f"[world] created '{spec['name']}' (id={world.id})")
            else:
                print(f"[world] exists  '{spec['name']}' (id={world.id})")

            majors = spec.get("major_powers", [])

            # existing country names in this world
            existing = await db.execute(
                select(Country.name).where(Country.world_id == world.id)
            )
            existing_names = set(existing.scalars().all())

            inserted_here = 0
            for c in spec["countries"]:
                if c["name"] in existing_names:
                    continue
                country = _build_country(c, spec["era"], majors)
                country.world_id = world.id
                country.owner_id = None
                db.add(country)
                inserted_here += 1

            if inserted_here:
                await db.commit()

            total_inserted += inserted_here

            # recount for accurate summary
            count_res = await db.execute(
                select(Country).where(Country.world_id == world.id)
            )
            countries = count_res.scalars().all()
            summary.append((world.name, len(countries), majors))

        # ---- Print summary ----
        print("\n" + "=" * 60)
        print("SEED SUMMARY")
        print("=" * 60)
        print(f"Total worlds: {len(summary)}")
        print(f"Countries inserted this run: {total_inserted}")
        for name, count, majors in summary:
            print("\n" + "-" * 60)
            print(f"WORLD: {name}")
            print(f"  country count : {count}")
            print(f"  major powers  : {', '.join(majors) if majors else '(none)'}")
        print("=" * 60)


if __name__ == "__main__":
    asyncio.run(seed())
