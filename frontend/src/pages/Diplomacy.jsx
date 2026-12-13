/**
 * /diplomacy — the chamber, reached directly rather than through the deck.
 *
 * The map's Diplomacy button opens the chamber in place (see
 * CountryLobby). This route exists for the navbar and for a direct link,
 * so it resolves which nation to open the chamber for and then hands over
 * to the same component. Closing returns to the map.
 */
import { useEffect, useState } from 'react'
import { useNavigate, useParams, useLocation } from 'react-router-dom'
import { useTranslation } from 'react-i18next'
import { api } from '../api/client'
import DiplomaticChamber from '../map/diplomacy/DiplomaticChamber'

export default function Diplomacy({ user }) {
  const navigate = useNavigate()
  const params = useParams()
  const location = useLocation()
  const { t } = useTranslation()
  const [countryId, setCountryId] = useState(null)
  const [state, setState] = useState('loading')

  useEffect(() => {
    let cancelled = false

    async function resolve() {
      if (!user) return
      // A country in the URL wins; otherwise fall back to the player's
      // first held nation, preferring one in an active world.
      try {
        if (params.id) {
          setCountryId(Number(params.id))
          setState('ready')
          return
        }
        const mine = await api.getCountries(`owner_id=${user.id}`)
        if (cancelled) return
        if (!mine || !mine.length) {
          setState('empty')
          return
        }
        const preferred =
          mine.find((c) => c.is_active !== false && c.status === 'active')
          || mine.find((c) => c.status === 'active')
          || mine[0]
        setCountryId(preferred.id)
        setState('ready')
      } catch {
        if (!cancelled) setState('empty')
      }
    }

    resolve()
    return () => { cancelled = true }
  }, [user, params.id])

  if (state === 'loading') {
    return (
      <div style={{ display: 'grid', placeItems: 'center', height: '100vh', color: '#8fa1ba' }}>
        {t('Opening the Chamber…', 'در حال باز کردن اتاق…')}
      </div>
    )
  }

  if (state === 'empty' || !countryId) {
    return (
      <div style={{ display: 'grid', placeItems: 'center', height: '100vh', textAlign: 'center', gap: 14 }}>
        <div style={{ color: '#e2c473', fontSize: 17, letterSpacing: '0.1em' }}>
          {t('No nation to represent', 'ملی برای نمایندگی وجود ندارد')}
        </div>
        <div style={{ color: '#61728c', fontSize: 13, maxWidth: 380, lineHeight: 1.7 }}>
          {t(
            'The chamber is opened by a nation. Claim one from a world first.',
            'اتاق با یک کشور باز می‌شود. ابتدا از یک جهان یک کشور انتخاب کنید.',
          )}
        </div>
        <button className="cl-deck__btn" onClick={() => navigate('/worlds')}>
          {t('Choose a world', 'انتخاب جهان')}
        </button>
      </div>
    )
  }

  return (
    <DiplomaticChamber
      key={countryId}
      countryId={countryId}
      worldId={null}
      onClose={() => {
        const back = location.state?.from
        navigate(back || `/country/${countryId}`)
      }}
    />
  )
}
