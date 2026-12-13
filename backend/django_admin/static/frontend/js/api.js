/**
 * API Client for Empire of Nations
 * Calls FastAPI backend via REST API
 */
const API_BASE = (window.API_BASE_URL || 'http://localhost:8000') + '/api/v1';

async function apiRequest(path, options = {}) {
    const token = localStorage.getItem('eon-token');
    const headers = { 'Content-Type': 'application/json', ...options.headers };
    if (token) headers['Authorization'] = `Bearer ${token}`;
    let res;
    try {
        res = await fetch(`${API_BASE}${path}`, { ...options, headers });
    } catch (fetchErr) {
        throw new Error('Server is not running. Please start the backend server.');
    }
    if (!res.ok) {
        const err = await res.json().catch(() => ({ detail: `Request failed (${res.status})` }));
        throw new Error(err.detail || `Request failed (${res.status})`);
    }
    return res.json();
}

const api = {
    // Auth
    login: (data) => apiRequest('/auth/login/', { method: 'POST', body: JSON.stringify(data) }),
    register: (data) => apiRequest('/auth/register/', { method: 'POST', body: JSON.stringify(data) }),
    getMe: () => apiRequest('/auth/me/'),
    updateLanguage: (lang) => apiRequest(`/auth/me/language/?lang=${lang}`, { method: 'PUT' }),

    // Worlds
    getWorlds: () => apiRequest('/worlds/'),
    getWorld: (id) => apiRequest(`/worlds/${id}/`),
    createWorld: (data) => apiRequest('/worlds/', { method: 'POST', body: JSON.stringify(data) }),
    getWorldEvents: (id) => apiRequest(`/worlds/${id}/events/`),
    getWorldCombatLogs: (id) => apiRequest(`/worlds/${id}/combat-logs/`),
    advanceWorld: (id) => apiRequest(`/worlds/${id}/advance/`, { method: 'POST' }),

    // Countries
    getCountries: (worldId) => apiRequest(`/countries/${worldId ? `?world_id=${worldId}` : ''}`),
    getCountry: (id) => apiRequest(`/countries/${id}/`),
    createCountry: (data) => apiRequest('/countries/', { method: 'POST', body: JSON.stringify(data) }),
    getCountryBuildings: (id) => apiRequest(`/countries/${id}/buildings/`),
    build: (id, kind) => apiRequest(`/countries/${id}/build/`, { method: 'POST', body: JSON.stringify({ kind }) }),
    getCountryUnits: (id) => apiRequest(`/countries/${id}/units/`),
    recruit: (id, unit_type, quantity) => apiRequest(`/countries/${id}/recruit/`, { method: 'POST', body: JSON.stringify({ unit_type, quantity }) }),
    setTax: (id, rate) => apiRequest(`/countries/${id}/tax/?rate=${rate}`, { method: 'POST' }),
    attack: (id, target_id, domain) => apiRequest(`/countries/${id}/attack/`, { method: 'POST', body: JSON.stringify({ target_country_id: target_id, domain }) }),
    deploy: (id, province_id, unit_type, quantity) => apiRequest(`/countries/${id}/deploy/?province_id=${province_id}&unit_type=${unit_type}&quantity=${quantity}`, { method: 'POST' }),
    getCountryProvinces: (id) => apiRequest(`/countries/${id}/provinces/`),
    getCountryForces: (id) => apiRequest(`/countries/${id}/forces/`),
    getCountryMovements: (id) => apiRequest(`/countries/${id}/movements/`),

    // Research
    getResearch: (id) => apiRequest(`/countries/${id}/research/`),
    startResearch: (id, field) => apiRequest(`/countries/${id}/research/start/`, { method: 'POST', body: JSON.stringify({ field }) }),

    // Market
    getOffers: (worldId) => apiRequest(`/offers/${worldId ? `?world_id=${worldId}` : ''}`),
    createOffer: (id, data) => apiRequest(`/countries/${id}/market/create/`, { method: 'POST', body: JSON.stringify(data) }),
    buyOffer: (id, offerId, quantity) => apiRequest(`/countries/${id}/market/buy/${offerId}/`, { method: 'POST', body: JSON.stringify({ quantity }) }),

    // Alliance
    getAlliances: (worldId) => apiRequest(`/alliances/${worldId ? `?world_id=${worldId}` : ''}`),
    createAlliance: (id, name, description) => apiRequest(`/countries/${id}/alliances/create/`, { method: 'POST', body: JSON.stringify({ name, description }) }),
    joinAlliance: (id, allianceId) => apiRequest(`/countries/${id}/alliances/join/`, { method: 'POST', body: JSON.stringify({ alliance_id: allianceId }) }),

    // Health
    health: () => fetch(`${API_BASE.replace('/api/v1', '')}/api/healthz/`).then(r => r.json()),
};
