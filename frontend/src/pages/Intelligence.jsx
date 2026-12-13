import { useState, useEffect } from 'react';
import { useTranslation } from 'react-i18next';
import { useNavigate } from 'react-router-dom';
import { api } from '../api/client';
import { fmtCompact, fmtMoney } from '../utils/format';

const IntelLevel = {
  HIGH: { label: 'HIGH', color: '#00ff88', bg: 'rgba(0,255,136,0.15)' },
  MEDIUM: { label: 'MEDIUM', color: '#ffc107', bg: 'rgba(255,193,7,0.15)' },
  LOW: { label: 'LOW', color: '#ff6b35', bg: 'rgba(255,107,53,0.15)' },
  UNKNOWN: { label: 'UNKNOWN', color: '#8b5cf6', bg: 'rgba(139,92,246,0.15)' },
};

function getIntelLevel(country, user, relations) {
  if (country.owner_id === user.id) return 'HIGH';
  const rel = relations?.find(
    (r) =>
      (r.country_a_id === country.id && r.country_b_id === user.id) ||
      (r.country_b_id === country.id && r.country_a_id === user.id)
  );
  if (rel) return 'HIGH';
  if (country.world_id) return 'MEDIUM';
  return 'UNKNOWN';
}

export default function Intelligence({ user }) {
  const { t } = useTranslation();
  const navigate = useNavigate();

  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const [myCountries, setMyCountries] = useState([]);
  const [selectedCountry, setSelectedCountry] = useState(null);
  const [allCountries, setAllCountries] = useState([]);
  const [warOverview, setWarOverview] = useState(null);
  const [worldEvents, setWorldEvents] = useState([]);
  const [diplomaticRelations, setDiplomaticRelations] = useState([]);
  const [threats, setThreats] = useState([]);

  useEffect(() => {
    if (!user?.id) return;
    loadData();
  }, [user?.id]);

  useEffect(() => {
    if (selectedCountry) {
      loadCountryIntel(selectedCountry.id);
    }
  }, [selectedCountry?.id]);

  const loadData = async () => {
    try {
      setLoading(true);
      setError(null);

      const countriesRes = await api.getCountries(`owner_id=${user.id}`);
      const my = countriesRes?.data || countriesRes || [];
      setMyCountries(Array.isArray(my) ? my : []);
      if (Array.isArray(my) && my.length > 0) {
        setSelectedCountry(my[0]);
      }

      if (Array.isArray(my) && my.length > 0 && my[0].world_id) {
        const worldCountriesRes = await api.getCountries(`world_id=${my[0].world_id}`);
        const world = worldCountriesRes?.data || worldCountriesRes || [];
        setAllCountries(Array.isArray(world) ? world : []);

        const eventsRes = await api.getWorldEvents(my[0].world_id);
        setWorldEvents(eventsRes?.data || eventsRes || []);

        const relsRes = await api.getDiplomaticRelations(my[0].id);
        setDiplomaticRelations(relsRes?.data || relsRes || []);
      }
    } catch (err) {
      console.error('Failed to load intelligence data:', err);
      setError(err.message || 'Failed to load intelligence data');
    } finally {
      setLoading(false);
    }
  };

  const loadCountryIntel = async (countryId) => {
    try {
      const warRes = await api.getWarOverview(countryId);
      setWarOverview(warRes?.data || warRes || null);

      if (warOverview?.threats) {
        setThreats(warOverview.threats);
      }
    } catch (err) {
      console.error('Failed to load country intel:', err);
    }
  };

  const getConfidenceLevel = (country) => {
    return getIntelLevel(country, user, diplomaticRelations);
  };

  const getFilteredCountries = () => {
    return allCountries.filter((c) => c.owner_id !== user.id);
  };

  const getActiveConflicts = () => {
    if (!warOverview?.active_wars) return [];
    return warOverview.active_wars;
  };

  const getMilitaryPower = () => {
    if (!warOverview?.military) return { strength: 0, rank: 'N/A' };
    return warOverview.military;
  };

  const getThreatLevel = () => {
    const activeConflicts = getActiveConflicts();
    if (activeConflicts.length >= 3) return 'CRITICAL';
    if (activeConflicts.length >= 2) return 'HIGH';
    if (activeConflicts.length >= 1) return 'MEDIUM';
    return 'LOW';
  };

  const getThreatColor = (level) => {
    switch (level) {
      case 'CRITICAL': return '#ff4444';
      case 'HIGH': return '#ff6b35';
      case 'MEDIUM': return '#ffc107';
      case 'LOW': return '#00ff88';
      default: return '#888';
    }
  };

  const renderOverview = () => {
    const threatLevel = getThreatLevel();
    const milPower = getMilitaryPower();

    return (
      <div className="nc-panel">
        <div className="nc-panel-header">
          <span className="nc-insignia">◉</span> STRATEGIC OVERVIEW
        </div>
        <div className="nc-panel-body">
          <div className="nc-row" style={{ gap: '16px', marginBottom: '20px' }}>
            <div className="nc-stat" style={{ flex: 1 }}>
              <div className="nc-stat-label">THREAT LEVEL</div>
              <div className="nc-stat-value" style={{ color: getThreatColor(threatLevel) }}>
                {threatLevel}
              </div>
            </div>
            <div className="nc-stat" style={{ flex: 1 }}>
              <div className="nc-stat-label">MILITARY POWER</div>
              <div className="nc-stat-value" style={{ color: '#00ffcc' }}>
                {fmtCompact(milPower.strength)}
              </div>
            </div>
            <div className="nc-stat" style={{ flex: 1 }}>
              <div className="nc-stat-label">ACTIVE CONFLICTS</div>
              <div className="nc-stat-value" style={{ color: '#ff6b35' }}>
                {getActiveConflicts().length}
              </div>
            </div>
            <div className="nc-stat" style={{ flex: 1 }}>
              <div className="nc-stat-label">KNOWN NATIONS</div>
              <div className="nc-stat-value" style={{ color: '#888' }}>
                {getFilteredCountries().length}
              </div>
            </div>
          </div>

          <div className="nc-divider" />

          <h3 style={{ color: '#00ffcc', margin: '16px 0 12px', fontSize: '12px', letterSpacing: '2px' }}>
            YOUR ASSETS
          </h3>
          <div className="nc-row" style={{ flexDirection: 'column', gap: '8px' }}>
            {myCountries.map((country) => (
              <div
                key={country.id}
                className="nc-stat"
                style={{
                  display: 'flex',
                  justifyContent: 'space-between',
                  alignItems: 'center',
                  padding: '10px 14px',
                  background: 'rgba(0,255,204,0.05)',
                  borderLeft: '3px solid #00ffcc',
                }}
              >
                <div>
                  <span style={{ color: '#fff', fontWeight: 600 }}>{country.name}</span>
                  <span style={{ color: '#888', marginLeft: '8px', fontSize: '12px' }}>
                    {country.government}
                  </span>
                </div>
                <div style={{ display: 'flex', gap: '12px', alignItems: 'center' }}>
                  <span className="nc-badge" style={{ background: IntelLevel.HIGH.bg, color: IntelLevel.HIGH.color }}>
                    {IntelLevel.HIGH.label}
                  </span>
                  <span style={{ color: '#ffc107', fontSize: '12px' }}>
                    {fmtMoney(country.treasury || 0)}
                  </span>
                </div>
              </div>
            ))}
          </div>

          {myCountries.length === 0 && (
            <div className="nc-empty" style={{ padding: '40px', textAlign: 'center', color: '#888' }}>
              No nations under your command. Deploy to establish intelligence operations.
            </div>
          )}
        </div>
      </div>
    );
  };

  const renderRecon = () => {
    const targets = getFilteredCountries();

    return (
      <div className="nc-panel">
        <div className="nc-panel-header">
          <span className="nc-insignia">◎</span> RECONNAISSANCE
        </div>
        <div className="nc-panel-body">
          <div style={{ marginBottom: '16px', color: '#888', fontSize: '12px' }}>
            INTELLIGENCE CONFIDENCE: <span style={{ color: '#ffc107' }}>ANALYZING {targets.length} TARGETS</span>
          </div>

          <div className="nc-scroll" style={{ maxHeight: '500px' }}>
            {targets.map((country) => {
              const level = getConfidenceLevel(country);
              const intel = IntelLevel[level];
              return (
                <div
                  key={country.id}
                  className="nc-stat"
                  style={{
                    marginBottom: '8px',
                    padding: '12px 14px',
                    background: intel.bg,
                    borderLeft: `3px solid ${intel.color}`,
                    cursor: 'pointer',
                  }}
                  onClick={() => {
                    setSelectedCountry(country);
                    setActiveTab('military');
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <div>
                      <span style={{ color: '#fff', fontWeight: 600 }}>{country.name}</span>
                      <span style={{ color: '#888', marginLeft: '8px', fontSize: '11px' }}>
                        {country.government}
                      </span>
                    </div>
                    <span className="nc-badge" style={{ background: 'rgba(0,0,0,0.3)', color: intel.color }}>
                      {intel.label}
                    </span>
                  </div>
                  <div style={{ marginTop: '8px', display: 'flex', gap: '16px', fontSize: '11px', color: '#aaa' }}>
                    <span>POP: {fmtCompact(country.population || 0)}</span>
                    <span>GDP: {fmtMoney(country.gdp || 0)}</span>
                    {level !== 'UNKNOWN' && (
                      <span>MIL: {fmtCompact(country.military_power || 0)}</span>
                    )}
                  </div>
                  {level === 'UNKNOWN' && (
                    <div style={{ marginTop: '8px', fontSize: '11px', color: '#8b5cf6', fontStyle: 'italic' }}>
                      ⚠ INSUFFICIENT DATA — ESTABLISH DIPLOMATIC CHANNELS
                    </div>
                  )}
                </div>
              );
            })}
          </div>

          {targets.length === 0 && (
            <div className="nc-empty" style={{ padding: '40px', textAlign: 'center', color: '#888' }}>
              No foreign nations detected in current theater.
            </div>
          )}
        </div>
      </div>
    );
  };

  const renderMilitaryIntel = () => {
    const milPower = getMilitaryPower();
    const activeConflicts = getActiveConflicts();

    return (
      <div className="nc-panel">
        <div className="nc-panel-header">
          <span className="nc-insignia">⚔</span> MILITARY INTELLIGENCE
        </div>
        <div className="nc-panel-body">
          {selectedCountry && (
            <div style={{ marginBottom: '20px', padding: '12px', background: 'rgba(0,255,204,0.05)' }}>
              <div style={{ color: '#00ffcc', fontSize: '11px', letterSpacing: '1px', marginBottom: '4px' }}>
                SELECTED ASSET
              </div>
              <div style={{ color: '#fff', fontSize: '16px', fontWeight: 600 }}>{selectedCountry.name}</div>
            </div>
          )}

          <div className="nc-row" style={{ gap: '12px', marginBottom: '20px' }}>
            <div className="nc-stat" style={{ flex: 1, padding: '12px', background: 'rgba(0,255,204,0.05)' }}>
              <div className="nc-stat-label">FORCE STRENGTH</div>
              <div className="nc-stat-value" style={{ color: '#00ffcc', fontSize: '18px' }}>
                {fmtCompact(milPower.strength || 0)}
              </div>
            </div>
            <div className="nc-stat" style={{ flex: 1, padding: '12px', background: 'rgba(0,255,204,0.05)' }}>
              <div className="nc-stat-label">GLOBAL RANK</div>
              <div className="nc-stat-value" style={{ color: '#ffc107', fontSize: '18px' }}>
                #{milPower.rank || 'N/A'}
              </div>
            </div>
            <div className="nc-stat" style={{ flex: 1, padding: '12px', background: 'rgba(0,255,204,0.05)' }}>
              <div className="nc-stat-label">DEFENSE BUDGET</div>
              <div className="nc-stat-value" style={{ color: '#00ff88', fontSize: '18px' }}>
                {fmtMoney(milPower.budget || 0)}
              </div>
            </div>
          </div>

          <div className="nc-divider" />

          <h3 style={{ color: '#ff6b35', margin: '16px 0 12px', fontSize: '12px', letterSpacing: '2px' }}>
            ACTIVE OPERATIONS
          </h3>
          {activeConflicts.length > 0 ? (
            <div style={{ display: 'flex', flexDirection: 'column', gap: '8px' }}>
              {activeConflicts.map((war, idx) => (
                <div
                  key={idx}
                  className="nc-stat"
                  style={{
                    padding: '12px 14px',
                    background: 'rgba(255,107,53,0.1)',
                    borderLeft: '3px solid #ff6b35',
                  }}
                >
                  <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                    <span style={{ color: '#fff', fontWeight: 600 }}>{war.name || `Operation ${idx + 1}`}</span>
                    <span
                      className="nc-badge"
                      style={{
                        background: war.status === 'active' ? 'rgba(255,68,68,0.2)' : 'rgba(136,136,136,0.2)',
                        color: war.status === 'active' ? '#ff4444' : '#888',
                      }}
                    >
                      {war.status?.toUpperCase() || 'UNKNOWN'}
                    </span>
                  </div>
                  <div style={{ marginTop: '6px', fontSize: '11px', color: '#aaa' }}>
                    {war.attacker && <span>Attacker: {war.attacker} </span>}
                    {war.defender && <span>• Defender: {war.defender}</span>}
                  </div>
                </div>
              ))}
            </div>
          ) : (
            <div style={{ padding: '20px', textAlign: 'center', color: '#888', fontSize: '12px' }}>
              NO ACTIVE MILITARY OPERATIONS DETECTED
            </div>
          )}

          {warOverview?.fronts && (
            <>
              <div className="nc-divider" />
              <h3 style={{ color: '#00ffcc', margin: '16px 0 12px', fontSize: '12px', letterSpacing: '2px' }}>
                FRONT LINES
              </h3>
              <div className="nc-row" style={{ flexDirection: 'column', gap: '6px' }}>
                {warOverview.fronts.map((front, idx) => (
                  <div
                    key={idx}
                    className="nc-stat"
                    style={{ padding: '10px 14px', background: 'rgba(0,0,0,0.2)' }}
                  >
                    <span style={{ color: '#00ffcc' }}>{front.name}</span>
                    <span style={{ color: '#aaa', marginLeft: '12px' }}>{front.status}</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>
    );
  };

  const renderDiplomaticIntel = () => {
    return (
      <div className="nc-panel">
        <div className="nc-panel-header">
          <span className="nc-insignia">🤝</span> DIPLOMATIC INTELLIGENCE
        </div>
        <div className="nc-panel-body">
          <div className="nc-row" style={{ gap: '12px', marginBottom: '20px' }}>
            <div className="nc-stat" style={{ flex: 1, padding: '12px', background: 'rgba(0,255,136,0.05)' }}>
              <div className="nc-stat-label">ALLIES</div>
              <div className="nc-stat-value" style={{ color: '#00ff88', fontSize: '18px' }}>
                {diplomaticRelations.filter((r) => r.status === 'allied').length}
              </div>
            </div>
            <div className="nc-stat" style={{ flex: 1, padding: '12px', background: 'rgba(255,193,7,0.05)' }}>
              <div className="nc-stat-label">NEUTRAL</div>
              <div className="nc-stat-value" style={{ color: '#ffc107', fontSize: '18px' }}>
                {diplomaticRelations.filter((r) => r.status === 'neutral').length}
              </div>
            </div>
            <div className="nc-stat" style={{ flex: 1, padding: '12px', background: 'rgba(255,68,68,0.05)' }}>
              <div className="nc-stat-label">HOSTILE</div>
              <div className="nc-stat-value" style={{ color: '#ff4444', fontSize: '18px' }}>
                {diplomaticRelations.filter((r) => r.status === 'hostile' || r.status === 'war').length}
              </div>
            </div>
          </div>

          <div className="nc-divider" />

          <h3 style={{ color: '#00ffcc', margin: '16px 0 12px', fontSize: '12px', letterSpacing: '2px' }}>
            KNOWN RELATIONS
          </h3>
          <div className="nc-scroll" style={{ maxHeight: '400px' }}>
            {diplomaticRelations.length > 0 ? (
              diplomaticRelations.map((rel, idx) => {
                const partner = allCountries.find(
                  (c) => c.id === rel.country_a_id || c.id === rel.country_b_id
                );
                if (!partner) return null;

                const statusColor =
                  rel.status === 'allied'
                    ? '#00ff88'
                    : rel.status === 'neutral'
                    ? '#ffc107'
                    : rel.status === 'war'
                    ? '#ff4444'
                    : '#ff6b35';

                return (
                  <div
                    key={idx}
                    className="nc-stat"
                    style={{
                      marginBottom: '8px',
                      padding: '12px 14px',
                      background: `rgba(${rel.status === 'allied' ? '0,255,136' : rel.status === 'war' ? '255,68,68' : '255,193,7'},0.05)`,
                      borderLeft: `3px solid ${statusColor}`,
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                      <span style={{ color: '#fff', fontWeight: 600 }}>{partner.name}</span>
                      <span
                        className="nc-badge"
                        style={{ background: `${statusColor}22`, color: statusColor }}
                      >
                        {rel.status?.toUpperCase() || 'UNKNOWN'}
                      </span>
                    </div>
                    <div style={{ marginTop: '6px', fontSize: '11px', color: '#aaa' }}>
                      STRENGTH: {fmtCompact(rel.strength || 0)} • DURATION: {rel.duration || 'N/A'}
                    </div>
                  </div>
                );
              })
            ) : (
              <div style={{ padding: '20px', textAlign: 'center', color: '#888', fontSize: '12px' }}>
                NO DIPLOMATIC INTELLIGENCE AVAILABLE
              </div>
            )}
          </div>
        </div>
      </div>
    );
  };

  const renderEvents = () => {
    return (
      <div className="nc-panel">
        <div className="nc-panel-header">
          <span className="nc-insignia">⚡</span> WORLD EVENTS
        </div>
        <div className="nc-panel-body">
          <div style={{ marginBottom: '16px', color: '#888', fontSize: '12px' }}>
            INCOMING INTEL REPORTS: <span style={{ color: '#00ffcc' }}>{worldEvents.length}</span>
          </div>

          <div className="nc-scroll" style={{ maxHeight: '500px' }}>
            {worldEvents.length > 0 ? (
              worldEvents.map((event, idx) => {
                const severityColor =
                  event.severity === 'critical'
                    ? '#ff4444'
                    : event.severity === 'high'
                    ? '#ff6b35'
                    : event.severity === 'medium'
                    ? '#ffc107'
                    : '#00ff88';

                return (
                  <div
                    key={idx}
                    className="nc-stat"
                    style={{
                      marginBottom: '10px',
                      padding: '14px',
                      background: 'rgba(0,0,0,0.2)',
                      borderLeft: `3px solid ${severityColor}`,
                    }}
                  >
                    <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '6px' }}>
                      <span style={{ color: '#fff', fontWeight: 600, fontSize: '13px' }}>
                        {event.title || `Event ${idx + 1}`}
                      </span>
                      <span
                        className="nc-badge"
                        style={{ background: `${severityColor}22`, color: severityColor }}
                      >
                        {event.severity?.toUpperCase() || 'INFO'}
                      </span>
                    </div>
                    <div style={{ color: '#aaa', fontSize: '12px', lineHeight: '1.5' }}>
                      {event.description || 'No details available.'}
                    </div>
                    <div style={{ marginTop: '8px', display: 'flex', gap: '12px', fontSize: '11px', color: '#666' }}>
                      {event.timestamp && <span>{new Date(event.timestamp).toLocaleString()}</span>}
                      {event.region && <span>REGION: {event.region}</span>}
                      {event.type && <span>TYPE: {event.type}</span>}
                    </div>
                  </div>
                );
              })
            ) : (
              <div style={{ padding: '40px', textAlign: 'center', color: '#888', fontSize: '12px' }}>
                NO WORLD EVENTS REPORTED
              </div>
            )}
          </div>
        </div>
      </div>
    );
  };

  const renderThreats = () => {
    const threatLevel = getThreatLevel();
    const activeConflicts = getActiveConflicts();

    return (
      <div className="nc-panel">
        <div className="nc-panel-header" style={{ borderBottomColor: getThreatColor(threatLevel) }}>
          <span className="nc-insignia">⚠</span> THREAT ASSESSMENT
        </div>
        <div className="nc-panel-body">
          <div
            className="nc-stat"
            style={{
              textAlign: 'center',
              padding: '20px',
              marginBottom: '20px',
              background: `${getThreatColor(threatLevel)}15`,
              border: `1px solid ${getThreatColor(threatLevel)}40`,
            }}
          >
            <div className="nc-stat-label" style={{ marginBottom: '8px' }}>OVERALL THREAT LEVEL</div>
            <div
              className="nc-stat-value"
              style={{ color: getThreatColor(threatLevel), fontSize: '24px', fontWeight: 700 }}
            >
              {threatLevel}
            </div>
          </div>

          <h3 style={{ color: '#ff6b35', margin: '0 0 12px', fontSize: '12px', letterSpacing: '2px' }}>
            ACTIVE THREATS
          </h3>
          {threats.length > 0 ? (
            threats.map((threat, idx) => (
              <div
                key={idx}
                className="nc-stat"
                style={{
                  marginBottom: '8px',
                  padding: '12px 14px',
                  background: 'rgba(255,68,68,0.08)',
                  borderLeft: '3px solid #ff4444',
                }}
              >
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                  <span style={{ color: '#fff', fontWeight: 600 }}>{threat.name || `Threat ${idx + 1}`}</span>
                  <span
                    className="nc-badge"
                    style={{
                      background: `rgba(255,68,68,0.2)`,
                      color: '#ff4444',
                    }}
                  >
                    {threat.level?.toUpperCase() || 'ACTIVE'}
                  </span>
                </div>
                <div style={{ marginTop: '6px', fontSize: '11px', color: '#aaa' }}>
                  {threat.description || 'Intelligence pending analysis.'}
                </div>
              </div>
            ))
          ) : (
            <div style={{ padding: '20px', textAlign: 'center', color: '#888', fontSize: '12px' }}>
              NO IMMEDIATE THREATS DETECTED
            </div>
          )}

          {activeConflicts.length > 0 && (
            <>
              <div className="nc-divider" style={{ margin: '16px 0' }} />
              <h3 style={{ color: '#ff4444', margin: '0 0 12px', fontSize: '12px', letterSpacing: '2px' }}>
                CONFLICT ZONES
              </h3>
              <div className="nc-row" style={{ flexDirection: 'column', gap: '6px' }}>
                {activeConflicts.map((war, idx) => (
                  <div
                    key={idx}
                    className="nc-stat"
                    style={{ padding: '10px 14px', background: 'rgba(255,68,68,0.05)' }}
                  >
                    <span style={{ color: '#ff4444' }}>⚔ {war.name || `Zone ${idx + 1}`}</span>
                    <span style={{ color: '#aaa', marginLeft: '12px' }}>{war.status}</span>
                  </div>
                ))}
              </div>
            </>
          )}
        </div>
      </div>
    );
  };

  const renderContent = () => {
    switch (activeTab) {
      case 'overview':
        return renderOverview();
      case 'recon':
        return renderRecon();
      case 'military':
        return renderMilitaryIntel();
      case 'diplomatic':
        return renderDiplomaticIntel();
      case 'events':
        return renderEvents();
      case 'threats':
        return renderThreats();
      default:
        return renderOverview();
    }
  };

  const railItems = [
    { id: 'overview', label: 'OVERVIEW', icon: '◉' },
    { id: 'recon', label: 'RECON', icon: '◎' },
    { id: 'military', label: 'MILITARY INTEL', icon: '⚔' },
    { id: 'diplomatic', label: 'DIPLOMATIC INTEL', icon: '🤝' },
    { id: 'events', label: 'EVENTS', icon: '⚡' },
    { id: 'threats', label: 'THREATS', icon: '⚠' },
  ];

  if (loading) {
    return (
      <div className="nc-shell" style={{ background: '#0a0a0f', color: '#fff' }}>
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%' }}>
          <div style={{ textAlign: 'center' }}>
            <div style={{ color: '#00ffcc', fontSize: '24px', marginBottom: '12px', letterSpacing: '4px' }}>
              LOADING INTELLIGENCE...
            </div>
            <div style={{ color: '#888', fontSize: '12px' }}>Establishing secure channels</div>
          </div>
        </div>
      </div>
    );
  }

  if (error) {
    return (
      <div className="nc-shell" style={{ background: '#0a0a0f', color: '#fff' }}>
        <div style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', height: '100%' }}>
          <div className="nc-panel" style={{ maxWidth: '400px', width: '100%' }}>
            <div className="nc-panel-header" style={{ borderBottomColor: '#ff4444' }}>
              <span className="nc-insignia">⚠</span> INTEL FAILURE
            </div>
            <div className="nc-panel-body" style={{ textAlign: 'center', padding: '40px' }}>
              <div style={{ color: '#ff4444', fontSize: '14px', marginBottom: '16px' }}>{error}</div>
              <button
                className="nc-btn nc-btn-primary"
                onClick={loadData}
                style={{ background: '#ff4444', borderColor: '#ff4444' }}
              >
                RETRY CONNECTION
              </button>
            </div>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="nc-shell" style={{ background: '#0a0a0f', color: '#fff' }}>
      {/* TOP HUD */}
      <div
        style={{
          padding: '12px 24px',
          background: 'linear-gradient(180deg, rgba(0,255,204,0.08) 0%, transparent 100%)',
          borderBottom: '1px solid rgba(0,255,204,0.2)',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
        }}
      >
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px' }}>
          <div style={{ color: '#00ffcc', fontSize: '18px', fontWeight: 700, letterSpacing: '4px' }}>
            ◉ INTELLIGENCE COMMAND
          </div>
          <div
            style={{
              padding: '3px 10px',
              background: `${getThreatColor(getThreatLevel())}22`,
              border: `1px solid ${getThreatColor(getThreatLevel())}60`,
              borderRadius: '2px',
              color: getThreatColor(getThreatLevel()),
              fontSize: '10px',
              letterSpacing: '1px',
            }}
          >
            THREAT: {getThreatLevel()}
          </div>
        </div>
        <div style={{ display: 'flex', alignItems: 'center', gap: '16px', fontSize: '11px', color: '#888' }}>
          <span>SECURE CHANNEL</span>
          <span style={{ color: '#00ff88' }}>● ENCRYPTED</span>
          <span>{new Date().toLocaleTimeString()}</span>
        </div>
      </div>

      {/* MAIN LAYOUT */}
      <div style={{ display: 'flex', flex: 1, minHeight: 0 }}>
        {/* LEFT RAIL */}
        <div
          className="nc-rail"
          style={{
            width: '200px',
            background: 'rgba(0,0,0,0.3)',
            borderRight: '1px solid rgba(0,255,204,0.1)',
            padding: '16px 0',
            display: 'flex',
            flexDirection: 'column',
            gap: '2px',
          }}
        >
          {railItems.map((item) => (
            <button
              key={item.id}
              className="nc-btn"
              onClick={() => setActiveTab(item.id)}
              style={{
                width: '100%',
                padding: '10px 16px',
                background: activeTab === item.id ? 'rgba(0,255,204,0.1)' : 'transparent',
                border: 'none',
                borderLeft: activeTab === item.id ? '3px solid #00ffcc' : '3px solid transparent',
                color: activeTab === item.id ? '#00ffcc' : '#888',
                textAlign: 'left',
                cursor: 'pointer',
                fontSize: '12px',
                letterSpacing: '1px',
                display: 'flex',
                alignItems: 'center',
                gap: '10px',
                transition: 'all 0.2s',
              }}
            >
              <span style={{ fontSize: '14px' }}>{item.icon}</span>
              {item.label}
            </button>
          ))}
        </div>

        {/* CENTER CONTENT */}
        <div className="nc-scroll" style={{ flex: 1, padding: '20px', overflowY: 'auto' }}>
          {renderContent()}
        </div>

        {/* RIGHT THREAT ASSESSMENT */}
        <div
          style={{
            width: '260px',
            background: 'rgba(0,0,0,0.3)',
            borderLeft: '1px solid rgba(255,107,53,0.15)',
            padding: '16px',
            display: 'flex',
            flexDirection: 'column',
            gap: '16px',
          }}
        >
          <div style={{ color: '#ff6b35', fontSize: '11px', letterSpacing: '2px', fontWeight: 600 }}>
            ⚠ THREAT MATRIX
          </div>

          <div
            className="nc-stat"
            style={{
              padding: '14px',
              background: `${getThreatColor(getThreatLevel())}10`,
              border: `1px solid ${getThreatColor(getThreatLevel())}30`,
              textAlign: 'center',
            }}
          >
            <div className="nc-stat-label" style={{ fontSize: '10px', marginBottom: '6px' }}>THREAT LEVEL</div>
            <div style={{ color: getThreatColor(getThreatLevel()), fontSize: '20px', fontWeight: 700 }}>
              {getThreatLevel()}
            </div>
          </div>

          <div className="nc-divider" />

          <div style={{ color: '#888', fontSize: '11px', letterSpacing: '1px', marginBottom: '8px' }}>
            KNOWN THREATS
          </div>
          {threats.length > 0 ? (
            threats.slice(0, 5).map((threat, idx) => (
              <div
                key={idx}
                className="nc-stat"
                style={{ padding: '10px 12px', background: 'rgba(255,68,68,0.08)', borderLeft: '2px solid #ff4444' }}
              >
                <div style={{ color: '#fff', fontSize: '12px', fontWeight: 600 }}>
                  {threat.name || `Threat ${idx + 1}`}
                </div>
                <div style={{ color: '#aaa', fontSize: '10px', marginTop: '4px' }}>
                  {threat.level || 'ACTIVE'}
                </div>
              </div>
            ))
          ) : (
            <div style={{ padding: '20px', textAlign: 'center', color: '#666', fontSize: '11px' }}>
              NO THREATS DETECTED
            </div>
          )}

          <div className="nc-divider" />

          <div style={{ color: '#888', fontSize: '11px', letterSpacing: '1px', marginBottom: '8px' }}>
            RECENT ALERTS
          </div>
          <div className="nc-scroll" style={{ flex: 1, maxHeight: '200px' }}>
            {worldEvents.slice(0, 5).map((event, idx) => (
              <div
                key={idx}
                className="nc-stat"
                style={{ padding: '8px 10px', marginBottom: '6px', background: 'rgba(0,0,0,0.2)' }}
              >
                <div style={{ color: '#fff', fontSize: '11px' }}>{event.title || `Alert ${idx + 1}`}</div>
                <div style={{ color: '#666', fontSize: '10px', marginTop: '3px' }}>
                  {event.timestamp ? new Date(event.timestamp).toLocaleDateString() : 'Unknown date'}
                </div>
              </div>
            ))}
            {worldEvents.length === 0 && (
              <div style={{ textAlign: 'center', color: '#666', fontSize: '11px', padding: '16px' }}>
                NO ALERTS
              </div>
            )}
          </div>

          <div className="nc-divider" />

          <button
            className="nc-btn"
            style={{
              width: '100%',
              padding: '10px',
              background: 'rgba(255,107,53,0.1)',
              border: '1px solid rgba(255,107,53,0.3)',
              color: '#ff6b35',
              cursor: 'pointer',
              fontSize: '11px',
              letterSpacing: '1px',
            }}
            onClick={() => navigate('/intelligence/threat-report')}
          >
            FULL THREAT REPORT
          </button>
        </div>
      </div>
    </div>
  );
}
