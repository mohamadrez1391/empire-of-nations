/**
 * The rail of documents along the bottom of the chamber.
 *
 * Cards are laid out on a shallow arc in 3D: the further a card sits from
 * the centre of the rail, the more it turns away, recedes and dims. That
 * single rule does the work of a carousel, a stack and a parallax
 * background at once, and it means the selected document is always the
 * one nearest the viewer.
 *
 * Clicking a card hands its `layoutId` to the sheet on the table, so
 * Framer animates that one card physically travelling up into the
 * document area rather than cutting to a new view.
 */
import React, { useCallback, useEffect, useRef, useState } from 'react'
import { motion, useMotionValue, useSpring, useTransform } from 'framer-motion'
import NationFlag from './NationFlag'
import { KIND_LABEL, partyLine, shortAgo } from './chamberUtils'

/** How far from centre a card starts turning away. */
const ARC_SPAN = 3.4

function Card({ doc, index, active, selected, onSelect, layoutId }) {
  // Signed distance from the centre of the rail, in card widths.
  const offset = index - active

  const clamped = Math.max(-ARC_SPAN, Math.min(ARC_SPAN, offset))

  const rotateY = useTransform(() => -clamped * 7.5)
  const scale = useTransform(() => 1 - Math.abs(clamped) * 0.045)
  const y = useTransform(() => Math.abs(clamped) * -7)
  const z = useTransform(() => -Math.abs(clamped) * 85)
  const opacity = useTransform(() => Math.max(0.16, 1 - Math.abs(clamped) * 0.2))
  const filter = useTransform(
    () => `brightness(${Math.max(0.42, 1 - Math.abs(clamped) * 0.15)}) saturate(${Math.max(0.5, 1 - Math.abs(clamped) * 0.14)})`,
  )

  const springRotate = useSpring(rotateY, { stiffness: 190, damping: 24 })
  const springScale = useSpring(scale, { stiffness: 200, damping: 25 })
  const springY = useSpring(y, { stiffness: 190, damping: 24 })
  const springZ = useSpring(z, { stiffness: 170, damping: 24 })

  const awaiting = doc.is_recipient && doc.status === 'open'

  return (
    <motion.button
      type="button"
      // The layoutId lives on the card only while it is *not* the open
      // document. Handing it to the sheet is what makes the card fly up
      // onto the table instead of the table cutting to a new document.
      layoutId={selected ? undefined : layoutId}
      className={`dch-card${active ? ' dch-card--active' : ''}${selected ? ' dch-card--selected' : ''}`}
      onClick={() => onSelect(doc.id)}
      style={{
        rotateY: springRotate,
        scale: springScale,
        y: springY,
        z: springZ,
        opacity,
        filter,
      }}
      whileHover={{ y: -6 }}
      whileTap={{ scale: 0.975 }}
      aria-label={`${KIND_LABEL[doc.kind]}: ${doc.subject}`}
    >
      {awaiting && <span className="dch-card-flag">To Answer</span>}

      <div className="dch-card-top">
        <NationFlag country={doc.sender} size="sm" />
        <span className="dch-card-kind">{doc.kind === 'negotiation' ? 'Talks' : 'Statement'}</span>
        <span className={`dch-card-status dch-card-status--${doc.status}`} />
      </div>

      <div className="dch-card-subject">{doc.subject}</div>

      <div className="dch-card-foot">
        <span className="dch-card-parties">{partyLine(doc)}</span>
        <span className="dch-card-date">{shortAgo(doc.created_at)}</span>
      </div>
    </motion.button>
  )
}

export default function DocumentRail({ documents, activeId, onOpen, onCompose, composeLabel }) {
  const trackRef = useRef(null)
  const [active, setActive] = useState(0)
  const [hovered, setHovered] = useState(null)

  const activeIndex = Math.max(
    0,
    documents.findIndex((d) => d.id === activeId),
  )
  useEffect(() => { setActive(activeIndex) }, [activeIndex])

  const step = useCallback((delta) => {
    setActive((prev) => {
      const next = prev + delta
      if (next < 0) return documents.length - 1
      if (next >= documents.length) return 0
      return next
    })
  }, [documents.length])

  // Arrow keys drive the rail when the chamber has focus.
  const onKeyDown = (e) => {
    if (e.key === 'ArrowRight') { e.preventDefault(); step(1) }
    else if (e.key === 'ArrowLeft') { e.preventDefault(); step(-1) }
  }

  useEffect(() => {
    const node = trackRef.current
    if (!node) return
    const card = node.children[active]
    if (card && card.scrollIntoView) {
      card.scrollIntoView({ behavior: 'smooth', block: 'nearest', inline: 'center' })
    }
  }, [active])

  if (!documents.length) {
    return (
      <div className="dch-carousel">
        <div className="dch-carousel-head">
          <span className="dch-carousel-title">Document Rail</span>
        </div>
        <div className="dch-rail">
          <div className="dch-rail-empty">
            <div className="dch-rail-empty-title">No Documents Yet</div>
            <div className="dch-rail-empty-sub">
              {composeLabel}
            </div>
            {onCompose && (
              <button type="button" className="dch-btn dch-btn-gold" onClick={onCompose}>
                Compose
              </button>
            )}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div
      className="dch-carousel"
      tabIndex={0}
      onKeyDown={onKeyDown}
      onMouseLeave={() => setHovered(null)}
    >
      <div className="dch-carousel-head">
        <span className="dch-carousel-title">Document Rail</span>
        <span className="dch-carousel-hint">
          {hovered !== null ? KIND_LABEL[documents[hovered]?.kind] : '← → to browse'}
        </span>
        <div className="dch-carousel-nav">
          <button type="button" className="dch-btn-close" onClick={() => step(-1)} aria-label="Previous document">
            ‹
          </button>
          <button type="button" className="dch-btn-close" onClick={() => step(1)} aria-label="Next document">
            ›
          </button>
        </div>
      </div>

      <div className="dch-rail">
        <div className="dch-carousel-fade dch-carousel-fade--l" />
        <div className="dch-carousel-fade dch-carousel-fade--r" />
        <div
          className="dch-rail-track"
          ref={trackRef}
          style={{ justifyContent: documents.length > 6 ? 'flex-start' : 'center' }}
        >
          {documents.map((doc, i) => (
            <Card
              key={doc.id}
              doc={doc}
              index={i}
              active={i === activeIndex}
              selected={i === active}
              layoutId={`dch-doc-${doc.id}`}
              onSelect={(id) => {
                setActive(i)
                setHovered(i)
                onOpen(id)
              }}
            />
          ))}
        </div>
      </div>
    </div>
  )
}
