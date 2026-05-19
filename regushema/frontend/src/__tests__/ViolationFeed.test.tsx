import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, beforeEach } from 'vitest'
import { ViolationFeed } from '../components/violations/ViolationFeed'
import { useViolationStore } from '../stores/violationStore'
import type { Violation } from '../types/violation'

const makeViolation = (id: string, severity: Violation['severity']): Violation => ({
  id,
  document_id: 'doc1',
  rule_id: `RULE-${id}`,
  rule_name: `Rule ${id}`,
  severity,
  description: 'Test description',
  page_number: 1,
  chunk_index: 0,
  raw_text: 'text',
  bbox: { x0: 0, y0: 0, x1: 100, y1: 20, page: 1 },
  confidence: 0.9,
  created_at: new Date().toISOString(),
})

describe('ViolationFeed', () => {
  beforeEach(() => {
    useViolationStore.setState({
      violations: [],
      activeViolationId: null,
      streamingStatus: 'idle',
      streamProgress: 0,
      streamMessage: '',
      eventSource: null,
    })
  })

  it('shows empty state when no violations', () => {
    render(<ViolationFeed />)
    expect(screen.getByText(/no violations/i)).toBeTruthy()
  })

  it('renders violations', () => {
    useViolationStore.setState({
      violations: [
        makeViolation('v1', 'critical'),
        makeViolation('v2', 'high'),
      ],
    })
    render(<ViolationFeed />)
    expect(screen.getByText(/Rule v1/)).toBeTruthy()
    expect(screen.getByText(/Rule v2/)).toBeTruthy()
  })

  it('filters violations by severity', () => {
    useViolationStore.setState({
      violations: [
        makeViolation('v1', 'critical'),
        makeViolation('v2', 'high'),
      ],
    })
    render(<ViolationFeed />)

    // Click "Critical" filter
    const criticalBtn = screen.getByRole('button', { name: /filter by critical/i })
    fireEvent.click(criticalBtn)

    expect(screen.getByText(/Rule v1/)).toBeTruthy()
    expect(screen.queryByText(/Rule v2/)).toBeNull()
  })

  it('shows streaming indicator when status is streaming', () => {
    useViolationStore.setState({ streamingStatus: 'streaming' })
    render(<ViolationFeed />)
    expect(screen.getByText(/live/i)).toBeTruthy()
  })

  it('shows complete status', () => {
    useViolationStore.setState({ streamingStatus: 'complete' })
    render(<ViolationFeed />)
    expect(screen.getByText(/done/i)).toBeTruthy()
  })

  it('clicking a violation sets it as active', () => {
    const violation = makeViolation('v1', 'high')
    useViolationStore.setState({ violations: [violation] })
    render(<ViolationFeed />)

    const card = screen.getByRole('button', { name: /violation: rule v1/i })
    fireEvent.click(card)

    expect(useViolationStore.getState().activeViolationId).toBe('v1')
  })
})
