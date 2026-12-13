/**
 * Composing on the table.
 *
 * Both composing functions work the same way and in the same place: the
 * first step is a choice, and the chosen item *moves into the table*
 * rather than revealing a form somewhere else. From there the document is
 * written directly on the sheet, so what you are signing and where it
 * ends up are the same object on screen.
 */
import React, { useEffect, useMemo, useState } from 'react'
import { AnimatePresence, motion } from 'framer-motion'
import NationFlag from './NationFlag'
import { RELATION_LABEL } from './chamberUtils'

const SUBJECT_LIMIT = 200
const BODY_LIMIT = 4000

function Field({ label, children, hint }) {
  return (
    <div className="dch-field">
      <div className="dch-label">{label}</div>
      {children}
      {hint}
    </div>
  )
}

function TermsEditor({ terms, onChange }) {
  const update = (i, key, value) => {
    const next = terms.map((t, idx) => (idx === i ? { ...t, [key]: value } : t))
    onChange(next)
  }
  const remove = (i) => onChange(terms.filter((_, idx) => idx !== i))
  const add = () => onChange([...terms, { label: '', detail: '' }])

  if (!terms.length) {
    return (
      <button type="button" className="dch-btn dch-btn-ghost" onClick={add}>
        + Add a proposed term
      </button>
    )
  }

  return (
    <div className="dch-terms-edit">
      {terms.map((term, i) => (
        <div className="dch-term-edit-row" key={i}>
          <input
            className="dch-input"
            style={{ flex: '0 0 34%' }}
            placeholder="Clause"
            value={term.label || ''}
            maxLength={80}
            onChange={(e) => update(i, 'label', e.target.value)}
            aria-label={`Term ${i + 1} clause`}
          />
          <input
            className="dch-input"
            placeholder="Detail"
            value={term.detail || ''}
            maxLength={200}
            onChange={(e) => update(i, 'detail', e.target.value)}
            aria-label={`Term ${i + 1} detail`}
          />
          <button
            type="button"
            className="dch-term-x"
            onClick={() => remove(i)}
            aria-label={`Remove term ${i + 1}`}
          >
            ×
          </button>
        </div>
      ))}
      <button type="button" className="dch-btn dch-btn-ghost" onClick={add} style={{ alignSelf: 'flex-start' }}>
        + Add a proposed term
      </button>
    </div>
  )
}

/* ══════════════════════════════════════════════════════════════════════════
   Negotiation — choose a nation and an instrument, then write it.
   ══════════════════════════════════════════════════════════════════════════ */

export function NegotiationComposer({ partners, presets, partner, onPickPartner, onDraft, onCancel, busy }) {
  const [preset, setPreset] = useState(null)
  const [subject, setSubject] = useState('')
  const [body, setBody] = useState('')
  const [terms, setTerms] = useState([])

  // Picking an instrument lifts a draft onto the table. The starter text
  // is the instrument's own preamble, which the player then rewrites —
  // nothing is pre-signed for them.
  const choosePreset = (p) => {
    setPreset(p)
    setSubject(p.title)
    setBody(p.preamble)
    setTerms(p.terms.map((t) => ({ ...t })))
    onDraft({ subject: p.title, body: p.preamble, terms: p.terms })
  }

  const pushDraft = (patch) => {
    onDraft({
      subject: patch.subject ?? subject,
      body: patch.body ?? body,
      terms: patch.terms ?? terms,
    })
  }

  const reset = () => {
    setPreset(null)
    setSubject('')
    setBody('')
    setTerms([])
    onDraft(null)
  }

  // Draft state lives here; the parent only receives a snapshot, so a
  // cancel genuinely discards it rather than leaving a ghost draft.
  useEffect(() => () => onDraft(null), []) // eslint-disable-line react-hooks/exhaustive-deps

  const valid = partner && subject.trim() && body.trim()

  if (!preset) {
    return (
      <motion.div
        className="dch-compose"
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -12 }}
        transition={{ duration: 0.34, ease: [0.22, 1, 0.36, 1] }}
      >
        <div>
          <div className="dch-label" style={{ marginBottom: 10 }}>Select an Instrument</div>
          <div className="dch-presets">
            {presets.map((p) => (
              <button
                type="button"
                key={p.key}
                className="dch-preset"
                disabled={!partner}
                onClick={() => choosePreset(p)}
              >
                <div className="dch-preset-title">{p.title}</div>
                <div className="dch-preset-sub">{p.preamble}</div>
              </button>
            ))}
          </div>
        </div>
        <div className="dch-foot-note">
          {partner
            ? 'Choose an instrument. It will be laid out on the table for you to write and sign.'
            : 'Select a nation in the panel on the right to open negotiations with them.'}
        </div>
      </motion.div>
    )
  }

  return (
    <motion.div
      className="dch-compose"
      initial={{ opacity: 0, scale: 0.97, y: 22 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.98, y: -10 }}
      transition={{ type: 'spring', stiffness: 150, damping: 20 }}
    >
      <div className="dch-vs">
        <NationFlag country={null} size="md" />
        <div className="dch-vs-line" />
        <div className="dch-vs-mark">NEGOTIATE WITH</div>
        <div className="dch-vs-line" />
        <div style={{ display: 'flex', alignItems: 'center', gap: 9 }}>
          <NationFlag country={partner} size="md" />
          <strong style={{ fontSize: 13, color: 'var(--gold-300)' }}>{partner.name}</strong>
        </div>
      </div>

      <Field
        label="Subject"
        hint={(
          <div className="dch-counter">
            {subject.length} / {SUBJECT_LIMIT}
          </div>
        )}
      >
        <input
          className="dch-input"
          value={subject}
          maxLength={SUBJECT_LIMIT}
          placeholder="Subject of the negotiation"
          onChange={(e) => { setSubject(e.target.value); pushDraft({ subject: e.target.value }) }}
        />
      </Field>

      <Field
        label="Text"
        hint={(
          <div className={`dch-counter${body.length >= BODY_LIMIT ? ' dch-counter--over' : ''}`}>
            {body.length} / {BODY_LIMIT}
          </div>
        )}
      >
        <textarea
          className="dch-textarea"
          value={body}
          maxLength={BODY_LIMIT}
          placeholder="Set out the terms of your proposal in full."
          onChange={(e) => { setBody(e.target.value); pushDraft({ body: e.target.value }) }}
        />
      </Field>

      <Field label="Proposed Terms">
        <TermsEditor terms={terms} onChange={(t) => { setTerms(t); pushDraft({ terms: t }) }} />
      </Field>

      <div className="dch-table-foot" style={{ padding: '4px 0 0', border: 'none', background: 'none' }}>
        <button type="button" className="dch-btn dch-btn-ghost" onClick={reset}>
          Choose another instrument
        </button>
        <div className="dch-spacer" />
        <button
          type="button"
          className="dch-btn dch-btn-gold"
          disabled={!valid || busy}
          onClick={() => onDraft({ subject, body, terms, final: true, partner })}
        >
          {busy ? 'Sealing…' : 'Place on the table'}
        </button>
      </div>
    </motion.div>
  )
}

/* ══════════════════════════════════════════════════════════════════════════
   Official statement — choose a form, choose an audience, write it.
   ══════════════════════════════════════════════════════════════════════════ */

export function StatementComposer({ types, partners, partner, onPickPartner, onDraft, onCancel, busy }) {
  const [type, setType] = useState(null)
  const [audience, setAudience] = useState('broadcast')
  const [subject, setSubject] = useState('')
  const [body, setBody] = useState('')

  useEffect(() => () => onDraft(null), []) // eslint-disable-line react-hooks/exhaustive-deps

  // Directing a statement at a nation implies choosing one; going back to
  // broadcast drops the partner so a directed statement can never be sent
  // to the world by accident.
  useEffect(() => {
    if (audience === 'broadcast') onPickPartner(null)
  }, [audience]) // eslint-disable-line react-hooks/exhaustive-deps

  const chooseType = (t) => {
    setType(t)
    setSubject(t.title)
    setBody(t.preamble)
    onDraft({ subject: t.title, body: t.preamble })
  }

  const reset = () => {
    setType(null)
    setSubject('')
    setBody('')
    onDraft(null)
  }

  const pushDraft = (patch) => onDraft({
    subject: patch.subject ?? subject,
    body: patch.body ?? body,
  })

  if (!type) {
    return (
      <motion.div
        className="dch-compose"
        initial={{ opacity: 0, y: 16 }}
        animate={{ opacity: 1, y: 0 }}
        exit={{ opacity: 0, y: -12 }}
        transition={{ duration: 0.34, ease: [0.22, 1, 0.36, 1] }}
      >
        <div>
          <div className="dch-label" style={{ marginBottom: 10 }}>Select a Form of Statement</div>
          <div className="dch-presets">
            {types.map((t) => (
              <button type="button" key={t.key} className="dch-preset" onClick={() => chooseType(t)}>
                <div className="dch-preset-title">{t.title}</div>
                <div className="dch-preset-sub">{t.preamble}</div>
              </button>
            ))}
          </div>
        </div>
        <div className="dch-foot-note">
          A statement is a declaration. It is not answerable by the recipient,
          and it enters the world's public record.
        </div>
      </motion.div>
    )
  }

  const valid = subject.trim() && body.trim() && (audience === 'broadcast' || partner)

  return (
    <motion.div
      className="dch-compose"
      initial={{ opacity: 0, scale: 0.97, y: 22 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      exit={{ opacity: 0, scale: 0.98, y: -10 }}
      transition={{ type: 'spring', stiffness: 150, damping: 20 }}
    >
      <Field label="Audience">
        <div className="dch-audience">
          <button
            type="button"
            className={`dch-audience-opt${audience === 'broadcast' ? ' dch-audience-opt--active' : ''}`}
            onClick={() => setAudience('broadcast')}
          >
            <div className="dch-audience-title">To the World</div>
            <div className="dch-audience-sub">Published to every nation in the world.</div>
          </button>
          <button
            type="button"
            className={`dch-audience-opt${audience === 'directed' ? ' dch-audience-opt--active' : ''}`}
            onClick={() => setAudience('directed')}
          >
            <div className="dch-audience-title">To One Nation</div>
            <div className="dch-audience-sub">Private between the two of you.</div>
          </button>
        </div>
      </Field>

      {audience === 'directed' && (
        <Field label="Addressed To">
          <select
            className="dch-select"
            value={partner ? partner.id : ''}
            onChange={(e) => {
              const found = partners.find((p) => String(p.id) === e.target.value)
              onPickPartner(found || null)
            }}
          >
            <option value="">Select a nation…</option>
            {partners.map((p) => (
              <option key={p.id} value={p.id}>
                {p.name}{p.at_war ? ' — at war' : ''}
              </option>
            ))}
          </select>
        </Field>
      )}

      <Field
        label="Headline"
        hint={<div className="dch-counter">{subject.length} / {SUBJECT_LIMIT}</div>}
      >
        <input
          className="dch-input"
          value={subject}
          maxLength={SUBJECT_LIMIT}
          placeholder="Headline of the statement"
          onChange={(e) => { setSubject(e.target.value); pushDraft({ subject: e.target.value }) }}
        />
      </Field>

      <Field
        label="Text"
        hint={(
          <div className={`dch-counter${body.length >= BODY_LIMIT ? ' dch-counter--over' : ''}`}>
            {body.length} / {BODY_LIMIT}
          </div>
        )}
      >
        <textarea
          className="dch-textarea"
          value={body}
          maxLength={BODY_LIMIT}
          placeholder="Write the statement."
          onChange={(e) => { setBody(e.target.value); pushDraft({ body: e.target.value }) }}
        />
      </Field>

      <div className="dch-table-foot" style={{ padding: '4px 0 0', border: 'none', background: 'none' }}>
        <button type="button" className="dch-btn dch-btn-ghost" onClick={reset}>
          Choose another form
        </button>
        <div className="dch-spacer" />
        <button
          type="button"
          className="dch-btn dch-btn-gold"
          disabled={!valid || busy}
          onClick={() => onDraft({ subject, body, final: true, partner, audience })}
        >
          {busy ? 'Publishing…' : audience === 'broadcast' ? 'Publish to the world' : 'Send to the nation'}
        </button>
      </div>
    </motion.div>
  )
}
