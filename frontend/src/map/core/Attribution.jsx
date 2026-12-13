/**
 * Map attribution bar.
 *
 * OSM data (via Mapterhorn terrain) legally requires visible attribution.
 * This component renders the required strings in a quiet corner bar so
 * every host page satisfies the licence without duplicating markup.
 */
export default function Attribution({ items }) {
  if (!items?.length) return null
  return (
    <div
      style={{
        position: 'absolute',
        bottom: 4,
        right: 6,
        zIndex: 80,
        display: 'flex',
        gap: 10,
        fontSize: 9,
        color: 'rgba(120,145,165,0.75)',
        background: 'rgba(4,12,20,0.55)',
        padding: '2px 8px',
        borderRadius: 4,
        pointerEvents: 'auto',
      }}
      // eslint-disable-next-line react/no-danger
      dangerouslySetInnerHTML={{
        __html: items.map(a => `<span>${a}</span>`).join(''),
      }}
    />
  )
}
