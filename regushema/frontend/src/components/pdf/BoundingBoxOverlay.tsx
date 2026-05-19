import { motion, AnimatePresence } from 'framer-motion'
import type { Violation } from '../../types/violation'

interface Props {
  violation: Violation
  pageWidth: number
  pageHeight: number
  pdfWidth: number
  pdfHeight: number
}

const severityGlow: Record<string, string> = {
  critical: '0 0 12px rgba(255, 71, 87, 0.7)',
  high: '0 0 12px rgba(255, 165, 2, 0.7)',
  medium: '0 0 10px rgba(236, 204, 104, 0.6)',
  low: '0 0 8px rgba(123, 237, 159, 0.5)',
  info: '0 0 8px rgba(112, 161, 255, 0.5)',
}

const severityBorder: Record<string, string> = {
  critical: 'rgba(255, 71, 87, 0.85)',
  high: 'rgba(255, 165, 2, 0.85)',
  medium: 'rgba(236, 204, 104, 0.75)',
  low: 'rgba(123, 237, 159, 0.65)',
  info: 'rgba(112, 161, 255, 0.65)',
}

const severityFill: Record<string, string> = {
  critical: 'rgba(255, 71, 87, 0.12)',
  high: 'rgba(255, 165, 2, 0.1)',
  medium: 'rgba(236, 204, 104, 0.08)',
  low: 'rgba(123, 237, 159, 0.07)',
  info: 'rgba(112, 161, 255, 0.07)',
}

export function BoundingBoxOverlay({ violation, pageWidth, pageHeight, pdfWidth, pdfHeight }: Props) {
  if (!violation.bbox || pdfWidth === 0 || pdfHeight === 0) return null

  const scaleX = pageWidth / pdfWidth
  const scaleY = pageHeight / pdfHeight

  const left = violation.bbox.x0 * scaleX
  const top = violation.bbox.y0 * scaleY
  const width = (violation.bbox.x1 - violation.bbox.x0) * scaleX
  const height = (violation.bbox.y1 - violation.bbox.y0) * scaleY

  const sev = violation.severity

  return (
    <AnimatePresence>
      <motion.div
        key={violation.id}
        initial={{ opacity: 0, scale: 1.05 }}
        animate={{ opacity: 1, scale: 1 }}
        exit={{ opacity: 0 }}
        transition={{ duration: 0.25, ease: 'easeOut' }}
        style={{
          position: 'absolute',
          left,
          top,
          width: Math.max(width, 4),
          height: Math.max(height, 4),
          border: `2px solid ${severityBorder[sev] ?? severityBorder.info}`,
          backgroundColor: severityFill[sev] ?? severityFill.info,
          boxShadow: severityGlow[sev] ?? severityGlow.info,
          borderRadius: 2,
          pointerEvents: 'none',
          zIndex: 10,
        }}
        aria-hidden="true"
      >
        {/* Pulsing corner indicator */}
        <motion.div
          animate={{ opacity: [1, 0.3, 1] }}
          transition={{ duration: 1.5, repeat: Infinity, ease: 'easeInOut' }}
          style={{
            position: 'absolute',
            top: -4,
            left: -4,
            width: 8,
            height: 8,
            borderRadius: '50%',
            backgroundColor: severityBorder[sev] ?? severityBorder.info,
          }}
        />
      </motion.div>
    </AnimatePresence>
  )
}
