import i18n from 'i18next'
import { initReactI18next } from 'react-i18next'
import en from './en.json'
import fa from './fa.json'

const savedLang = localStorage.getItem('eon-language') || 'en'

i18n.use(initReactI18next).init({
    resources: {
        en: { translation: en },
        fa: { translation: fa },
    },
    lng: savedLang,
    fallbackLng: 'en',
    interpolation: { escapeValue: false },
})

function applyDirection(lng) {
    const isRtl = lng === 'fa'
    localStorage.setItem('eon-language', lng)
    document.documentElement.lang = lng
    document.documentElement.dir = isRtl ? 'rtl' : 'ltr'
    document.body.classList.toggle('rtl', isRtl)
    // Apply font class for Vazirmatn in Farsi mode
    document.body.style.fontFamily = isRtl ? "'Vazirmatn', 'Inter', sans-serif" : ''
}

i18n.on('languageChanged', applyDirection)

// Apply on init
applyDirection(savedLang)

export default i18n
