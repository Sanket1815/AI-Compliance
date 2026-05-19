import { render } from '@testing-library/react'
import { describe, it, expect } from 'vitest'
import { BoundingBoxOverlay } from '../components/pdf/BoundingBoxOverlay'
import type { Violation } from '../types/violation'

const makeViolation = (overrides: Partial<Violation> = {}): Violation => ({
  id: 'v1',
  document_id: 'doc1',
  rule_id: 'TEST-001',
  rule_name: 'Test Rule',
  severity: 'high',
  description: 'Test violation',
  page_number: 1,
  chunk_index: 0,
  raw_text: 'violating text',
  bbox: { x0: 100, y0: 200, x1: 400, y1: 220, page: 1 },
  confidence: 0.9,
  created_at: new Date().toISOString(),
  ...overrides,
})

describe('BoundingBoxOverlay coordinate math', () => {
  it('renders overlay for a violation', () => {
    const violation = makeViolation()
    const { container } = render(
      <BoundingBoxOverlay
        violation={violation}
        pageWidth={612}
        pageHeight={792}
        pdfWidth={612}
        pdfHeight={792}
      />,
    )
    // Should render an overlay element
    const overlay = container.firstChild as HTMLElement
    expect(overlay).toBeTruthy()
  })

  it('does not render when pdfWidth is zero', () => {
    const violation = makeViolation()
    const { container } = render(
      <BoundingBoxOverlay
        violation={violation}
        pageWidth={612}
        pageHeight={792}
        pdfWidth={0}
        pdfHeight={792}
      />,
    )
    expect(container.firstChild).toBeNull()
  })

  it('computes correct pixel coordinates', () => {
    const violation = makeViolation({
      bbox: { x0: 0, y0: 0, x1: 306, y1: 396, page: 1 },
    })
    const { container } = render(
      <BoundingBoxOverlay
        violation={violation}
        pageWidth={612}
        pageHeight={792}
        pdfWidth={612}
        pdfHeight={792}
      />,
    )
    const el = container.firstChild as HTMLElement
    // Scale is 1:1, so pixel coords match PDF coords
    expect(el.style.left).toBe('0px')
    expect(el.style.top).toBe('0px')
    expect(el.style.width).toBe('306px')
    expect(el.style.height).toBe('396px')
  })

  it('scales coordinates when scale != 1', () => {
    const violation = makeViolation({
      bbox: { x0: 100, y0: 100, x1: 200, y1: 150, page: 1 },
    })
    const { container } = render(
      <BoundingBoxOverlay
        violation={violation}
        pageWidth={1224}  // 2x scale
        pageHeight={1584}
        pdfWidth={612}
        pdfHeight={792}
      />,
    )
    const el = container.firstChild as HTMLElement
    expect(el.style.left).toBe('200px')  // 100 * 2
    expect(el.style.top).toBe('200px')   // 100 * 2
    expect(el.style.width).toBe('200px') // (200-100) * 2
  })

  it('applies severity-specific styling for critical', () => {
    const violation = makeViolation({ severity: 'critical' })
    const { container } = render(
      <BoundingBoxOverlay
        violation={violation}
        pageWidth={612}
        pageHeight={792}
        pdfWidth={612}
        pdfHeight={792}
      />,
    )
    const el = container.firstChild as HTMLElement
    expect(el.style.borderColor).toContain('rgba(255, 71, 87')
  })
})
