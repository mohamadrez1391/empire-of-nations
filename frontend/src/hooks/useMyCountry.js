/**
 * Resolves the player's own country so screens outside the map flow can
 * link back to the right place.
 *
 * There may be several countries (one per world), so a screen can either
 * pass an explicit id or take the most recently joined one. Returns null
 * while loading, and `undefined` when the player holds no country, so
 * callers can tell "not known yet" from "has none".
 */
import { useEffect, useState } from 'react'
import { api } from '../api/client'

export function useMyCountry(explicitId) {
    const [countryId, setCountryId] = useState(explicitId ?? undefined)
    const [worldId, setWorldId] = useState(null)

    useEffect(() => {
        if (explicitId) {
            setCountryId(explicitId)
            return
        }
        let cancelled = false
        api.getHQ()
            .then(hq => {
                if (cancelled) return
                const worlds = hq?.worlds || []
                if (worlds.length === 0) {
                    setCountryId(null)
                    return
                }
                // Most recently joined world first, so the back link lands
                // on the campaign the player was last in.
                const latest = [...worlds].sort(
                    (a, b) => (b.last_income_at || '').localeCompare(a.last_income_at || '')
                )[0]
                setCountryId(latest.country_id)
                setWorldId(latest.world_id)
            })
            .catch(() => { if (!cancelled) setCountryId(null) })
        return () => { cancelled = true }
    }, [explicitId])

    /** Where a "back to my command" control should go. */
    const backTo = countryId ? `/country/${countryId}` : '/hq'

    return { countryId, worldId, backTo }
}
