// Nationcraft icon ordinance: single coherent stroke-icon set.
// 18px default, currentColor, 1.7px stroke. Game flavor (flags, terrain,
// unit glyphs) intentionally stays emoji — these cover UI commands.
const base = (children, vb = '0 0 24 24') => function Icon({ size = 18, style, className }) {
    return (
        <svg width={size} height={size} viewBox={vb} fill="none" stroke="currentColor"
            strokeWidth={1.7} strokeLinecap="round" strokeLinejoin="round"
            style={{ flexShrink: 0, verticalAlign: '-3px', ...style }} className={className} aria-hidden="true">
            {children}
        </svg>
    )
}

export const IconHome = base(<><path d="M3 11.5 12 4l9 7.5" /><path d="M5.5 10.5V20h13v-9.5" /><path d="M10 20v-5h4v5" /></>)
export const IconGlobe = base(<><circle cx="12" cy="12" r="8.5" /><path d="M3.5 12h17M12 3.5c2.4 2.3 3.6 5.2 3.6 8.5s-1.2 6.2-3.6 8.5c-2.4-2.3-3.6-5.2-3.6-8.5S9.6 5.8 12 3.5Z" /></>)
export const IconFlag = base(<><path d="M5 21V4" /><path d="M5 4.5c4-2.2 7 2.2 12 0v8.5c-5 2.2-8-2.2-12 0" /></>)
export const IconCart = base(<><path d="M3 4h2l2.4 11.2a1.5 1.5 0 0 0 1.5 1.3h7.9a1.5 1.5 0 0 0 1.5-1.2L20.5 8H6" /><circle cx="9.5" cy="20" r="1.3" /><circle cx="16.5" cy="20" r="1.3" /></>)
export const IconMap = base(<><path d="M9 4 3.5 6v14L9 18l6 2 5.5-2V4L15 6 9 4Z" /><path d="M9 4v14M15 6v14" /></>)
export const IconCoins = base(<><ellipse cx="12" cy="6" rx="7" ry="3" /><path d="M5 6v12c0 1.7 3.1 3 7 3s7-1.3 7-3V6" /><path d="M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3" /></>)
export const IconUsers = base(<><circle cx="9" cy="8" r="3.2" /><path d="M3.5 19c.6-3 2.9-4.5 5.5-4.5s4.9 1.5 5.5 4.5" /><circle cx="16.5" cy="9" r="2.4" /><path d="M16 14.6c2.3.2 3.9 1.6 4.4 4" /></>)
export const IconSwords = base(<><path d="M4 4l9.5 9.5M4 4v4M4 4h4M20 4 10.5 13.5M20 4v4M20 4h-4" /><path d="M7.5 15.5 4 20l4.5-1M16.5 15.5 20 20l-4.5-1" /></>)
export const IconShield = base(<><path d="M12 3 5 5.8v5.4c0 4.4 2.9 7.6 7 9.3 4.1-1.7 7-4.9 7-9.3V5.8L12 3Z" /><path d="m9 11.5 2.2 2.2L15.5 9.5" /></>)
export const IconFlask = base(<><path d="M10 3h4M10.5 3v5.2L5.5 17a2 2 0 0 0 1.8 3h9.4a2 2 0 0 0 1.8-3L13.5 8.2V3" /><path d="M8 14h8" /></>)
export const IconEye = base(<><path d="M2.5 12S6 5.8 12 5.8 21.5 12 21.5 12 18 18.2 12 18.2 2.5 12 2.5 12Z" /><circle cx="12" cy="12" r="2.6" /></>)
export const IconFactory = base(<><path d="M4 20V10l5 3.5V10l5 3.5V5.5A1.5 1.5 0 0 1 15.5 4h4A1.5 1.5 0 0 1 21 5.5V20H4Z" /><path d="M4 20h17M7.5 17h1.5M12 17h1.5M16.5 17H18" /></>)
export const IconHandshake = base(<><path d="m3 8 4.5 4.5L12 8l4.5 4.5L21 8" /><path d="M7.5 12.5 5 18l4 1.5M16.5 12.5 19 18l-4 1.5" /></>)
export const IconBell = base(<><path d="M6 10a6 6 0 0 1 12 0c0 4 1.5 5.5 1.5 5.5h-15S6 14 6 10" /><path d="M10 19a2.2 2.2 0 0 0 4 0" /></>)
export const IconPlus = base(<><path d="M12 5v14M5 12h14" /></>)
export const IconMinus = base(<><path d="M5 12h14" /></>)
export const IconSearch = base(<><circle cx="11" cy="11" r="6.5" /><path d="m16 16 4.5 4.5" /></>)
export const IconX = base(<><path d="m6 6 12 12M18 6 6 18" /></>)
export const IconCheck = base(<><path d="m4.5 12.5 5 5L19.5 7" /></>)
export const IconChevronRight = base(<><path d="m9 5 7 7-7 7" /></>)
export const IconStar = base(<><path d="m12 3.5 2.6 5.4 5.9.8-4.3 4.1 1 5.8-5.2-2.8-5.2 2.8 1-5.8L3.5 9.7l5.9-.8L12 3.5Z" /></>)
export const IconZap = base(<><path d="M13 2.5 5 13.5h5.5L10.5 21.5l8-11h-5.5l.5-8Z" /></>)
export const IconAnchor = base(<><circle cx="12" cy="5" r="2" /><path d="M12 7v13M5 13a7 7 0 0 0 14 0" /><path d="M8 11H4.5M20 11h-3.5" /></>)
export const IconPlane = base(<><path d="M10.5 13.5 3 11l1.5-1.5L11 11l3.5-5.5c.8-1.2 2.6-1.4 3.4-.6.8.8.6 2.6-.6 3.4L13 11.5l1.5 6.5L13 19.5l-2.5-6Z" /></>)
export const IconAlert = base(<><path d="M12 3.5 2.5 20h19L12 3.5Z" /><path d="M12 10v4M12 17.2v.3" /></>)
export const IconInfo = base(<><circle cx="12" cy="12" r="8.5" /><path d="M12 11v5M12 7.8v.3" /></>)
export const IconSettings = base(<><circle cx="12" cy="12" r="3" /><path d="M12 2.8v2.6M12 18.6v2.6M2.8 12h2.6M18.6 12h2.6M5.5 5.5l1.8 1.8M16.7 16.7l1.8 1.8M18.5 5.5l-1.8 1.8M7.3 16.7l-1.8 1.8" /></>)
export const IconLogout = base(<><path d="M14 4h5v16h-5M10 8l-4 4 4 4M6 12h11" /></>)
export const IconTrophy = base(<><path d="M8 4h8v5a4 4 0 0 1-8 0V4Z" /><path d="M8 5H4.5a3.5 3.5 0 0 0 3.8 3.9M16 5h3.5a3.5 3.5 0 0 1-3.8 3.9M12 13v4M8.5 20h7M10 17h4" /></>)
export const IconChevronDown = base(<><path d="m5 9 7 7 7-7" /></>)
