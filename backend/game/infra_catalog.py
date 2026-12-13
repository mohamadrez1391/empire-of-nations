"""Infrastructure catalog - economic & welfare buildings for countries."""

INFRASTRUCTURE_CATALOG = {
    # ═══════════════════════════════════════════════════════════════
    # 💰 ECONOMIC INFRASTRUCTURE
    # ═══════════════════════════════════════════════════════════════
    # Energy
    "solar_farm": {"name_en": "Solar Farm", "name_fa": "????? ???????", "icon": "??", "category": "economic", "subcategory": "energy", "cost": 15000, "daily_income": 7000, "approval_bonus": 4, "description_en": "Renewable solar energy", "description_fa": "انرژی خورشیدی تجدیدپذیر"},
    "hydro_dam": {"name_en": "Hydroelectric Dam", "name_fa": "?? ? ??????? ???", "icon": "??", "category": "economic", "subcategory": "energy", "cost": 10000, "daily_income": 5000, "approval_bonus": 3, "description_en": "Water dam for electricity", "description_fa": "سد آبی برای تولید برق"},
    "nuclear_plant": {"name_en": "Nuclear Power Plant", "name_fa": "??????? ???????", "icon": "??", "category": "economic", "subcategory": "energy", "cost": 70000, "daily_income": 10000, "approval_bonus": -2, "description_en": "Nuclear reactor", "description_fa": "راکتور هسته‌ای"},
    "uranium_mine": {"name_en": "Uranium Mine", "name_fa": "???? ????????", "icon": "??", "category": "economic", "subcategory": "energy", "cost": 40000, "daily_income": 20000, "approval_bonus": -5, "description_en": "Uranium extraction", "description_fa": "استخراج اورانیوم"},
    # Mining
    "gold_mine": {"name_en": "Gold Mine", "name_fa": "???? ???", "icon": "???", "category": "economic", "subcategory": "mining", "cost": 10000, "daily_income": 5000, "approval_bonus": 1, "description_en": "Gold extraction", "description_fa": "استخراج طلا"},
    "diamond_mine": {"name_en": "Diamond Mine", "name_fa": "???? ?????", "icon": "??", "category": "economic", "subcategory": "mining", "cost": 5000, "daily_income": 2500, "approval_bonus": 1, "description_en": "Gemstone mining", "description_fa": "استخراج الماس"},
    # Industry
    "agriculture": {"name_en": "Agriculture Industry", "name_fa": "???? ???????", "icon": "??", "category": "economic", "subcategory": "industry", "cost": 30000, "daily_income": 20000, "approval_bonus": 3, "description_en": "Farming operations", "description_fa": "عملیات کشاورزی"},
    "road_transit": {"name_en": "Road Transit", "name_fa": "??????? ???????", "icon": "??", "category": "economic", "subcategory": "industry", "cost": 20000, "daily_income": 10000, "approval_bonus": 2, "description_en": "Highway logistics", "description_fa": "لجستیک جاده‌ای"},
    "ammo_factory": {"name_en": "Ammunition Factory", "name_fa": "??????? ??????????", "icon": "??", "category": "economic", "subcategory": "industry", "cost": 10000, "daily_income": 3000, "approval_bonus": -1, "description_en": "Ammo production", "description_fa": "تولید مهمات"},
    "military_equipment_factory": {"name_en": "Military Equipment Factory", "name_fa": "??????? ??????? ?????", "icon": "??", "category": "economic", "subcategory": "industry", "cost": 25000, "daily_income": 8000, "approval_bonus": -2, "description_en": "Military hardware", "description_fa": "تجهیزات نظامی"},
    "electronics_factory": {"name_en": "Electronics Factory", "name_fa": "??????? ?????????", "icon": "??", "category": "economic", "subcategory": "industry", "cost": 18000, "daily_income": 6000, "approval_bonus": 2, "description_en": "Electronics production", "description_fa": "تولید الکترونیک"},
    # Tech
    "gaming_company": {"name_en": "Gaming Company", "name_fa": "???? ?????????", "icon": "??", "category": "economic", "subcategory": "tech", "cost": 12000, "daily_income": 4000, "approval_bonus": 4, "description_en": "Game development", "description_fa": "توسعه بازی"},
    "ai_company": {"name_en": "AI Company", "name_fa": "???? ??? ??????", "icon": "??", "category": "economic", "subcategory": "tech", "cost": 50000, "daily_income": 15000, "approval_bonus": 6, "description_en": "AI solutions", "description_fa": "راهکارهای هوش مصنوعی"},
    "ai_research_center": {"name_en": "AI Research Center", "name_fa": "???? ??????? ??? ??????", "icon": "??", "category": "economic", "subcategory": "tech", "cost": 100000, "daily_income": 30000, "approval_bonus": 8, "description_en": "AI R&D facility", "description_fa": "تحقیق و توسعه AI"},
    "data_center": {"name_en": "Data Center", "name_fa": "???? ????", "icon": "??", "category": "economic", "subcategory": "tech", "cost": 75000, "daily_income": 20000, "approval_bonus": 2, "description_en": "Cloud servers", "description_fa": "سرور ابری"},

    # ═══════════════════════════════════════════════════════════════
    # 🏘️ WELFARE INFRASTRUCTURE
    # ═══════════════════════════════════════════════════════════════
    # Education
    "school": {"name_en": "School", "name_fa": "?????", "icon": "??", "category": "welfare", "subcategory": "education", "cost": 8000, "daily_income": 0, "approval_bonus": 5, "description_en": "Primary education", "description_fa": "آموزش ابتدایی"},
    "university": {"name_en": "University", "name_fa": "???????", "icon": "??", "category": "welfare", "subcategory": "education", "cost": 25000, "daily_income": 0, "approval_bonus": 8, "description_en": "Higher education", "description_fa": "آموزش عالی"},
    # Health
    "hospital": {"name_en": "Hospital", "name_fa": "?????????", "icon": "??", "category": "welfare", "subcategory": "health", "cost": 15000, "daily_income": 0, "approval_bonus": 8, "description_en": "Medical care", "description_fa": "مراقبت پزشکی"},
    # Transport
    "highway": {"name_en": "Highway", "name_fa": "???????", "icon": "???", "category": "welfare", "subcategory": "transport", "cost": 20000, "daily_income": 0, "approval_bonus": 4, "description_en": "Road infrastructure", "description_fa": "زیرساخت جاده‌ای"},
    "railway": {"name_en": "Railway", "name_fa": "???????", "icon": "??", "category": "welfare", "subcategory": "transport", "cost": 50000, "daily_income": 0, "approval_bonus": 6, "description_en": "Rail network", "description_fa": "شبکه ریلی"},
    "metro": {"name_en": "Metro System", "name_fa": "????", "icon": "??", "category": "welfare", "subcategory": "transport", "cost": 100000, "daily_income": 0, "approval_bonus": 10, "description_en": "Urban transit", "description_fa": "حمل و نقل شهری"},
    # Living
    "housing": {"name_en": "Residential Complex", "name_fa": "????? ??????", "icon": "??", "category": "welfare", "subcategory": "living", "cost": 10000, "daily_income": 0, "approval_bonus": 4, "description_en": "Affordable housing", "description_fa": "مسکن ارزان"},
    "city_park": {"name_en": "City Park", "name_fa": "???? ????", "icon": "??", "category": "welfare", "subcategory": "living", "cost": 4000, "daily_income": 0, "approval_bonus": 3, "description_en": "Green spaces", "description_fa": "فضای سبز"},
    "power_plant": {"name_en": "Power Plant", "name_fa": "??????? ???", "icon": "?", "category": "welfare", "subcategory": "living", "cost": 30000, "daily_income": 0, "approval_bonus": 5, "description_en": "Electricity", "description_fa": "برق"},
    "water_network": {"name_en": "Water Supply", "name_fa": "???? ????????", "icon": "??", "category": "welfare", "subcategory": "living", "cost": 10000, "daily_income": 0, "approval_bonus": 6, "description_en": "Clean water", "description_fa": "آب تمیز"},
    "high_speed_internet": {"name_en": "High-Speed Internet", "name_fa": "??????? ??????", "icon": "??", "category": "welfare", "subcategory": "living", "cost": 20000, "daily_income": 0, "approval_bonus": 7, "description_en": "Fiber broadband", "description_fa": "فیبر نوری"},
    # Entertainment
    "stadium": {"name_en": "Stadium", "name_fa": "???????", "icon": "???", "category": "welfare", "subcategory": "entertainment", "cost": 40000, "daily_income": 0, "approval_bonus": 5, "description_en": "Sports venue", "description_fa": "محل ورزش"},
    "amusement_park": {"name_en": "Amusement Park", "name_fa": "???????", "icon": "??", "category": "welfare", "subcategory": "entertainment", "cost": 15000, "daily_income": 0, "approval_bonus": 5, "description_en": "Theme park", "description_fa": "پارک موضوعی"},
    "cinema": {"name_en": "Cinema", "name_fa": "?????", "icon": "??", "category": "welfare", "subcategory": "entertainment", "cost": 5000, "daily_income": 0, "approval_bonus": 2, "description_en": "Movie theater", "description_fa": "سالن سینما"},
    "luxury_hotel": {"name_en": "Luxury Hotel", "name_fa": "??? ????", "icon": "??", "category": "welfare", "subcategory": "entertainment", "cost": 25000, "daily_income": 0, "approval_bonus": 4, "description_en": "Premium hotel", "description_fa": "هتل مجلل"},
}


def get_infra_catalog(category=None):
    if category:
        return {k: v for k, v in INFRASTRUCTURE_CATALOG.items() if v['category'] == category}
    return INFRASTRUCTURE_CATALOG


def get_infra_item(infra_type):
    return INFRASTRUCTURE_CATALOG.get(infra_type)


def get_infra_cost(infra_type, level=1):
    item = get_infra_item(infra_type)
    if not item:
        return 0
    return int(item['cost'] * (1.5 ** (level - 1)))


def get_infra_income(infra_type, level=1):
    item = get_infra_item(infra_type)
    if not item:
        return 0
    return int(item['daily_income'] * (1.2 ** (level - 1)))


def get_infra_approval(infra_type, level=1):
    item = get_infra_item(infra_type)
    if not item:
        return 0
    return round(item['approval_bonus'] * (1.1 ** (level - 1)), 2)
