/**
 * The document as it lies on the table: a real sheet of paper.
 *
 * The opening animation is a single transform origin at the top edge —
 * the sheet unfolds down and settles, the way a folder is opened. It is
 * deliberately one motion with a small settle, not a flourish: the
 * restraint is what makes it read as expensive.
 */
import React from 'react'
import { motion } from 'framer-motion'
import NationFlag from './NationFlag'
import { KIND_LABEL, STATUS_LABEL, formatDateTime, shortAgo } from './chamberUtils'

/* Unfold: scaleY from just under half, with the top edge pinned. */
const UNFOLD = {
  initial: { opacity: 0, scaleY: 0.62, y: -14, rotateX: -7 },
  animate: { opacity: 1, scaleY: 1, y: 0, rotateX: 0 },
  exit: { opacity: 0, scaleY: 0.7, y: -8, rotateX: 5 },
  transition: { type: 'spring', stiffness: 130, damping: 19, mass: 0.9 },
}

function TermRow({ term }) {
  return (
    <div className="dch-paper-term">
      <div className="dch-paper-term-label">{term.label || '—'}</div>
      <div className="dch-paper-term-detail">{term.detail || '—'}</div>
    </div>
  )
}

export default function DocumentSheet({ document: doc, layoutId }) {
  if (!doc) return null

  const isNegotiation = doc.kind === 'negotiation'
  const terms = Array.isArray(doc.terms) ? doc.terms : []
  const showStamp = doc.status !== 'open' || isNegotiation

  return (
    <motion.div
      className="dch-paper-wrap"
      layoutId={layoutId}
      variants={UNFOLD}
      initial="initial"
      animate="animate"
      exit="exit"
    >
      <div className="dch-paper">
        {showStamp && (
          <motion.div
            className={`dch-paper-stamp dch-paper-stamp--${doc.status}`}
            initial={{ opacity: 0, scale: 1.9, rotate: -32 }}
            animate={{ opacity: 0.78, scale: 1, rotate: -11 }}
            transition={{ delay: 0.34, type: 'spring', stiffness: 150, damping: 13 }}
          >
            {STATUS_LABEL[doc.status] || doc.status}
          </motion.div>
        )}

        <div className="dch-paper-head">
          <div className="dch-paper-emblem">
            {isNegotiation ? 'Instrument of Negotiation' : 'Official Statement'}
          </div>
          <h2 className="dch-paper-subject">{doc.subject}</h2>
          <div className="dch-paper-sub">
            {KIND_LABEL[doc.kind]}
            {doc.location ? ` · ${doc.location}` : ''}
            {' · '}
            {formatDateTime(doc.created_at)}
          </div>
        </div>

        <div className="dch-paper-party">
          <NationFlag country={doc.sender} size="md" />
          <div className="dch-paper-party-info">
            <div className="dch-paper-party-name">{doc.sender.name}</div>
            <div className="dch-paper-party-role">Issuing Authority</div>
          </div>
          <div className="dch-paper-party-vs">TO</div>
          {doc.recipient ? (
            <>
              <div className="dch-paper-party-info" style={{ textAlign: 'right' }}>
                <div className="dch-paper-party-name">{doc.recipient.name}</div>
                <div className="dch-paper-party-role">Addressed Nation</div>
              </div>
              <NationFlag country={doc.recipient} size="md" />
            </>
          ) : (
            <div className="dch-paper-party-info" style={{ textAlign: 'right' }}>
              <div className="dch-paper-party-name">The World</div>
              <div className="dch-paper-party-role">Broadcast</div>
            </div>
          )}
        </div>

        {doc.is_public && (
          <div
            className="dch-paper-emblem"
            style={{ textAlign: 'center', marginTop: -10, marginBottom: 16 }}
          >
            ◆ Public Record ◆
          </div>
        )}

        <p className="dch-paper-body">{doc.body}</p>

        {terms.length > 0 && (
          <div className="dch-paper-terms">
            <div className="dch-paper-terms-title">Proposed Terms</div>
            {terms.map((t, i) => (
              <TermRow key={`${t.label}-${i}`} term={t} />
            ))}
          </div>
        )}

        {doc.response_body && (
          <div className="dch-paper-response">
            <div className="dch-paper-response-head">
              Answer of {doc.recipient ? doc.recipient.name : 'the recipient'}
              {doc.responded_at ? ` · ${formatDateTime(doc.responded_at)}` : ''}
            </div>
            <div className="dch-paper-response-text">{doc.response_body}</div>
          </div>
        )}

        <div className="dch-paper-sign">
          <div className="dch-paper-sign-block">
            <div className="dch-paper-sign-line" />
            <div className="dch-paper-sign-role">For the Issuing Authority</div>
            <div className="dch-paper-sign-name">
              {doc.sender.leader_name || doc.sender.name}
            </div>
          </div>
          {doc.recipient && doc.status !== 'open' && (
            <div className="dch-paper-sign-block">
              <div className="dch-paper-sign-line" />
              <div className="dch-paper-sign-role">Countersigned</div>
              <div className="dch-paper-sign-name">
                {doc.recipient.leader_name || doc.recipient.name}
              </div>
            </div>
          )}
        </div>
      </div>
    </motion.div>
  )
}
