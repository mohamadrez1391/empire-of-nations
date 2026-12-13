/**
 * THE DIPLOMATIC CHAMBER
 *
 * A full-screen room with exactly three functions:
 *
 *   1. Negotiations  — open talks with another nation, and answer those
 *                      addressed to you.
 *   2. Statements    — issue an official declaration, to the world or to
 *                      one nation.
 *   3. Documents     — read everything you sent, received, or that is
 *                      public. This is also where answered negotiations
 *                      live, so history and reading are the same surface.
 *
 * All state comes from Django: one chamber endpoint fills the room, and
 * every write goes back to it. There is nothing here that the database
 * does not already know.
 */
import React, { useCallback, useEffect, useMemo, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import { api } from '../../api/client'
import NationFlag from './NationFlag'
import DocumentRail from './DocumentRail'
import DocumentSheet from './DocumentSheet'
import SendSeal from './SendSeal'
import { NegotiationComposer, StatementComposer } from './ComposePanel'
import { KIND_LABEL, RELATION_LABEL, STATUS_LABEL, formatDateTime } from './chamberUtils'

/* ── Motion ──────────────────────────────────────────────────────────────────
   A single easing curve for the whole room, so nothing feels like it was
   animated by a different person. */
const EASE = [0.22, 1, 0.36, 1]

/* The room opening: the frame pulls back and settles. */
const ROOM = {
  initial: { opacity: 0, scale: 1.06, filter: 'blur(14px)' },
  animate: { opacity: 1, scale: 1, filter: 'blur(0px)' },
  exit: { opacity: 0, scale: 0.985, filter: 'blur(9px)' },
  transition: { duration: 0.62, ease: EASE },
}

const COLUMN = (from) => ({
  initial: { opacity: 0, x: from * 42 },
  animate: { opacity: 1, x: 0 },
  transition: { duration: 0.58, ease: EASE, delay: 0.16 },
})

/* ── Pieces ───────────────────────────────────────────────────────────────── */

function Crest() {
  return (
    <svg className="dch-crest" viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <circle cx="20" cy="20" r="18" stroke="var(--gold-500)" strokeWidth="1.2" opacity="0.75" />
      <circle cx="20" cy="20" r="14.5" stroke="var(--gold-500)" strokeWidth="0.6" opacity="0.4" />
      {/* Two facing forms: the parties across the table. */}
      <path d="M13 25 L13 15 L17 15 L17 25" stroke="var(--gold-400)" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M27 25 L27 15 L23 15 L23 25" stroke="var(--cyan-400)" strokeWidth="1.5" strokeLinecap="round" />
      <path d="M18.5 20 L21.5 20" stroke="var(--gold-500)" strokeWidth="1.2" strokeLinecap="round" />
    </svg>
  )
}

function IdentityPanel({ country, label, side, emptyText, children }) {
  return (
    <motion.aside
      className={`dch-identity${side === 'right' ? ' dch-identity--right' : ''}${country ? ' dch-has-partner' : ''}`}
      variants={COLUMN(side === 'right' ? 1 : -1)}
      initial="initial"
      animate="animate"
    >
      <div className="dch-identity-label">{label}</div>
      {country ? (
        <>
          <motion.div
            className="dch-flag-group"
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            transition={{ type: 'spring', stiffness: 180, damping: 18, delay: 0.1 }}
          >
            <NationFlag country={country} size="lg" />
            <h3 className="dch-nation-name">{country.name}</h3>
            {country.government_type && (
              <div className="dch-nation-gov">{country.government_type}</div>
            )}
          </motion.div>
          {children}
        </>
      ) : (
        <div className="dch-identity-empty">{emptyText}</div>
      )}
    </motion.aside>
  )
}

function PartnerList({ partners, selectedId, onSelect, disabled }) {
  const [query, setQuery] = useState('')

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase()
    if (!q) return partners
    return partners.filter((p) => p.name.toLowerCase().includes(q))
  }, [partners, query])

  return (
    <>
      <div className="dch-identity-label">Nations</div>
      <input
        className="dch-input"
        style={{ fontSize: 12, padding: '7px 10px' }}
        placeholder="Search…"
        value={query}
        onChange={(e) => setQuery(e.target.value)}
        aria-label="Search nations"
      />
      <div className="dch-partners">
        {filtered.map((p) => (
          <button
            type="button"
            key={p.id}
            className={`dch-partner${selectedId === p.id ? ' dch-partner--active' : ''}`}
            onClick={() => onSelect(selectedId === p.id ? null : p)}
            disabled={disabled}
            title={p.name}
          >
            <NationFlag country={p} size="sm" />
            <div className="dch-partner-info">
              <div className="dch-partner-name">{p.name}</div>
              <div className="dch-partner-meta">
                {p.is_ai ? 'AI Nation' : 'Player Nation'}
                {p.relation && p.relation !== 'neutral' ? ` · ${RELATION_LABEL[p.relation] || p.relation}` : ''}
              </div>
            </div>
            {p.at_war && <span className="dch-partner-war">War</span>}
          </button>
        ))}
        {!filtered.length && (
          <div className="dch-rail-empty" style={{ position: 'static', padding: 20 }}>
            <div className="dch-rail-empty-sub">No nation matches that.</div>
          </div>
        )}
      </div>
    </>
  )
}

/* ── Chamber ──────────────────────────────────────────────────────────────── */

export default function DiplomaticChamber({ countryId, worldId, onClose }) {
  const [chamber, setChamber] = useState(null)
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const [tab, setTab] = useState('negotiations')
  const [activeId, setActiveId] = useState(null)
  const [partner, setPartner] = useState(null)
  const [draft, setDraft] = useState(null)
  const [answer, setAnswer] = useState('')
  const [busy, setBusy] = useState(false)
  const [sealed, setSealed] = useState(null)
  const [actionError, setActionError] = useState(null)

  const load = useCallback(async () => {
    try {
      setError(null)
      const data = await api.getChamber(countryId)
      setChamber(data)
    } catch (e) {
      setError(e.message || 'The chamber could not be opened.')
    } finally {
      setLoading(false)
    }
  }, [countryId])

  useEffect(() => { load() }, [load])

  // Escape closes the chamber, as long as nothing is mid-seal.
  useEffect(() => {
    const onKey = (e) => {
      if (e.key === 'Escape' && !sealed) onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [onClose, sealed])

  const documents = useMemo(() => {
    if (!chamber) return []
    if (tab === 'negotiations') return chamber.negotiations
    if (tab === 'statements') return chamber.statements
    return [...chamber.negotiations, ...chamber.statements].sort(
      (a, b) => new Date(b.created_at) - new Date(a.created_at),
    )
  }, [chamber, tab])

  const activeDoc = useMemo(
    () => documents.find((d) => d.id === activeId) || null,
    [documents, activeId],
  )

  // Opening a tab shows its most recent document rather than a blank table.
  const openTab = (next) => {
    setTab(next)
    setDraft(null)
    setPartner(null)
    setAnswer('')
    setActionError(null)
    const list = next === 'negotiations'
      ? chamber?.negotiations
      : next === 'statements'
        ? chamber?.statements
        : [...(chamber?.negotiations || []), ...(chamber?.statements || [])]
          .sort((a, b) => new Date(b.created_at) - new Date(a.created_at))
    setActiveId(list && list.length ? list[0].id : null)
  }

  const beginCompose = () => {
    setActiveId(null)
    setDraft(null)
    setPartner(null)
    setAnswer('')
    setActionError(null)
  }

  /* ── Writes ─────────────────────────────────────────────────────────────── */

  const send = async (kind) => {
    if (!draft) return
    setBusy(true)
    setActionError(null)
    try {
      if (kind === 'negotiation') {
        const created = await api.sendNegotiation(countryId, {
          recipientId: partner.id,
          subject: draft.subject,
          body: draft.body,
          terms: draft.terms,
          location: 'The Diplomatic Chamber',
        })
        setSealed({ kind, subject: created.subject, partnerName: partner.name })
        setTab('negotiations')
        setActiveId(created.id)
      } else {
        const isPublic = draft.audience === 'broadcast'
        const created = await api.sendStatement(countryId, {
          subject: draft.subject,
          body: draft.body,
          recipientId: isPublic ? null : partner.id,
          isPublic,
          location: 'The Diplomatic Chamber',
        })
        setSealed({
          kind,
          subject: created.subject,
          partnerName: isPublic ? null : partner.name,
          isPublic,
        })
        setTab('statements')
        setActiveId(created.id)
      }
      setDraft(null)
      setPartner(null)
      await load()
    } catch (e) {
      setActionError(e.message || 'That document could not be sent.')
    } finally {
      setBusy(false)
    }
  }

  const respond = async (accept) => {
    if (!activeDoc) return
    setBusy(true)
    setActionError(null)
    try {
      await api.respondToDocument(countryId, activeDoc.id, {
        accept,
        responseBody: answer.trim(),
      })
      setAnswer('')
      await load()
    } catch (e) {
      setActionError(e.message || 'Your answer could not be recorded.')
    } finally {
      setBusy(false)
    }
  }

  const withdraw = async () => {
    if (!activeDoc) return
    setBusy(true)
    setActionError(null)
    try {
      await api.withdrawDocument(countryId, activeDoc.id)
      await load()
    } catch (e) {
      setActionError(e.message || 'That negotiation could not be withdrawn.')
    } finally {
      setBusy(false)
    }
  }

  /* ── Render ─────────────────────────────────────────────────────────────── */

  if (loading) {
    return (
      <motion.div className="dch-root" variants={ROOM} initial="initial" animate="animate">
        <div className="dch-grain" />
        <div className="dch-center">
          <div className="dch-loading-ring" />
          <div className="dch-center-title">Opening the Chamber</div>
          <div className="dch-center-sub">The room is being prepared.</div>
        </div>
      </motion.div>
    )
  }

  if (error || !chamber) {
    return (
      <motion.div className="dch-root" variants={ROOM} initial="initial" animate="animate">
        <div className="dch-grain" />
        <div className="dch-center">
          <div className="dch-empty-icon">✦</div>
          <div className="dch-center-title">The Chamber Is Closed</div>
          <div className="dch-error">{error || 'No data.'}</div>
          <button type="button" className="dch-btn dch-btn-ghost" onClick={onClose}>
            Return to the map
          </button>
        </div>
      </motion.div>
    )
  }

  const me = chamber.country
  const isCompose = !activeDoc
  const openReceived = chamber.counts.open_received

  return (
    <motion.div className="dch-root" variants={ROOM} initial="initial" animate="animate">
      <div className="dch-grain" />

      <div className="dch-shell">
        {/* ── Header ── */}
        <motion.header
          className="dch-header"
          initial={{ opacity: 0, y: -18 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.5, ease: EASE, delay: 0.06 }}
        >
          <Crest />
          <div className="dch-title-block">
            <div className="dch-eyebrow">Chamber of Nations</div>
            <h1 className="dch-title">Diplomatic Chamber</h1>
          </div>
          <div className="dch-header-meta">
            <span>{me.name}</span>
            <span className="dch-meta-divider" />
            <span>{chamber.counts.negotiations} Negotiations</span>
            <span className="dch-meta-divider" />
            <span>{chamber.counts.statements} Statements</span>
          </div>
          <button type="button" className="dch-btn-close" onClick={onClose} aria-label="Close the chamber">
            ✕
          </button>
        </motion.header>

        {/* ── The three functions ── */}
        <nav className="dch-tabs" role="tablist">
          {[
            { key: 'negotiations', label: 'Negotiations', count: chamber.counts.negotiations },
            { key: 'statements', label: 'Official Statements', count: chamber.counts.statements },
            { key: 'documents', label: 'Documents', count: null },
          ].map((t) => (
            <button
              type="button"
              key={t.key}
              role="tab"
              aria-selected={tab === t.key}
              className={`dch-tab${tab === t.key ? ' dch-tab--active' : ''}`}
              onClick={() => openTab(t.key)}
            >
              {t.label}
              {t.count !== null && t.count > 0 && (
                <span
                  className={`dch-tab-count${t.key === 'negotiations' && openReceived ? ' dch-tab-count--alert' : ''}`}
                >
                  {t.count}
                </span>
              )}
              {tab === t.key && (
                <motion.span
                  className="dch-tab-underline"
                  layoutId="dch-tab-underline"
                  transition={{ type: 'spring', stiffness: 340, damping: 30 }}
                />
              )}
            </button>
          ))}
        </nav>

        {/* ── Room ── */}
        <div className="dch-room">
          <IdentityPanel
            country={me}
            label="Our Nation"
            side="left"
            emptyText="No nation selected."
          >
            <div className="dch-stat-row">
              <span>Influence</span>
              <span>{me.influence}</span>
            </div>
            {me.leader_name && (
              <div className="dch-stat-row">
                <span>Head of State</span>
                <span style={{ fontSize: 11 }}>{me.leader_name}</span>
              </div>
            )}
            <div className="dch-relation-tag dch-relation-tag--neutral">{me.government_type || 'Sovereign'}</div>
          </IdentityPanel>

          <main className="dch-table-wrap">
            <div className="dch-table">
              <div className="dch-table-head">
                <span className="dch-table-kind">
                  {tab === 'negotiations' && 'Negotiations'}
                  {tab === 'statements' && 'Official Statements'}
                  {tab === 'documents' && 'Diplomatic Record'}
                </span>
                {activeDoc && (
                  <>
                    <span className={`dch-table-status dch-table-status--${activeDoc.status}`}>
                      {STATUS_LABEL[activeDoc.status] || activeDoc.status}
                    </span>
                    <span className="dch-table-time">{formatDateTime(activeDoc.created_at)}</span>
                  </>
                )}
              </div>

              <div className="dch-table-body">
                {actionError && (
                  <div className="dch-error" style={{ marginBottom: 16 }}>{actionError}</div>
                )}

                <AnimatePresence mode="wait">
                  {isCompose ? (
                    <motion.div
                      key={`compose-${tab}`}
                      initial={{ opacity: 0 }}
                      animate={{ opacity: 1 }}
                      exit={{ opacity: 0 }}
                      transition={{ duration: 0.22 }}
                    >
                      {tab === 'negotiations' && (
                        <NegotiationComposer
                          partners={chamber.partners}
                          presets={chamber.presets}
                          partner={partner}
                          onPickPartner={setPartner}
                          onDraft={setDraft}
                          onCancel={beginCompose}
                          busy={busy}
                        />
                      )}
                      {tab === 'statements' && (
                        <StatementComposer
                          types={chamber.statement_types}
                          partners={chamber.partners}
                          partner={partner}
                          onPickPartner={setPartner}
                          onDraft={setDraft}
                          onCancel={beginCompose}
                          busy={busy}
                        />
                      )}
                      {tab === 'documents' && (
                        <div className="dch-center">
                          <div className="dch-empty-icon">✦</div>
                          <div className="dch-center-title">The Record</div>
                          <div className="dch-center-sub">
                            Every negotiation and statement you have sent, received, or
                            that is public — in one continuous record.
                          </div>
                        </div>
                      )}
                    </motion.div>
                  ) : (
                    <DocumentSheet
                      key={activeDoc.id}
                      document={activeDoc}
                      layoutId={`dch-doc-${activeDoc.id}`}
                    />
                  )}
                </AnimatePresence>
              </div>

              {/* Actions on the open document. */}
              <AnimatePresence>
                {!isCompose && (
                  <motion.div
                    className="dch-table-foot"
                    initial={{ opacity: 0, y: 12 }}
                    animate={{ opacity: 1, y: 0 }}
                    exit={{ opacity: 0, y: 8 }}
                    transition={{ duration: 0.26, ease: EASE, delay: 0.1 }}
                  >
                    {activeDoc.can_respond ? (
                      <>
                        <input
                          className="dch-input"
                          style={{ flex: 1, fontSize: 13 }}
                          placeholder="Your answer (optional)"
                          value={answer}
                          maxLength={4000}
                          onChange={(e) => setAnswer(e.target.value)}
                          aria-label="Your answer"
                        />
                        <button
                          type="button"
                          className="dch-btn dch-btn-accept"
                          disabled={busy}
                          onClick={() => respond(true)}
                        >
                          Accept
                        </button>
                        <button
                          type="button"
                          className="dch-btn dch-btn-decline"
                          disabled={busy}
                          onClick={() => respond(false)}
                        >
                          Decline
                        </button>
                      </>
                    ) : activeDoc.can_withdraw ? (
                      <>
                        <span className="dch-foot-note">
                          Awaiting a response from {activeDoc.recipient.name}.
                        </span>
                        <div className="dch-spacer" />
                        <button
                          type="button"
                          className="dch-btn dch-btn-ghost"
                          disabled={busy}
                          onClick={withdraw}
                        >
                          Withdraw
                        </button>
                      </>
                    ) : (
                      <>
                        <span className="dch-foot-note">
                          {activeDoc.kind === 'statement'
                            ? 'A statement is part of the permanent record.'
                            : `Closed — ${STATUS_LABEL[activeDoc.status] || activeDoc.status}.`}
                        </span>
                        <div className="dch-spacer" />
                      </>
                    )}
                  </motion.div>
                )}
              </AnimatePresence>
            </div>
          </main>

          <IdentityPanel
            country={partner}
            label="The Other Party"
            side="right"
            emptyText="Select a nation to see it across the table."
          >
            {partner && (
              <>
                <div className="dch-stat-row">
                  <span>Influence</span>
                  <span>{partner.influence}</span>
                </div>
                <div
                  className={`dch-relation-tag dch-relation-tag--${
                    partner.at_war ? 'war' : partner.relation === 'allied' || partner.relation === 'alliance' ? 'ally' : 'neutral'
                  }`}
                >
                  {partner.at_war
                    ? 'At War'
                    : RELATION_LABEL[partner.relation] || 'Neutral'}
                </div>
                <div
                  className={`dch-relation-tag dch-relation-tag--${partner.is_ai ? 'ai' : 'neutral'}`}
                >
                  {partner.is_ai ? 'AI Nation' : 'Player Nation'}
                </div>
              </>
            )}
            <PartnerList
              partners={chamber.partners}
              selectedId={partner ? partner.id : null}
              onSelect={(p) => { setPartner(p); if (p) beginCompose() }}
              disabled={busy}
            />
          </IdentityPanel>
        </div>

        {/* ── The rail ── */}
        <DocumentRail
          documents={documents}
          activeId={activeId}
          onOpen={(id) => { setActiveId(id); setDraft(null); setActionError(null) }}
          onCompose={beginCompose}
          composeLabel={
            tab === 'negotiations'
              ? 'No negotiations yet. Select a nation and open talks.'
              : tab === 'statements'
                ? 'No statements yet. Issue one to the world or to a nation.'
                : 'Nothing on the record yet.'
          }
        />
      </div>

      {/* The two writing functions, offered from the rail's empty state. */}
      {isCompose && !draft && tab !== 'documents' && (
        <motion.div
          initial={{ opacity: 0, y: 16 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.2, duration: 0.4, ease: EASE }}
          style={{
            position: 'absolute',
            zIndex: 70,
            top: 0,
            right: 26,
            display: 'flex',
            gap: 8,
          }}
        >
          <button
            type="button"
            className="dch-btn dch-btn-ghost"
            onClick={() => openTab(tab === 'negotiations' ? 'statements' : 'negotiations')}
          >
            {tab === 'negotiations' ? 'Issue a statement' : 'Open negotiations'}
          </button>
        </motion.div>
      )}

      {/* ── The seal ── */}
      <AnimatePresence>
        {sealed && (
          <SendSeal
            kind={sealed.kind}
            subject={sealed.subject}
            partnerName={sealed.partnerName}
            isPublic={sealed.isPublic}
            onDone={() => setSealed(null)}
          />
        )}
      </AnimatePresence>

      {/* Send confirmation: the composer's "place on the table" hands here. */}
      <AnimatePresence>
        {draft && draft.final && !sealed && (
          <motion.div
            className="dch-seal-backdrop"
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
          >
            <div className="dch-seal-card">
              <div className="dch-seal-title" style={{ fontSize: 17 }}>
                Place on the Table?
              </div>
              <div className="dch-seal-sub">
                {tab === 'negotiations' ? (
                  <>“{draft.subject}” will be lodged with <b>{partner.name}</b> for answer.</>
                ) : draft.audience === 'broadcast' ? (
                  <>“{draft.subject}” will be published to <b>every nation</b>.</>
                ) : (
                  <>“{draft.subject}” will be sent privately to <b>{partner.name}</b>.</>
                )}
              </div>
              <div style={{ display: 'flex', gap: 9, justifyContent: 'center', marginTop: 20 }}>
                <button
                  type="button"
                  className="dch-btn dch-btn-ghost"
                  disabled={busy}
                  onClick={() => setDraft((d) => ({ ...d, final: false }))}
                >
                  Keep editing
                </button>
                <button
                  type="button"
                  className="dch-btn dch-btn-gold"
                  disabled={busy}
                  onClick={() => send(tab === 'negotiations' ? 'negotiation' : 'statement')}
                >
                  {busy ? 'Sealing…' : 'Sign and send'}
                </button>
              </div>
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  )
}
