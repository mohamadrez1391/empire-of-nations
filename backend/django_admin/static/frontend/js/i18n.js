/**
 * Lightweight i18n module for NationCraft
 * Supports EN/FA with RTL toggle
 */
const translations = {
    en: {
        app_name: "NationCraft",
        app_tagline: "Build. Conquer. Dominate.",
        landing: {
            nav_features: "COMMAND EVERY ASPECT OF YOUR NATION",
            nav_eras: "CHOOSE YOUR ERA",
            nav_faq: "FREQUENTLY ASKED QUESTIONS",
            sign_up: "SIGN UP",
            log_in: "LOG IN",
            scroll_down: "Scroll Down",
            subtitle: "The ultimate geopolitical MMO strategy platform",
            guest_mode: "GUEST MODE",
            features_title: "Command Your Empire",
            f1_title: "Nation Building",
            f1_desc: "Build factories, power plants, refineries, and military bases to strengthen your economy and military.",
            f2_title: "Military Strategy",
            f2_desc: "Recruit infantry, armor, artillery, fighters, and naval forces. Deploy and attack strategically.",
            f3_title: "Diplomacy & Alliances",
            f3_desc: "Form alliances, negotiate treaties, and build diplomatic relationships with other nations.",
            f4_title: "Research & Technology",
            f4_desc: "Invest in military, economy, energy, medicine, communications, and industry research.",
            f5_title: "Global Market",
            f5_desc: "Trade resources on the global market. Buy and sell oil, steel, and energy.",
            f6_title: "Multiple Victory Paths",
            f6_desc: "Win through military supremacy, economic dominance, political alliances, or technological leadership.",
            eras_title: "Choose Your Era",
            faq_title: "Frequently Asked Questions",
            faq1_q: "How do I start playing?",
            faq1_a: "Create an account, choose a world, create your country, and start building your empire!",
            faq2_q: "Can I play with friends?",
            faq2_a: "Yes! Form alliances with other players, share resources, and coordinate military strategies.",
            faq3_q: "What are the victory conditions?",
            faq3_a: "You can win through military supremacy, economic dominance, the largest alliance, technological leadership, or global influence.",
            footer: "NATIONCRAFT - The Ultimate Geopolitical Strategy Game"
        },
        nav: {
            dashboard: "Dashboard",
            worlds: "Worlds",
            countries: "Countries",
            military: "Military",
            economy: "Economy",
            diplomacy: "Diplomacy",
            research: "Research",
            market: "Market",
            admin: "Admin",
            login: "Login",
            register: "Register",
            logout: "Logout",
            profile: "Profile"
        },
        auth: {
            login_title: "Sign In",
            register_title: "Create Account",
            username: "Username",
            email: "Email",
            password: "Password",
            confirm_password: "Confirm Password",
            display_name: "Display Name",
            login_btn: "Sign In",
            register_btn: "Create Account",
            no_account: "Don't have an account?",
            has_account: "Already have an account?",
            login_link: "Sign in",
            register_link: "Sign up",
            passwords_mismatch: "Passwords do not match"
        },
        dashboard: {
            welcome: "Welcome to NationCraft",
            subtitle: "Build your empire, lead your nation to glory",
            my_countries: "My Countries",
            active_worlds: "Active Worlds",
            recent_events: "Recent Events",
            quick_actions: "Quick Actions",
            create_world: "Create World",
            create_country: "Create Country",
            no_countries: "No countries yet. Create one to begin!",
            no_worlds: "No active worlds. Create one to start!"
        },
        world: {
            title: "Worlds",
            create: "Create World",
            name: "World Name",
            era: "Era",
            turn: "Turn",
            speed: "Speed",
            private: "Private",
            public: "Public",
            countries: "Countries",
            provinces: "Provinces",
            events: "Events",
            advance_turn: "Advance Turn",
            view_map: "View Map"
        },
        country: {
            title: "Countries",
            create: "Create Country",
            name: "Country Name",
            leader: "Leader",
            government: "Government",
            republic: "Republic",
            monarchy: "Monarchy",
            dictatorship: "Dictatorship",
            theocracy: "Theocracy",
            treasury: "Treasury",
            population: "Population",
            gdp: "GDP",
            approval: "Approval",
            military_power: "Military Power",
            influence: "Influence",
            technology: "Technology",
            oil: "Oil",
            steel: "Steel",
            energy: "Energy",
            manpower: "Manpower",
            tax_rate: "Tax Rate",
            at_war: "At War",
            peace: "At Peace",
            war_exhaustion: "War Exhaustion"
        },
        buildings: {
            title: "Buildings",
            factory: "Factory",
            power_plant: "Power Plant",
            refinery: "Refinery",
            barracks: "Barracks",
            research_center: "Research Center",
            port: "Port",
            airport: "Airport",
            build: "Build",
            quantity: "Qty"
        },
        military: {
            title: "Military",
            units: "Units",
            infantry: "Infantry",
            armor: "Armor",
            artillery: "Artillery",
            fighter: "Fighter",
            naval: "Naval",
            recruit: "Recruit",
            deploy: "Deploy",
            attack: "Attack",
            province_attack: "Province Assault",
            movements: "Movements",
            forces: "Stationed Forces",
            reserves: "Reserve Forces",
            power: "Power"
        },
        diplomacy: {
            title: "Diplomacy",
            relations: "Relations",
            peace: "Peace",
            trade: "Trade",
            alliance: "Alliance",
            war: "War",
            create_relation: "Create Relation",
            alliances: "Alliances",
            create_alliance: "Create Alliance",
            join_alliance: "Join Alliance",
            members: "Members",
            chat: "Alliance Chat",
            send_message: "Send Message"
        },
        research: {
            title: "Research",
            military: "Military",
            economy: "Economy",
            energy: "Energy",
            medicine: "Medicine",
            communications: "Communications",
            industry: "Industry",
            start: "Start Research",
            progress: "Progress",
            level: "Level",
            active: "Active"
        },
        market: {
            title: "Market",
            create_offer: "Create Offer",
            resource: "Resource",
            price: "Price",
            quantity: "Quantity",
            buy: "Buy",
            sell: "Sell",
            cancel: "Cancel",
            oil: "Oil",
            steel: "Steel",
            energy: "Energy",
            total: "Total"
        },
        events: {
            build: "Construction",
            recruit: "Recruitment",
            war: "Warfare",
            diplomacy: "Diplomacy",
            research: "Research",
            alliance: "Alliance",
            market: "Market",
            system: "System",
            unrest: "Civil Unrest",
            global_event: "Global Event",
            victory: "Victory"
        },
        admin: {
            title: "Admin Panel",
            dashboard: "Dashboard",
            countries: "Countries",
            worlds: "Worlds",
            users: "Users",
            events: "Events",
            combat_logs: "Combat Logs",
            advance_all: "Advance All Worlds"
        },
        common: {
            save: "Save",
            cancel: "Cancel",
            delete: "Delete",
            edit: "Edit",
            create: "Create",
            loading: "Loading...",
            error: "Error",
            success: "Success",
            confirm: "Confirm",
            back: "Back",
            next: "Next",
            search: "Search",
            filter: "Filter",
            no_data: "No data available",
            language: "Language",
            english: "English",
            farsi: "فارسی",
            settings: "Settings"
        }
    },
    fa: {
        app_name: "نیشن کرفت",
        app_tagline: "بساز. فتح کن. حکومت کن.",
        landing: {
            nav_features: "بر هر جنبه از ملت خود فرمان دهید",
            nav_eras: "عصر خود را انتخاب کنید",
            nav_faq: "سوالات متداول",
            sign_up: "ثبت‌نام",
            log_in: "ورود",
            scroll_down: "پایین بروید",
            subtitle: "نهایت پلتفرم استراتژی چندنفره",
            guest_mode: "حالت مهمان",
            features_title: "امپراتوری خود را فرماندهی کنید",
            f1_title: "ساخت ملت",
            f1_desc: "کارخانه، نیروگاه، پالایشگاه و پایگاه نظامی بسازید تا اقتصاد و ارتش خود را تقویت کنید.",
            f2_title: "استراتژی نظامی",
            f2_desc: "پیاده‌نظام، زرهی، توپخانه، جنگنده و نیروی دریایی استخدام کنید. به صورت استراتژیک مستقر و حمله کنید.",
            f3_title: "دیپلماسی و اتحادها",
            f3_desc: "ائتلاف تشکیل دهید، معاملات دیپلماتیک برقرار کنید و روابط با سایر ملت‌ها را بسازید.",
            f4_title: "تحقیق و فناوری",
            f4_desc: "در تحقیقات نظامی، اقتصاد، انرژی، پزشکی، ارتباطات و صنعت سرمایه‌گذاری کنید.",
            f5_title: "بازار جهانی",
            f5_desc: "منابع را در بازار جهانی معامله کنید. نفت، فولاد و انرژی بخرید و بفروشید.",
            f6_title: "مسیرهای مختلف پیروزی",
            f6_desc: "از طریق برتری نظامی، سلطه اقتصادی، اتحادهای سیاسی یا رهبری فناوری پیروز شوید.",
            eras_title: "عصر خود را انتخاب کنید",
            faq_title: "سوالات متداول",
            faq1_q: "چگونه بازی را شروع کنم؟",
            faq1_a: "حساب کاربری بسازید، یک جهان انتخاب کنید، کشور خود را بسازید و شروع به ساخت امپراتوری کنید!",
            faq2_q: "آیا می‌توانم با دوستان بازی کنم؟",
            faq2_a: "بله! با سایر بازیکنان ائتلاف تشکیل دهید، منابع را به اشتراک بگذارید و استراتژی‌های نظامی را هماهنگ کنید.",
            faq3_q: "شرایط پیروزی چیست؟",
            faq3_a: "از طریق برتری نظامی، سلطه اقتصادی، بزرگترین ائتلاف، رهبری فناوری یا نفوذ جهانی پیروز شوید.",
            footer: "نیشن کرفت - نهایت بازی استراتژی ژئوپلیتیک"
        },
        nav: {
            dashboard: "داشبورد",
            worlds: "جهان‌ها",
            countries: "کشورها",
            military: "نظامی",
            economy: "اقتصاد",
            diplomacy: "دیپلماسی",
            research: "تحقیقات",
            market: "بازار",
            admin: "ادمین",
            login: "ورود",
            register: "ثبت‌نام",
            logout: "خروج",
            profile: "پروفایل"
        },
        auth: {
            login_title: "ورود به حساب",
            register_title: "ایجاد حساب کاربری",
            username: "نام کاربری",
            email: "ایمیل",
            password: "رمز عبور",
            confirm_password: "تکرار رمز عبور",
            display_name: "نام نمایشی",
            login_btn: "ورود",
            register_btn: "ایجاد حساب",
            no_account: "حساب ندارید؟",
            has_account: "قبلاً ثبت‌نام کرده‌اید؟",
            login_link: "ورود",
            register_link: "ثبت‌نام",
            passwords_mismatch: "رمزهای عبور مطابقت ندارند"
        },
        dashboard: {
            welcome: "به نیشن کرفت خوش آمدید",
            subtitle: "امپراتوری خود را بسازید، ملت خود را به شکوه برسانید",
            my_countries: "کشورهای من",
            active_worlds: "جهان‌های فعال",
            recent_events: "رویدادهای اخیر",
            quick_actions: "عملیات سریع",
            create_world: "ایجاد جهان",
            create_country: "ایجاد کشور",
            no_countries: "هنوز کشوری ندارید. یکی بسازید!",
            no_worlds: "جهان فعالی نیست. یکی بسازید!"
        },
        world: {
            title: "جهان‌ها",
            create: "ایجاد جهان",
            name: "نام جهان",
            era: "دوره زمانی",
            turn: "نوبت",
            speed: "سرعت",
            private: "خصوصی",
            public: "عمومی",
            countries: "کشورها",
            provinces: "استان‌ها",
            events: "رویدادها",
            advance_turn: "پیشرفت نوبت",
            view_map: "مشاهده نقشه"
        },
        country: {
            title: "کشورها",
            create: "ایجاد کشور",
            name: "نام کشور",
            leader: "رهبر",
            government: "نوع حکومت",
            republic: "جمهوری",
            monarchy: "پادشاهی",
            dictatorship: "دیکتاتوری",
            theocracy: "حکومت دینی",
            treasury: "خزانه",
            population: "جمعیت",
            gdp: "تولید ناخالص",
            approval: "محبوبیت",
            military_power: "قدرت نظامی",
            influence: "نفوذ",
            technology: "فناوری",
            oil: "نفت",
            steel: "فولاد",
            energy: "انرژی",
            manpower: "نیروی انسانی",
            tax_rate: "نرخ مالیات",
            at_war: "در حال جنگ",
            peace: "در حال صلح",
            war_exhaustion: "خستگی جنگ"
        },
        buildings: {
            title: "ساختمان‌ها",
            factory: "کارخانه",
            power_plant: "نیروگاه",
            refinery: "پالایشگاه",
            barracks: "پادگان",
            research_center: "مرکز تحقیقات",
            port: "بندر",
            airport: "فرودگاه",
            build: "ساخت",
            quantity: "تعداد"
        },
        military: {
            title: "نظامی",
            units: "واحدها",
            infantry: "پیاده‌نظام",
            armor: "زرهی",
            artillery: "توپخانه",
            fighter: "جنگنده",
            naval: "دریایی",
            recruit: "سربازگیری",
            deploy: "استقرار",
            attack: "حمله",
            province_attack: "حمله استانی",
            movements: "جابجایی‌ها",
            forces: "نیروهای مستقر",
            reserves: "نیروهای ذخیره",
            power: "قدرت"
        },
        diplomacy: {
            title: "دیپلماسی",
            relations: "روابط",
            peace: "صلح",
            trade: "تجارت",
            alliance: "اتحاد",
            war: "جنگ",
            create_relation: "ایجاد رابطه",
            alliances: "ائتلاف‌ها",
            create_alliance: "ایجاد ائتلاف",
            join_alliance: "پیوستن به ائتلاف",
            members: "اعضا",
            chat: "گفتگوی ائتلاف",
            send_message: "ارسال پیام"
        },
        research: {
            title: "تحقیقات",
            military: "نظامی",
            economy: "اقتصاد",
            energy: "انرژی",
            medicine: "پزشکی",
            communications: "ارتباطات",
            industry: "صنعت",
            start: "شروع تحقیق",
            progress: "پیشرفت",
            level: "سطح",
            active: "فعال"
        },
        market: {
            title: "بازار",
            create_offer: "ایجاد آگهی",
            resource: "منبع",
            price: "قیمت",
            quantity: "تعداد",
            buy: "خرید",
            sell: "فروش",
            cancel: "لغو",
            oil: "نفت",
            steel: "فولاد",
            energy: "انرژی",
            total: "مجموع"
        },
        events: {
            build: "ساخت‌وساز",
            recruit: "سربازگیری",
            war: "جنگ",
            diplomacy: "دیپلماسی",
            research: "تحقیقات",
            alliance: "ائتلاف",
            market: "بازار",
            system: "سیستم",
            unrest: "ناآرامی داخلی",
            global_event: "رویداد جهانی",
            victory: "پیروزی"
        },
        admin: {
            title: "پنل ادمین",
            dashboard: "داشبورد",
            countries: "کشورها",
            worlds: "جهان‌ها",
            users: "کاربران",
            events: "رویدادها",
            combat_logs: "گزارش‌های نبرد",
            advance_all: "پیشرفت همه جهان‌ها"
        },
        common: {
            save: "ذخیره",
            cancel: "لغو",
            delete: "حذف",
            edit: "ویرایش",
            create: "ایجاد",
            loading: "در حال بارگذاری...",
            error: "خطا",
            success: "موفقیت",
            confirm: "تأیید",
            back: "بازگشت",
            next: "بعدی",
            search: "جستجو",
            filter: "فیلتر",
            no_data: "داده‌ای موجود نیست",
            language: "زبان",
            english: "English",
            farsi: "فارسی",
            settings: "تنظیمات"
        }
    }
};

class I18n {
    constructor() {
        this.lang = localStorage.getItem('eon-language') || 'en';
        this.applyDirection();
    }

    t(key) {
        const keys = key.split('.');
        let value = translations[this.lang];
        for (const k of keys) {
            value = value?.[k];
        }
        return value || key;
    }

    setLang(lang) {
        this.lang = lang;
        localStorage.setItem('eon-language', lang);
        this.applyDirection();
        document.querySelectorAll('[data-i18n]').forEach(el => {
            const key = el.getAttribute('data-i18n');
            el.textContent = this.t(key);
        });
        document.querySelectorAll('[data-i18n-placeholder]').forEach(el => {
            const key = el.getAttribute('data-i18n-placeholder');
            el.placeholder = this.t(key);
        });
    }

    toggle() {
        this.setLang(this.lang === 'en' ? 'fa' : 'en');
    }

    applyDirection() {
        if (this.lang === 'fa') {
            document.body.classList.add('rtl');
            document.documentElement.setAttribute('dir', 'rtl');
            document.documentElement.setAttribute('lang', 'fa');
        } else {
            document.body.classList.remove('rtl');
            document.documentElement.setAttribute('dir', 'ltr');
            document.documentElement.setAttribute('lang', 'en');
        }
    }
}

const i18n = new I18n();
