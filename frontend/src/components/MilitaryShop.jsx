import { useState, useEffect } from 'react'
import { api } from '../api/client'

const MILITARY_CATALOG = [
    // ═══ 👥 نیروی انسانی ═══
    { id: 'infantry_100', cat: 'human', icon: '🪖', name: { en: '100 Infantry Soldiers', fa: '۱۰۰ سرباز پیاده‌نظام' }, cost: 200, power: 15, qty: 100 },
    { id: 'commander_2', cat: 'human', icon: '🎖️', name: { en: '2 Field Commanders', fa: '۲ فرمانده میدانی' }, cost: 300, power: 25, qty: 2 },
    { id: 'rpg_10', cat: 'human', icon: '🎯', name: { en: '10 RPG Gunners', fa: '۱۰ آرپیجی‌زن' }, cost: 500, power: 35, qty: 10 },
    { id: 'patrol_100', cat: 'human', icon: '🚓', name: { en: '100 Urban Patrol', fa: '۱۰۰ نیروی گشت شهری' }, cost: 400, power: 10, qty: 100 },
    { id: 'border_100', cat: 'human', icon: '🚧', name: { en: '100 Border Guards', fa: '۱۰۰ مرزبان' }, cost: 300, power: 12, qty: 100 },
    { id: 'intel_50', cat: 'human', icon: '🕵️', name: { en: '50 Field Intelligence', fa: '۵۰ نیروی اطلاعات میدانی' }, cost: 1500, power: 40, qty: 50 },
    { id: 'commando_50', cat: 'human', icon: '🐾', name: { en: '50 Airborne Commandos', fa: '۵۰ کماندو هوابرد' }, cost: 3000, power: 80, qty: 50 },
    { id: 'mountain_30', cat: 'human', icon: '🏔️', name: { en: '30 Mountain Warfare', fa: '۳۰ کوهنورد رزمی' }, cost: 2000, power: 55, qty: 30 },
    { id: 'diver_30', cat: 'human', icon: '🌊', name: { en: '30 Combat Divers', fa: '۳۰ غواص رزمی' }, cost: 4000, power: 70, qty: 30 },
    { id: 'robot_op_20', cat: 'human', icon: '🤖', name: { en: '20 Robotic Operators', fa: '۲۰ اپراتور رباتیک جنگی' }, cost: 5000, power: 90, qty: 20 },
    { id: 'scientist_10', cat: 'human', icon: '🔬', name: { en: '10 Military Scientists', fa: '۱۰ دانشمند نظامی' }, cost: 8000, power: 50, qty: 10 },
    { id: 'medic_20', cat: 'human', icon: '👨‍⚕️', name: { en: '20 Combat Medics', fa: '۲۰ پزشک جنگی' }, cost: 1000, power: 20, qty: 20 },

    // ═══ 🚜 نیروی زمینی (زرهی و توپخانه) ═══
    { id: 'tank_light', cat: 'armor', icon: '🚜', name: { en: '10 Light Tanks (T-72/M60)', fa: '۱۰ تانک سبک' }, cost: 6000, power: 120, qty: 10 },
    { id: 'tank_medium', cat: 'armor', icon: '🚜', name: { en: '10 Medium Tanks (Leopard 2/Abrams)', fa: '۱۰ تانک متوسط' }, cost: 15000, power: 200, qty: 10 },
    { id: 'tank_heavy', cat: 'armor', icon: '🚜', name: { en: '10 Heavy Tanks (T-14/Challenger 2)', fa: '۱۰ تانک سنگین' }, cost: 40000, power: 350, qty: 10 },
    { id: 'apc_light', cat: 'armor', icon: '🚌', name: { en: '10 Light APCs (M113/BMP)', fa: '۱۰ نفربر سبک' }, cost: 10000, power: 60, qty: 10 },
    { id: 'apc_heavy', cat: 'armor', icon: '🚌', name: { en: '10 Heavy APCs (BMP-3)', fa: '۱۰ نفربر سنگین' }, cost: 30000, power: 100, qty: 10 },
    { id: 'ifv', cat: 'armor', icon: '🏎️', name: { en: '10 Light Armored Vehicles', fa: '۱۰ خودروی زرهی سبک' }, cost: 60000, power: 45, qty: 10 },
    { id: 'mortar_120', cat: 'armor', icon: '💥', name: { en: '10 Mortars (120mm)', fa: '۱۰ خمپاره‌انداز ۱۲۰mm' }, cost: 1000, power: 80, qty: 10 },
    { id: 'howitzer_155', cat: 'armor', icon: '💥', name: { en: '10 Howitzers (155mm)', fa: '۱۰ هویتزر ۱۵۵mm' }, cost: 3000, power: 150, qty: 10 },
    { id: 'rocket_launcher', cat: 'armor', icon: '🚀', name: { en: '10 MLRS (Grad/Katyusha)', fa: '۱۰ راکت‌انداز' }, cost: 2000, power: 200, qty: 10 },

    // ═══ 🛡️ پدافند زمینی ═══
    { id: 'bunker', cat: 'defense', icon: '🧱', name: { en: '10 Mobile Bunkers', fa: '۱۰ پناهگاه بتنی متحرک' }, cost: 15000, power: 100, qty: 10 },
    { id: 'radar', cat: 'defense', icon: '📡', name: { en: '5 Long-Range Radars', fa: '۵ رادار برد بلند' }, cost: 50000, power: 60, qty: 5 },
    { id: 'mine_antipersonnel', cat: 'defense', icon: '💣', name: { en: '10 Anti-Personnel Mines', fa: '۱۰ مین ضد نفر' }, cost: 20000, power: 40, qty: 10 },
    { id: 'mine_antitank', cat: 'defense', icon: '💣', name: { en: '10 Anti-Tank Mines', fa: '۱۰ مین ضد تانک' }, cost: 50000, power: 80, qty: 10 },
    { id: 'flamethrower', cat: 'defense', icon: '🔥', name: { en: '10 Anti-Armor Flamethrowers', fa: '۱۰ شعله‌افکن ضد زره' }, cost: 30000, power: 70, qty: 10 },
    { id: 'jammer', cat: 'defense', icon: '⚡', name: { en: '5 Signal Jammers', fa: '۵ سامانه پارازیت‌انداز' }, cost: 40000, power: 50, qty: 5 },

    // ═══ ✈️ نیروی هوایی ═══
    { id: 'f4_phantom', cat: 'air', icon: '🛩️', name: { en: '10 F-4 Phantom', fa: '۱۰ جنگنده اف۴ فانتوم' }, cost: 2000, power: 100, qty: 10 },
    { id: 'mig29', cat: 'air', icon: '🛩️', name: { en: '10 MiG-29', fa: '۱۰ جنگنده میگ ۲۹' }, cost: 4000, power: 150, qty: 10 },
    { id: 'f14', cat: 'air', icon: '🛩️', name: { en: '10 F-14 Tomcat', fa: '۱۰ جنگنده اف۱۴ تامکت' }, cost: 6000, power: 180, qty: 10 },
    { id: 'f16', cat: 'air', icon: '🛩️', name: { en: '10 F-16 Falcon', fa: '۱۰ جنگنده اف۱۶ فالکن' }, cost: 10000, power: 220, qty: 10 },
    { id: 'f15', cat: 'air', icon: '🛩️', name: { en: '10 F-15 Eagle', fa: '۱۰ جنگنده اف۱۵ ایگل' }, cost: 15000, power: 280, qty: 10 },
    { id: 'rafale', cat: 'air', icon: '🛩️', name: { en: '10 Rafale', fa: '۱۰ جنگنده رافائل' }, cost: 20000, power: 300, qty: 10 },
    { id: 'typhoon', cat: 'air', icon: '🛩️', name: { en: '10 Eurofighter Typhoon', fa: '۱۰ تایفون' }, cost: 25000, power: 320, qty: 10 },
    { id: 'f35', cat: 'air', icon: '🛩️', name: { en: '10 F-35 Lightning II', fa: '۱۰ جنگنده اف-۳۵' }, cost: 40000, power: 400, qty: 10 },
    { id: 'su57', cat: 'air', icon: '🛩️', name: { en: '10 Su-57 Felon', fa: '۱۰ جنگنده سوخو-۵۷' }, cost: 60000, power: 450, qty: 10 },
    { id: 'j20', cat: 'air', icon: '🛩️', name: { en: '10 J-20 Mighty Dragon', fa: '۱۰ جنگنده جی-۲۰' }, cost: 50000, power: 420, qty: 10 },
    { id: 'b1', cat: 'air', icon: '🛩️', name: { en: '10 B-1 Lancer Bombers', fa: '۱۰ بمب‌افکن B-1' }, cost: 10000, power: 350, qty: 10 },
    { id: 'b2', cat: 'air', icon: '🛩️', name: { en: '10 B-2 Spirit Stealth', fa: '۱۰ بمب‌افکن B-2' }, cost: 20000, power: 500, qty: 10 },
    { id: 'b21', cat: 'air', icon: '🛩️', name: { en: '10 B-21 Raider', fa: '۱۰ بمب‌افکن B-21' }, cost: 40000, power: 600, qty: 10 },
    { id: 'heli_light', cat: 'air', icon: '🚁', name: { en: '20 AH-1 Cobra', fa: '۲۰ بالگرد کبرا' }, cost: 8000, power: 100, qty: 20 },
    { id: 'heli_medium', cat: 'air', icon: '🚁', name: { en: '20 Apache/Blackhawk', fa: '۲۰ آپاچی/بلک‌هاوک' }, cost: 20000, power: 200, qty: 20 },
    { id: 'heli_heavy', cat: 'air', icon: '🚁', name: { en: '20 CH-47 Chinook', fa: '۲۰ چینوک' }, cost: 35000, power: 150, qty: 20 },

    // ═══ 🛸 پهپادها ═══
    { id: 'drone_recon', cat: 'drone', icon: '🛸', name: { en: '50 Recon Drones (Hermes 90)', fa: '۵۰ پهپاد شناسایی' }, cost: 10000, power: 50, qty: 50 },
    { id: 'drone_kamikaze', cat: 'drone', icon: '🛸', name: { en: '30 Shahed-136', fa: '۳۰ پهپاد انتحاری شاهد' }, cost: 20000, power: 120, qty: 30 },
    { id: 'drone_predator', cat: 'drone', icon: '🛸', name: { en: '20 MQ-1 Predator', fa: '۲۰ پهپاد پرداتور' }, cost: 30000, power: 180, qty: 20 },
    { id: 'drone_reaper', cat: 'drone', icon: '🛸', name: { en: '10 MQ-9 Reaper', fa: '۱۰ پهپاد ریپر' }, cost: 60000, power: 300, qty: 10 },
    { id: 'drone_heavy', cat: 'drone', icon: '🛸', name: { en: '10 Wing Loong / S-70', fa: '۱۰ پهپاد رزمی سنگین' }, cost: 100000, power: 400, qty: 10 },
    { id: 'drone_stealth', cat: 'drone', icon: '🛸', name: { en: '5 Stealth Recon Drones', fa: '۵ پهپاد رادارگریز' }, cost: 150000, power: 500, qty: 5 },

    // ═══ 🛡️ پدافند هوایی ═══
    { id: 'iron_dome', cat: 'airdefense', icon: '🛡️', name: { en: '2 Iron Dome', fa: '۲ گنبد آهنین' }, cost: 2000, power: 150, qty: 2 },
    { id: 'pantsir', cat: 'airdefense', icon: '🛡️', name: { en: '2 Pantsir-S1', fa: '۲ پانتسیر' }, cost: 3000, power: 180, qty: 2 },
    { id: 'bavar373', cat: 'airdefense', icon: '🛡️', name: { en: '2 Bavar-373', fa: '۲ باور ۳۷۳' }, cost: 60000, power: 350, qty: 2 },
    { id: 'thaad', cat: 'airdefense', icon: '🛡️', name: { en: '2 THAAD', fa: '۲ تاد' }, cost: 40000, power: 400, qty: 2 },
    { id: 's400', cat: 'airdefense', icon: '🛡️', name: { en: '2 S-400 Triumf', fa: '۲ اس-۴۰۰' }, cost: 80000, power: 600, qty: 2 },
    { id: 's500', cat: 'airdefense', icon: '🛡️', name: { en: '1 S-500 Prometheus', fa: '۱ اس-۵۰۰' }, cost: 150000, power: 800, qty: 1 },
    { id: 'laser_ad', cat: 'airdefense', icon: '🛡️', name: { en: '1 Laser Air Defense', fa: '۱ پدافند لیزری' }, cost: 120000, power: 700, qty: 1 },
    { id: 'hypersonic_ad', cat: 'airdefense', icon: '🛡️', name: { en: '1 Hypersonic Defense', fa: '۱ سامانه ضد هایپرسونیک' }, cost: 200000, power: 900, qty: 1 },

    // ═══ 🌊 نیروی دریایی ═══
    { id: 'boat_fast', cat: 'navy', icon: '🚤', name: { en: '10 Fast Attack Boats', fa: '۱۰ قایق تندرو' }, cost: 30000, power: 80, qty: 10 },
    { id: 'corvette', cat: 'navy', icon: '⛴️', name: { en: '1 Corvette', fa: '۱ ناوچه' }, cost: 50000, power: 200, qty: 1 },
    { id: 'destroyer', cat: 'navy', icon: '🚢', name: { en: '1 Aegis Destroyer', fa: '۱ ناوشکن' }, cost: 100000, power: 500, qty: 1 },
    { id: 'carrier', cat: 'navy', icon: '🛳️', name: { en: '1 Aircraft Carrier', fa: '۱ ناو هواپیمابر' }, cost: 200000, power: 800, qty: 1 },
    { id: 'tanker', cat: 'navy', icon: '🛢️', name: { en: '1 Oil Tanker', fa: '۱ نفت‌کش' }, cost: 300000, power: 50, qty: 1 },
    { id: 'sub_diesel', cat: 'navy', icon: '🌊', name: { en: '1 Diesel Submarine', fa: '۱ زیردریایی دیزلی' }, cost: 7000, power: 300, qty: 1 },
    { id: 'sub_nuclear', cat: 'navy', icon: '🌊', name: { en: '1 Nuclear Submarine', fa: '۱ زیردریایی اتمی' }, cost: 20000, power: 600, qty: 1 },
    { id: 'navy_seals', cat: 'navy', icon: '⚓', name: { en: '20 Naval Commandos', fa: '۲۰ کماندو دریایی' }, cost: 5000, power: 150, qty: 20 },
    { id: 'auv', cat: 'navy', icon: '🦈', name: { en: '5 Underwater Drones', fa: '۵ پهپاد زیرآبی' }, cost: 10000, power: 100, qty: 5 },

    // ═══ 🚀 موشک‌ها ═══
    { id: 'cruise_missile', cat: 'missile', icon: '🚀', name: { en: '1000 Cruise Missiles', fa: '۱۰۰۰ موشک کروز' }, cost: 2000, power: 500, qty: 1000 },
    { id: 'ballistic_short', cat: 'missile', icon: '🚀', name: { en: '1000 Short-Range Ballistic', fa: '۱۰۰۰ موشک بالستیک کوتاه‌برد' }, cost: 4000, power: 600, qty: 1000 },
    { id: 'sam_medium', cat: 'missile', icon: '🚀', name: { en: '1000 SAM Missiles', fa: '۱۰۰۰ موشک زمین به هوا' }, cost: 3000, power: 400, qty: 1000 },
    { id: 'ballistic_medium', cat: 'missile', icon: '🚀', name: { en: '1000 Medium-Range Ballistic', fa: '۱۰۰۰ موشک میان‌برد' }, cost: 8000, power: 800, qty: 1000 },
    { id: 'hypersonic', cat: 'missile', icon: '🚀', name: { en: '1000 Hypersonic Missiles', fa: '۱۰۰۰ موشک هایپرسونیک' }, cost: 15000, power: 1000, qty: 1000 },
    { id: 'icbm', cat: 'missile', icon: '🚀', name: { en: '1000 ICBMs', fa: '۱۰۰۰ موشک قاره‌پیما' }, cost: 25000, power: 1500, qty: 1000 },
    { id: 'nuke_tactical', cat: 'missile', icon: '☢️', name: { en: '1 Tactical Nuclear Warhead', fa: '۱ کلاهک هسته‌ای تاکتیکی' }, cost: 20000, power: 3000, qty: 1 },
    { id: 'nuke_strategic', cat: 'missile', icon: '💥', name: { en: '1 Strategic Nuke (1MT)', fa: '۱ بمب اتمی استراتژیک' }, cost: 30000, power: 5000, qty: 1 },
    { id: 'chem_weapon', cat: 'missile', icon: '☠️', name: { en: '1 Chemical/Bio Weapon', fa: '۱ بمب شیمیایی' }, cost: 20000, power: 2500, qty: 1 },

    // ═══ 🌌 فضایی ═══
    { id: 'sat_spy', cat: 'space', icon: '🛰️', name: { en: '1 Spy Satellite', fa: '۱ ماهواره جاسوسی' }, cost: 15000, power: 200, qty: 1 },
    { id: 'sat_com', cat: 'space', icon: '🛰️', name: { en: '1 Comms Satellite', fa: '۱ ماهواره ارتباطی' }, cost: 10000, power: 150, qty: 1 },
    { id: 'asat', cat: 'space', icon: '☄️', name: { en: '5 Anti-Satellite Missiles', fa: '۵ موشک ضد ماهواره' }, cost: 20000, power: 300, qty: 5 },

    // ═══ 💻 سایبری ═══
    { id: 'hacker_off', cat: 'cyber', icon: '👨‍💻', name: { en: '10 Offensive Hackers', fa: '۱۰ هکر تهاجمی' }, cost: 8000, power: 200, qty: 10 },
    { id: 'hacker_def', cat: 'cyber', icon: '🧑‍💻', name: { en: '10 Defensive Hackers', fa: '۱۰ هکر دفاعی' }, cost: 5000, power: 150, qty: 10 },
    { id: 'botnet', cat: 'cyber', icon: '🤖', name: { en: '1 Botnet', fa: '۱ باتنت بزرگ' }, cost: 15000, power: 400, qty: 1 },
    { id: 'malware', cat: 'cyber', icon: '🕸️', name: { en: '1 Advanced Malware', fa: '۱ بدافزار پیشرفته' }, cost: 25000, power: 500, qty: 1 },
    { id: 'cryptanalyst', cat: 'cyber', icon: '🔓', name: { en: '10 Cryptanalysts', fa: '۱۰ رمزگشای حرفه‌ای' }, cost: 10000, power: 250, qty: 10 },

    // ═══ 🔥 عملیات ویژه ═══
    { id: 'assassin_pill', cat: 'special', icon: '💊', name: { en: '1 Assassination Pill', fa: '۱ قرص ترور' }, cost: 500000, power: 500, qty: 1 },
    { id: 'assassin_team', cat: 'special', icon: '🎯', name: { en: '1 Elite Assassination Team', fa: '۱ گروه ترور نخبه' }, cost: 800000, power: 800, qty: 1 },
    { id: 'bribe', cat: 'special', icon: '🤝', name: { en: '1 Cabinet Bribe', fa: '۱ رشوه کابینه دشمن' }, cost: 1200000, power: 1000, qty: 1 },
    { id: 'president_decoy', cat: 'special', icon: '👤', name: { en: '1 Presidential Decoy', fa: '۱ بدل رئیس‌جمهور' }, cost: 1000000, power: 300, qty: 1 },
    { id: 'commander_decoy', cat: 'special', icon: '👤', name: { en: '1 Commander Decoy', fa: '۱ بدل فرمانده ارشد' }, cost: 800000, power: 250, qty: 1 },
    { id: 'bodyguard', cat: 'special', icon: '🛡️', name: { en: '1 Presidential Bodyguard', fa: '۱ بادیگارد رئیس‌جمهور' }, cost: 1200000, power: 400, qty: 1 },
    { id: 'double_agent', cat: 'special', icon: '🕵️', name: { en: '1 Double Agent', fa: '۱ جاسوس دوگانه' }, cost: 600000, power: 600, qty: 1 },
]

const CAT_META = {
    human: { icon: '👥', en: 'Infantry', fa: 'نیروی انسانی', color: '#42c9b0' },
    armor: { icon: '🚜', en: 'Armored & Artillery', fa: 'زرهی و توپخانه', color: '#e85c5c' },
    defense: { icon: '🛡️', en: 'Ground Defense', fa: 'پدافند زمینی', color: '#f59e0b' },
    air: { icon: '✈️', en: 'Air Force', fa: 'نیروی هوایی', color: '#5bb8d4' },
    drone: { icon: '🛸', en: 'Drones', fa: 'پهپادها', color: '#a06cd5' },
    airdefense: { icon: '🛡️', en: 'Air Defense', fa: 'پدافند هوایی', color: '#34d399' },
    navy: { icon: '🌊', en: 'Naval Forces', fa: 'نیروی دریایی', color: '#38bdf8' },
    missile: { icon: '🚀', en: 'Missiles & WMD', fa: 'موشک‌ها', color: '#e84057' },
    space: { icon: '🛰️', en: 'Space', fa: 'فضایی', color: '#c9a84c' },
    cyber: { icon: '💻', en: 'Cyber Warfare', fa: 'سایبری', color: '#4a6cf7' },
    special: { icon: '🔥', en: 'Special Ops', fa: 'عملیات ویژه', color: '#ff6b6b' },
}

// ─── Filter groups (requirement: All / Infantry / Artillery / Armor / Aircraft / Naval / Other) ───
const ARTILLERY_IDS = new Set(['mortar_120', 'howitzer_155', 'rocket_launcher'])
const GROUP_META = {
    all: { icon: '🌐', en: 'All', fa: 'همه', color: '#c9a84c' },
    infantry: { icon: '👥', en: 'Infantry', fa: 'پیاده‌نظام', color: '#42c9b0' },
    artillery: { icon: '💥', en: 'Artillery', fa: 'توپخانه', color: '#e8a23c' },
    armor: { icon: '🚜', en: 'Armor', fa: 'زرهی', color: '#e85c5c' },
    aircraft: { icon: '✈️', en: 'Aircraft', fa: 'هوایی', color: '#5bb8d4' },
    naval: { icon: '🌊', en: 'Naval', fa: 'دریایی', color: '#38bdf8' },
    other: { icon: '🔻', en: 'Other', fa: 'سایر', color: '#a06cd5' },
}
function groupOf(cat, id) {
    if (cat === 'human') return 'infantry'
    if (cat === 'armor') return ARTILLERY_IDS.has(id) ? 'artillery' : 'armor'
    if (cat === 'air' || cat === 'drone') return 'aircraft'
    if (cat === 'navy') return 'naval'
    return 'other'
}

export default function MilitaryShop({ country, inventory, isOwner, onBuy, i18n }) {
    const isFa = i18n.language === 'fa'
    const [selectedCat, setSelectedCat] = useState('all')
    const [search, setSearch] = useState('')
    const [catalog, setCatalog] = useState(null)
    const [catalogError, setCatalogError] = useState(false)

    useEffect(() => {
        let active = true
        api.getEquipmentCatalog()
            .then(data => { if (active) setCatalog(Array.isArray(data) ? data : []) })
            .catch(() => { if (active) setCatalogError(true) })
        return () => { active = false }
    }, [])

    // Build the full item list: backend is the source of truth for which items
    // exist + their cost/power; MILITARY_CATALOG enriches with icons/fa names/qty.
    const PRESENT = Object.fromEntries(MILITARY_CATALOG.map(i => [i.id, i]))
    const baseList = catalog
        ? catalog
        : MILITARY_CATALOG.map(i => ({
              id: i.id, category: i.cat, name_en: i.name.en, name_fa: i.name.fa, cost: i.cost, power: i.power,
          }))

    const itemsAll = baseList.map(b => {
        const p = PRESENT[b.id]
        const cat = p ? p.cat : (b.category || 'special')
        return {
            id: b.id,
            cat,
            group: groupOf(cat, b.id),
            icon: p ? p.icon : (CAT_META[b.category] ? CAT_META[b.category].icon : '⚔️'),
            name: p ? p.name : { en: b.name_en || b.id, fa: b.name_fa || b.name_en || b.id },
            cost: b.cost,
            power: b.power,
            qty: p ? p.qty : 1,
        }
    })

    const items = itemsAll.filter(item => {
        if (selectedCat !== 'all' && item.group !== selectedCat) return false
        if (search) {
            const name = isFa ? item.name.fa : item.name.en
            return name.toLowerCase().includes(search.toLowerCase())
        }
        return true
    })

    const owned = (itemId) => {
        const inv = inventory.find(i => i.equipment_id === itemId || i.equipment_name === itemId)
        return inv ? inv.quantity : 0
    }

    const totalPower = inventory.reduce((sum, inv) => sum + (inv.power || 0) * (inv.quantity || 0), 0)

    return (
        <div>
            <style>{`
                @keyframes msShimmer { 0%{background-position:-200% center} 100%{background-position:200% center} }
                @keyframes msFloat { 0%,100%{transform:translateY(0)} 50%{transform:translateY(-4px)} }
                @keyframes msGlow { 0%,100%{box-shadow:0 0 15px rgba(201,168,76,0.08)} 50%{box-shadow:0 0 30px rgba(201,168,76,0.2)} }
                .ms-shimmer {
                    background: linear-gradient(90deg, #c9a84c 0%, #f5e6a3 25%, #c9a84c 50%, #f5e6a3 75%, #c9a84c 100%);
                    background-size: 200% auto;
                    -webkit-background-clip: text; -webkit-text-fill-color: transparent;
                    background-clip: text; animation: msShimmer 4s linear infinite;
                }
                .ms-cat-btn {
                    padding: 0.6rem 1rem; border-radius: 10px; border: 1px solid rgba(201,168,76,0.06);
                    background: rgba(8,8,20,0.4); cursor: pointer; transition: all 0.3s;
                    display: flex; flex-direction: column; align-items: center; gap: 0.3rem;
                    color: #6a6a90; font-size: 0.65rem; min-width: 80px;
                }
                .ms-cat-btn:hover { border-color: rgba(201,168,76,0.2); color: #c9a84c; }
                .ms-cat-btn.active { border-color: rgba(201,168,76,0.4); background: rgba(201,168,76,0.08); color: #c9a84c; }
                .ms-item {
                    padding: 1rem; background: rgba(8,8,20,0.45);
                    backdrop-filter: blur(15px); -webkit-backdrop-filter: blur(15px);
                    border: 1px solid rgba(201,168,76,0.06); border-radius: 14px;
                    transition: all 0.4s cubic-bezier(.175,.885,.32,1.275);
                    position: relative; overflow: hidden;
                }
                .ms-item::before {
                    content: ''; position: absolute; top: 0; left: 0; right: 0; height: 2px;
                    background: linear-gradient(90deg, transparent, rgba(201,168,76,0.25), transparent);
                    opacity: 0; transition: opacity 0.4s;
                }
                .ms-item:hover::before { opacity: 1; }
                .ms-item:hover { transform: translateY(-4px); border-color: rgba(201,168,76,0.2); box-shadow: 0 15px 40px rgba(0,0,0,0.4); }
                .ms-buy-btn {
                    padding: 0.4rem 0.8rem; border-radius: 8px; border: 1px solid rgba(52,211,153,0.3);
                    background: rgba(52,211,153,0.1); color: #42c9b0; cursor: pointer;
                    font-size: 0.7rem; font-weight: 700; transition: all 0.3s;
                    font-family: "'Orbitron','Cinzel',sans-serif";
                }
                .ms-buy-btn:hover { background: rgba(52,211,153,0.2); border-color: #42c9b0; transform: scale(1.05); }
                .ms-buy-btn:disabled { opacity: 0.4; cursor: not-allowed; transform: none; }
                .ms-owned { padding: 0.2rem 0.5rem; border-radius: 6px; background: rgba(201,168,76,0.1); color: #c9a84c; font-size: 0.6rem; font-weight: 700; }
            `}</style>

            {/* Header */}
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
                <h2 style={{ fontFamily: "'Cinzel','Vazirmatn',serif", fontSize: '1.3rem', fontWeight: 800, display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
                    <span style={{ fontSize: '1.4rem' }}>⚔️</span>
                    <span className="ms-shimmer">{isFa ? 'فروشگاه تجهیزات' : 'Equipment Shop'}</span>
                </h2>
                <div style={{ display: 'flex', gap: '1rem', alignItems: 'center' }}>
                    <div style={{ padding: '0.4rem 0.8rem', background: 'rgba(201,168,76,0.08)', borderRadius: '8px', border: '1px solid rgba(201,168,76,0.15)' }}>
                        <span style={{ fontSize: '0.7rem', color: '#6a6a90' }}>⚡ {isFa ? 'قدرت' : 'Power'}: </span>
                        <span style={{ fontSize: '0.8rem', color: '#c9a84c', fontFamily: "'Orbitron',sans-serif", fontWeight: 700 }}>{totalPower.toLocaleString()}</span>
                    </div>
                    <div style={{ padding: '0.4rem 0.8rem', background: 'rgba(240,208,96,0.08)', borderRadius: '8px', border: '1px solid rgba(240,208,96,0.15)' }}>
                        <span style={{ fontSize: '0.7rem', color: '#6a6a90' }}>💰 {isFa ? 'خزانه' : 'Treasury'}: </span>
                        <span style={{ fontSize: '0.8rem', color: '#f0d060', fontFamily: "'Orbitron',sans-serif", fontWeight: 700 }}>${(country.treasury || 0).toLocaleString()}</span>
                    </div>
                </div>
            </div>

            {/* Category Tabs (All / Infantry / Artillery / Armor / Aircraft / Naval / Other) */}
            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: '1.5rem' }}>
                {Object.entries(GROUP_META).map(([key, meta]) => (
                    <button key={key} className={`ms-cat-btn ${selectedCat === key ? 'active' : ''}`}
                        onClick={() => { setSelectedCat(key); setSearch('') }}>
                        <span style={{ fontSize: '1.2rem' }}>{meta.icon}</span>
                        <span>{isFa ? meta.fa : meta.en}</span>
                    </button>
                ))}
            </div>

            {/* Search */}
            <div style={{ marginBottom: '1rem' }}>
                <input type="text" placeholder={isFa ? 'جستجو...' : 'Search...'}
                    value={search} onChange={e => setSearch(e.target.value)}
                    style={{
                        width: '100%', padding: '0.6rem 1rem', background: 'rgba(8,8,20,0.4)',
                        border: '1px solid rgba(201,168,76,0.1)', borderRadius: '10px',
                        color: '#e8e8f0', fontSize: '0.85rem', outline: 'none',
                    }} />
            </div>

            {/* Items Grid */}
            <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(280px, 1fr))', gap: '0.8rem' }}>
                {items.map(item => {
                    const ownedQty = owned(item.id)
                    const canAfford = (country.treasury || 0) >= item.cost
                    const cm = CAT_META[item.cat] || CAT_META.special
                    return (
                        <div key={item.id} className="ms-item">
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'flex-start', marginBottom: '0.6rem' }}>
                                <div style={{ display: 'flex', alignItems: 'center', gap: '0.6rem' }}>
                                    <div style={{
                                        width: '40px', height: '40px', borderRadius: '10px',
                                        background: `${cm.color}10`, border: `1px solid ${cm.color}25`,
                                        display: 'flex', alignItems: 'center', justifyContent: 'center',
                                        fontSize: '1.3rem',
                                    }}>{item.icon}</div>
                                    <div>
                                        <div style={{ fontFamily: "'Inter','Vazirmatn',sans-serif", fontSize: '0.82rem', fontWeight: 700, color: '#e8e8f0', lineHeight: 1.3 }}>
                                            {isFa ? item.name.fa : item.name.en}
                                        </div>
                                        {ownedQty > 0 && <span className="ms-owned">{ownedQty}x</span>}
                                    </div>
                                </div>
                            </div>
                            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                                <div style={{ display: 'flex', gap: '0.8rem', alignItems: 'center' }}>
                                    <span style={{ fontFamily: "'Orbitron',sans-serif", fontSize: '0.75rem', color: '#f0d060', fontWeight: 700 }}>${item.cost.toLocaleString()}</span>
                                    <span style={{ fontSize: '0.65rem', color: '#6a6a90' }}>⚡{item.power}</span>
                                </div>
                                {isOwner && (
                                    <button className="ms-buy-btn" disabled={!canAfford}
                                        onClick={() => onBuy && onBuy(item.id)}>
                                        {isFa ? 'خرید' : 'Buy'}
                                    </button>
                                )}
                            </div>
                        </div>
                    )
                })}
            </div>
        </div>
    )
}
