/** Small shared helpers and label maps for the chamber. */

export const STATUS_LABEL = {
  open: 'Awaiting Response',
  accepted: 'Accepted',
  declined: 'Declined',
  withdrawn: 'Withdrawn',
  published: 'Published',
}

export const KIND_LABEL = {
  negotiation: 'Negotiation',
  statement: 'Official Statement',
}

export const RELATION_LABEL = {
  allied: 'Allied',
  alliance: 'Allied',
  friendly: 'Friendly',
  neutral: 'Neutral',
  hostile: 'Hostile',
  rival: 'Rival',
  war: 'At War',
}

const MONTHS = ['Jan', 'Feb', 'Mar', 'Apr', 'May', 'Jun', 'Jul', 'Aug', 'Sep', 'Oct', 'Nov', 'Dec']

export function formatDate(value) {
  if (!value) return ''
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return ''
  return `${d.getDate()} ${MONTHS[d.getMonth()]} ${d.getFullYear()}`
}

export function formatDateTime(value) {
  if (!value) return ''
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return ''
  const hh = String(d.getHours()).padStart(2, '0')
  const mm = String(d.getMinutes()).padStart(2, '0')
  return `${d.getDate()} ${MONTHS[d.getMonth()]} ${d.getFullYear()} · ${hh}:${mm}`
}

/** Relative time for the carousel, falling back to a date past a month. */
export function shortAgo(value) {
  if (!value) return ''
  const d = new Date(value)
  if (Number.isNaN(d.getTime())) return ''
  const secs = Math.floor((Date.now() - d.getTime()) / 1000)
  if (secs < 60) return 'just now'
  if (secs < 3600) return `${Math.floor(secs / 60)}m ago`
  if (secs < 86400) return `${Math.floor(secs / 3600)}h ago`
  if (secs < 604800) return `${Math.floor(secs / 86400)}d ago`
  return formatDate(value)
}

/** "Nauru → Kiribati", or "Nauru → The World" for a broadcast. */
export function partyLine(doc) {
  if (!doc) return ''
  const to = doc.recipient ? doc.recipient.name : 'The World'
  return `${doc.sender.name} → ${to}`
}

export function maxLengthError(value, limit) {
  return String(value || '').length >= limit
}
