// Compact number formatting for the game HUD. Backend values are never
// altered — compact forms are display-only; exact values go in tooltips.

const UNITS = [
    [1e12, 'T'],
    [1e9, 'B'],
    [1e6, 'M'],
    [1e3, 'K'],
]

export function fmtCompact(val) {
    const n = Number(val)
    if (!Number.isFinite(n)) return '0'
    const neg = n < 0
    const abs = Math.abs(n)
    const sign = neg ? '-' : ''
    for (let i = 0; i < UNITS.length; i++) {
        const [threshold, suffix] = UNITS[i]
        if (abs >= threshold) {
            let v = abs / threshold
            let sfx = suffix
            // Roll up: 999.9M renders as 1.0B, never 1000M.
            if (v >= 999.5 && i > 0) {
                v = abs / UNITS[i - 1][0]
                sfx = UNITS[i - 1][1]
            }
            const str = v >= 100 ? Math.round(v).toString() : v.toFixed(1)
            return `${sign}${str}${sfx}`
        }
    }
    return `${sign}${Math.round(abs).toString()}`
}

export function fmtFull(val) {
    const n = Number(val)
    if (!Number.isFinite(n)) return '0'
    return Math.round(n).toLocaleString('en-US')
}

export function fmtMoney(val) {
    return `$${fmtCompact(val)}`
}

export function fmtMoneyFull(val) {
    const n = Number(val)
    if (!Number.isFinite(n)) return '$0'
    return '$' + Math.round(n).toLocaleString('en-US')
}

export function fmtPct(val, digits = 0) {
    const n = Number(val)
    if (!Number.isFinite(n)) return '—'
    return `${n.toFixed(digits)}%`
}
