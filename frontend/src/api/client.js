const API_BASE = '/api/v1'

const ACCESS_KEY = 'eon-token'
const REFRESH_KEY = 'eon-refresh'

// Single in-flight refresh promise shared by all concurrent 401s, so N
// simultaneous expired-token requests trigger exactly one refresh call.
let refreshPromise = null

function clearAuth() {
    localStorage.removeItem(ACCESS_KEY)
    localStorage.removeItem(REFRESH_KEY)
}

// Auth endpoints that must never trigger a silent refresh:
// - the refresh call itself (would recurse)
// - login/register (a 401 here means bad credentials, not an expired session)
const NO_REFRESH_PATHS = ['/auth/refresh/', '/auth/login/', '/auth/register/']

// Existing auth-flow exit: wipe auth state and send the user to the login page,
// so a dead session never leaves them staring at a protected URL.
// The error is tagged so callers can distinguish a truly dead session (401
// chain exhausted) from transient failures (rate limits, network blips)
// which must NEVER wipe a valid session.
function handleAuthFailure() {
    clearAuth()
    if (!window.location.pathname.startsWith('/login')) {
        window.location.href = '/login'
    } else {
        window.location.reload()
    }
    const err = new Error('Session expired. Please login again.')
    err.code = 'SESSION_EXPIRED'
    throw err
}

// Raw refresh call — deliberately NOT via request() so it can never recurse
// into the 401 handler. Resolves with the new access token and persists the
// rotated refresh token issued by the backend.
function refreshAccessToken() {
    if (!refreshPromise) {
        const storedRefresh = localStorage.getItem(REFRESH_KEY)
        refreshPromise = (async () => {
            if (!storedRefresh) throw new Error('No refresh token')
            let res
            try {
                res = await fetch(`${API_BASE}/auth/refresh/`, {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ refresh: storedRefresh }),
                })
            } catch (fetchErr) {
                throw new Error('Server is not running. Please start the backend server.')
            }
            if (!res.ok) throw new Error('Refresh failed')
            const data = await res.json()
            if (!data.access) throw new Error('Refresh failed')
            localStorage.setItem(ACCESS_KEY, data.access)
            // Backend rotates refresh tokens: replace the stored one.
            if (data.refresh) localStorage.setItem(REFRESH_KEY, data.refresh)
            return data.access
        })().finally(() => { refreshPromise = null })
    }
    return refreshPromise
}

async function request(path, options = {}, retry = true) {
    const token = localStorage.getItem(ACCESS_KEY)
    const headers = { 'Content-Type': 'application/json', ...options.headers }
    if (token) headers['Authorization'] = `Bearer ${token}`
    let res
    try {
        res = await fetch(`${API_BASE}${path}`, { ...options, headers })
    } catch (fetchErr) {
        throw new Error('Server is not running. Please start the backend server.')
    }
    if (res.status === 401 && !NO_REFRESH_PATHS.includes(path)) {
        // Never retry more than once per request — this guarantees no loops.
        if (!retry) return handleAuthFailure()
        try {
            await refreshAccessToken()
        } catch {
            return handleAuthFailure()
        }
        // Retry the original request exactly once with the new access token.
        return request(path, options, false)
    }
    if (res.status === 401 && path === '/auth/refresh/') return handleAuthFailure()
    // NOTE: 401s from /auth/login/ and /auth/register/ fall through below so
    // the real backend error (e.g. "Invalid credentials") reaches the form.
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: `Request failed (${res.status})` }))
        let msg = err.detail
        if (!msg) {
            // Handle DRF field-level errors like {"email": ["Enter a valid email."]}
            const fieldErrors = []
            for (const [field, errors] of Object.entries(err)) {
                if (field === 'non_field_errors') {
                    fieldErrors.push(...(Array.isArray(errors) ? errors : [errors]))
                } else if (Array.isArray(errors)) {
                    fieldErrors.push(errors.join(' '))
                } else if (typeof errors === 'string') {
                    fieldErrors.push(errors)
                }
            }
            msg = fieldErrors.length > 0 ? fieldErrors.join('. ') : `Request failed (${res.status})`
        }
        if (Array.isArray(msg)) {
            msg = msg.map(e => {
                const m = typeof e === 'string' ? e : (e.msg || JSON.stringify(e))
                return m.startsWith('Value error, ') ? m.slice(14) : m
            }).join(', ')
        }
        throw new Error(msg)
    }
    return res.json()
}

export const api = {
    // Auth
    login: (data) => request('/auth/login/', { method: 'POST', body: JSON.stringify(data) }),
    register: (data) => request('/auth/register/', { method: 'POST', body: JSON.stringify(data) }),
    refreshToken: (refresh) => request('/auth/refresh/', { method: 'POST', body: JSON.stringify({ refresh }) }),
    getMe: () => request('/auth/me/'),
    updateMe: (data) => request('/auth/me/', { method: 'PUT', body: JSON.stringify(data) }),
    changePassword: (data) => request('/auth/me/password/', { method: 'POST', body: JSON.stringify(data) }),
    getUserStats: () => request('/auth/me/stats/'),
    // The HQ and notification endpoints are served by the game app under
    // /api/v1/, not by the accounts app under /api/v1/auth/.
    getHQ: () => request('/me/hq/'),
    getNotifications: () => request('/me/notifications/'),
    markNotificationRead: (id) => request('/me/notifications/', { method: 'POST', body: JSON.stringify({ id }) }),
    updateLanguage: (lang) => request(`/auth/me/language/?lang=${lang}`, { method: 'PUT' }),

    // Admin - Users
    getUsers: (params = '') => request(`/auth/users/${params ? `?${params}` : ''}`),
    getUser: (id) => request(`/auth/users/${id}/`),
    toggleSuperuser: (id) => request(`/auth/users/${id}/superuser/`, { method: 'PUT' }),
    toggleActive: (id) => request(`/auth/users/${id}/active/`, { method: 'PUT' }),

    // Admin - Equipment
    adminGetEquipment: () => request('/admin/equipment/'),
    adminCreateEquipment: (data) => request('/admin/equipment/', { method: 'POST', body: JSON.stringify(data) }),
    adminUpdateEquipment: (id, data) => request(`/admin/equipment/${id}/`, { method: 'PUT', body: JSON.stringify(data) }),
    adminDeleteEquipment: (id) => request(`/admin/equipment/${id}/`, { method: 'DELETE' }),

    // Worlds
    getWorlds: (params = '') => request(`/worlds/${params ? `?${params}` : ''}`),
    getWorld: (id) => request(`/worlds/${id}/`),
    createWorld: (data) => request('/worlds/', { method: 'POST', body: JSON.stringify(data) }),
    getWorldEvents: (id, params = '') => request(`/worlds/${id}/events/${params ? `?${params}` : ''}`),
    getWorldCombatLogs: (id, params = '') => request(`/worlds/${id}/combat-logs/${params ? `?${params}` : ''}`),
    advanceWorld: (id) => request(`/worlds/${id}/advance/`, { method: 'POST' }),

    // Countries
    getCountries: (params = '') => request(`/countries/${params ? `?${params}` : ''}`),
    getCountry: (id) => request(`/countries/${id}/`),
    createCountry: (data) => request('/countries/', { method: 'POST', body: JSON.stringify(data) }),
    getCountrySummary: (id) => request(`/countries/${id}/summary/`),
    getCountryBuildings: (id) => request(`/countries/${id}/buildings/`),
    build: (id, kind) => request(`/countries/${id}/build/`, { method: 'POST', body: JSON.stringify({ kind }) }),
    getCountryUnits: (id) => request(`/countries/${id}/units/`),
    recruit: (id, unit_type, quantity) => request(`/countries/${id}/recruit/`, { method: 'POST', body: JSON.stringify({ unit_type, quantity }) }),
    setTax: (id, rate) => request(`/countries/${id}/tax/?rate=${rate}`, { method: 'POST' }),
    attack: (id, target_id, domain) => request(`/countries/${id}/attack/`, { method: 'POST', body: JSON.stringify({ target_country_id: target_id, domain }) }),
    deploy: (id, province_id, unit_type, quantity) => request(`/countries/${id}/deploy/?province_id=${province_id}&unit_type=${unit_type}&quantity=${quantity}`, { method: 'POST' }),
    getCountryProvinces: (id) => request(`/countries/${id}/provinces/`),
    getCountryForces: (id) => request(`/countries/${id}/forces/`),
    getCountryMovements: (id) => request(`/countries/${id}/movements/`),
    createMovement: (id, data) => request(`/countries/${id}/movement/create/`, { method: 'POST', body: JSON.stringify(data) }),

    // Research

    // Alliance
    getAlliances: (params = '') => request(`/alliances/${params ? `?${params}` : ''}`),
    createAlliance: (id, name, description) => request(`/countries/${id}/alliances/create/`, { method: 'POST', body: JSON.stringify({ name, description }) }),
    joinAlliance: (id, allianceId) => request(`/countries/${id}/alliances/join/`, { method: 'POST', body: JSON.stringify({ alliance_id: allianceId }) }),
    leaveAlliance: (id) => request(`/countries/${id}/alliances/leave/`, { method: 'POST' }),
    disbandAlliance: (id) => request(`/countries/${id}/alliances/disband/`, { method: 'POST' }),
    getAllianceMessages: (id, allianceId) => request(`/countries/${id}/alliances/${allianceId}/messages/`),
    sendAllianceMessage: (id, allianceId, message) => request(`/countries/${id}/alliances/${allianceId}/messages/`, { method: 'POST', body: JSON.stringify({ message }) }),

    // Diplomacy
    getDiplomaticRelations: (id) => request(`/countries/${id}/diplomacy/`),
    proposeRelation: (id, targetId, type) => request(`/countries/${id}/diplomacy/propose/`, { method: 'POST', body: JSON.stringify({ target_country_id: targetId, relation_type: type }) }),
    respondRelation: (id, relationId, accept) => request(`/countries/${id}/diplomacy/${relationId}/?accept=${accept}`, { method: 'PUT' }),
    removeRelation: (id, relationId) => request(`/countries/${id}/diplomacy/${relationId}/`, { method: 'DELETE' }),

    // ── Diplomatic Chamber ──
    // One call fills the whole chamber: partners, both feeds, open counts.
    getChamber: (id) => request(`/countries/${id}/diplomacy/chamber/`),
    getChamberDocuments: (id, kind) => request(`/countries/${id}/diplomacy/documents/?kind=${kind}`),
    sendNegotiation: (id, { recipientId, subject, body, terms, location }) => request(`/countries/${id}/diplomacy/negotiations/`, {
      method: 'POST',
      body: JSON.stringify({ recipient_id: recipientId, subject, body, terms, location }),
    }),
    sendStatement: (id, { subject, body, recipientId, isPublic, location }) => request(`/countries/${id}/diplomacy/statements/`, {
      method: 'POST',
      body: JSON.stringify({ subject, body, recipient_id: recipientId, is_public: isPublic, location }),
    }),
    getDocument: (id, documentId) => request(`/diplomacy/documents/${documentId}/`),
    respondToDocument: (id, documentId, { accept, responseBody }) => request(`/diplomacy/documents/${documentId}/`, {
      method: 'POST',
      body: JSON.stringify({ action: 'respond', accept, response_body: responseBody }),
    }),
    withdrawDocument: (id, documentId) => request(`/diplomacy/documents/${documentId}/`, {
      method: 'POST',
      body: JSON.stringify({ action: 'withdraw' }),
    }),

    // Letters / Declarations
    sendLetter: (countryId, data) => request(`/countries/${countryId}/letters/`, { method: 'POST', body: JSON.stringify(data) }),
    getLetters: (worldId) => request(`/worlds/${worldId}/letters/`),

    // Unrest
    getUnrest: (id) => request(`/countries/${id}/unrest/`),
    suppressUnrest: (id, unrestId) => request(`/countries/${id}/unrest/suppress/${unrestId}/`, { method: 'POST' }),

    // Global Events
    getGlobalEvents: (worldId) => request(`/worlds/${worldId}/global-events/`),

    // Victory
    getVictoryStatus: (worldId) => request(`/worlds/${worldId}/victory/`),

    // Claim Country
    claimCountry: (id) => request(`/countries/${id}/claim/`, { method: 'POST' }),
    releaseCountry: (id) => request(`/countries/${id}/release/`, { method: 'POST' }),

    // Health
    health: () => fetch('/api/healthz/').then(r => r.json()),

    // ═══ Unified Infrastructure ═══
    getInfraCatalog: (params = '') => request(`/infra-catalog/${params ? `?${params}` : ''}`),
    getCountryInfra: (id) => request(`/countries/${id}/infra/`),
    buildInfra: (id, kind) => request(`/countries/${id}/infra/build/`, { method: "POST", body: JSON.stringify({ kind }) }),
    upgradeInfra: (id, infraId) => request(`/countries/${id}/infra/${infraId}/upgrade/`, { method: 'POST' }),

    // ═══ Military Equipment ═══
    getCountryInventory: (id) => request(`/countries/${id}/inventory/`),
    buyEquipment: (countryId, equipmentId) => request(`/countries/${countryId}/inventory/buy/`, { method: 'POST', body: JSON.stringify({ equipment_id: equipmentId }) }),
    getEquipmentCatalog: () => request(`/equipment-catalog/`),
    collectOfflineIncome: (countryId) => request(`/countries/${countryId}/collect-income/`, { method: 'POST' }),

    // ═══ War System ═══
    getWorldMap: (worldId, params = '') => request(`/worlds/${worldId}/map/${params ? `?${params}` : ''}`),
    getWarOverview: (countryId) => request(`/countries/${countryId}/war-overview/`),
    getEnemyProvinces: (countryId, enemyId) => request(`/countries/${countryId}/enemy-provinces/${enemyId}/`),
    provinceAttack: (countryId, data) => request(`/countries/${countryId}/province-attack/`, { method: 'POST', body: JSON.stringify(data) }),

    // ═══ Operational / strategic layer (owner-only) ═══
    getStrategy: (countryId) => request(`/countries/${countryId}/strategy/`),
    getStrategySummary: (countryId) => request(`/countries/${countryId}/strategy/summary/`),

    // ═══ Overlay actions (map-first gameplay) ═══
    getCountryPowerPlants: (id) => request(`/countries/${id}/power-plants/`),
    createPowerPlant: (id, data) => request(`/countries/${id}/power-plants/create/`, { method: 'POST', body: JSON.stringify(data) }),
    getCountryMines: (id) => request(`/countries/${id}/mines/`),
    createMine: (id, data) => request(`/countries/${id}/mines/create/`, { method: 'POST', body: JSON.stringify(data) }),
    upgradeMine: (id, mineId) => request(`/countries/${id}/mines/${mineId}/upgrade/`, { method: 'POST' }),
    getCountryDefenseFactories: (id) => request(`/countries/${id}/defense-factories/`),
    createDefenseFactory: (id, data) => request(`/countries/${id}/defense-factories/create/`, { method: 'POST', body: JSON.stringify(data) }),
    upgradeDefenseFactory: (id, factoryId) => request(`/countries/${id}/defense-factories/${factoryId}/upgrade/`, { method: 'POST' }),
    getCountryTradeRoutes: (id) => request(`/countries/${id}/trade-routes/`),
    createTradeRoute: (id, data) => request(`/countries/${id}/trade-routes/create/`, { method: 'POST', body: JSON.stringify(data) }),
    getSpyOperations: (id) => request(`/countries/${id}/spy/`),
    getShop: (id) => request(`/countries/${id}/shop/`),
    deployUnits: (id, provinceId, unitType, quantity) => request(`/countries/${id}/deploy/?province_id=${provinceId}&unit_type=${unitType}&quantity=${quantity}`, { method: 'POST' }),
    buildInfra: (id, kind) => request(`/countries/${id}/infra/build/`, { method: 'POST', body: JSON.stringify({ kind, infra_type: kind }) }),
    upgradeInfra: (id, infraId) => request(`/countries/${id}/infra/${infraId}/upgrade/`, { method: 'POST' }),
    setTax: (id, rate) => request(`/countries/${id}/tax/?rate=${rate}`, { method: 'POST' }),

    // ═══ Battle System ═══
    getCommanders: (countryId) => request(`/countries/${countryId}/commanders/`),
    createCommander: (countryId, data) => request(`/countries/${countryId}/commanders/`, { method: 'POST', body: JSON.stringify(data) }),
    startBattle: (data) => request(`/battles/`, { method: 'POST', body: JSON.stringify(data) }),
    listBattles: (params = '') => request(`/battles/${params ? `?${params}` : ''}`),
    getBattle: (id) => request(`/battles/${id}/`),
    getBattleEvents: (id, params = '') => request(`/battles/${id}/events${params ? `?${params}` : ''}`),
    getBattleReport: (id) => request(`/battles/${id}/report`),
    deployUnit: (id, data) => request(`/battles/${id}/deploy`, { method: 'POST', body: JSON.stringify(data) }),
    undeployUnit: (id, data) => request(`/battles/${id}/undeploy`, { method: 'POST', body: JSON.stringify(data) }),
    assignCommander: (id, data) => request(`/battles/${id}/assign-commander`, { method: 'POST', body: JSON.stringify(data) }),
    setTactic: (id, data) => request(`/battles/${id}/command`, { method: 'POST', body: JSON.stringify(data) }),
    advanceBattle: (id) => request(`/battles/${id}/advance/`, { method: 'POST' }),
    retreatBattle: (id, data) => request(`/battles/${id}/retreat`, { method: 'POST', body: JSON.stringify(data) }),
    cancelBattle: (id) => request(`/battles/${id}/cancel`, { method: 'POST' }),

    // ═══ Market ═══
    getOffers: (params = '') => request(`/offers/${params ? `?${params}` : ''}`),
    createOffer: (countryId, data) => request(`/countries/${countryId}/market/create/`, { method: 'POST', body: JSON.stringify(data) }),
    buyOffer: (countryId, offerId, quantity) => request(`/countries/${countryId}/market/buy/${offerId}/`, { method: 'POST', body: JSON.stringify({ quantity }) }),
    cancelOffer: (countryId, offerId) => request(`/countries/${countryId}/market/cancel/${offerId}/`, { method: 'DELETE' }),
}

// WebSocket connection manager
let wsConnection = null
let wsReconnectTimer = null
const wsListeners = new Set()

export function connectWebSocket(worldId) {
    if (wsConnection) {
        wsConnection.close()
    }
    const protocol = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const url = `${protocol}//${window.location.host}/ws/${worldId}`
    wsConnection = new WebSocket(url)
    wsConnection.onmessage = (event) => {
        try {
            const data = JSON.parse(event.data)
            wsListeners.forEach(fn => fn(data))
        } catch (e) {}
    }
    wsConnection.onclose = () => {
        wsReconnectTimer = setTimeout(() => connectWebSocket(worldId), 5000)
    }
}

export function disconnectWebSocket() {
    if (wsReconnectTimer) clearTimeout(wsReconnectTimer)
    if (wsConnection) wsConnection.close()
    wsConnection = null
}

export function onWsMessage(fn) {
    wsListeners.add(fn)
    return () => wsListeners.delete(fn)
}
