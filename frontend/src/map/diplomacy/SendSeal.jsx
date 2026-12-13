/**
 * The moment a document leaves the table.
 *
 * Sending is the one irreversible-feeling action in the chamber, so it
 * gets the only moment of theatre: the table dims, a seal presses, a
 * highlight sweeps across it, and the words confirm what was sent and to
 * whom. No particles, no confetti — a wax seal and a sweep.
 */
import React from 'react'
import { motion } from 'framer-motion'

/* The seal presses down and settles. */
const PRESS = {
  initial: { scale: 1.7, opacity: 0, rotate: -14 },
  animate: { scale: 1, opacity: 1, rotate: 0 },
  transition: { type: 'spring', stiffness: 260, damping: 15, mass: 0.8 },
}

export default function SendSeal({ kind, subject, partnerName, isPublic, onDone }) {
  const isBroadcast = isPublic || !partnerName

  return (
    <motion.div
      className="dch-seal-backdrop"
      initial={{ opacity: 0 }}
      animate={{ opacity: 1 }}
      exit={{ opacity: 0 }}
      transition={{ duration: 0.26 }}
      onClick={onDone}
    >
      <motion.div
        className="dch-seal-card"
        onClick={(e) => e.stopPropagation()}
        initial={{ opacity: 0, scale: 0.9, y: 26 }}
        animate={{ opacity: 1, scale: 1, y: 0 }}
        exit={{ opacity: 0, scale: 0.95, y: 12 }}
        transition={{ type: 'spring', stiffness: 190, damping: 20 }}
        role="status"
        aria-live="polite"
      >
        <motion.div
          className="dch-seal-sweep"
          animate={{ left: ['-120%', '160%'] }}
          transition={{ duration: 1.05, ease: 'easeInOut', delay: 0.32 }}
        />

        <motion.div className="dch-seal-ring" variants={PRESS} initial="initial" animate="animate">
          <motion.svg
            width="34"
            height="34"
            viewBox="0 0 24 24"
            fill="none"
            stroke="var(--gold-400)"
            strokeWidth="1.6"
            strokeLinecap="round"
            strokeLinejoin="round"
            initial={{ pathLength: 0, opacity: 0 }}
            animate={{ pathLength: 1, opacity: 1 }}
            transition={{ delay: 0.42, duration: 0.5, ease: 'easeOut' }}
          >
            <motion.path
              d="M4 12.5 L9.5 18 L20 6.5"
              initial={{ pathLength: 0 }}
              animate={{ pathLength: 1 }}
              transition={{ delay: 0.44, duration: 0.46, ease: 'easeOut' }}
            />
          </motion.svg>
        </motion.div>

        <motion.h3
          className="dch-seal-title"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.34, duration: 0.36 }}
        >
          {kind === 'negotiation' ? 'Negotiation Opened' : 'Statement Published'}
        </motion.h3>

        <motion.div
          className="dch-seal-sub"
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.44, duration: 0.36 }}
        >
          <div style={{ marginBottom: 8 }}>“{subject}”</div>
          <div>
            {kind === 'negotiation' && <>Lodged with <b>{partnerName}</b> and awaiting their answer.</>}
            {kind === 'statement' && isBroadcast && (
              <>Entered the public record of <b>every nation</b>.</>
            )}
            {kind === 'statement' && !isBroadcast && (
              <>Delivered privately to <b>{partnerName}</b>.</>
            )}
          </div>
        </motion.div>

        <motion.button
          type="button"
          className="dch-btn dch-btn-gold"
          style={{ marginTop: 22 }}
          onClick={onDone}
          initial={{ opacity: 0, y: 10 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.56, duration: 0.34 }}
          autoFocus
        >
          Return to the table
        </motion.button>
      </motion.div>
    </motion.div>
  )
}
