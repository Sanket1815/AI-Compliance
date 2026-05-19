import { render, screen, fireEvent } from '@testing-library/react'
import { describe, it, expect, vi } from 'vitest'
import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { ProofMatrixModal } from '../components/violations/ProofMatrixModal'
import type { Violation } from '../types/violation'

vi.mock('../api/client', () => ({
  violationsApi: {
    getProof: vi.fn().mockResolvedValue({
      id: 'pm1',
      violation_id: 'v1',
      document_id: 'doc1',
      rule_id: 'TEST-001',
      document_hash: 'a'.repeat(64),
      chunk_hash: 'b'.repeat(64),
      rule_snapshot: { id: 'TEST-001' },
      bbox_snapshot: { x0: 100, y0: 200, x1: 400, y1: 220 },
      page_snapshot_hash: 'c'.repeat(64),
      composite_hash: 'd'.repeat(64),
      timestamp: '2024-01-15T14:32:11.483Z',
      algorithm: 'HMAC-SHA256-v1',
      nonce: 'e'.repeat(64),
      signature: 'f'.repeat(64),
    }),
    verify: vi.fn().mockResolvedValue({
      valid: true,
      checked_at: new Date().toISOString(),
      violation_id: 'v1',
      message: 'Signature verified successfully',
    }),
  },
}))

const makeViolation = (): Violation => ({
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
  proof_matrix_id: 'pm1',
  created_at: new Date().toISOString(),
})

function renderModal(onClose = vi.fn()) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={qc}>
      <ProofMatrixModal violation={makeViolation()} onClose={onClose} />
    </QueryClientProvider>,
  )
}

describe('ProofMatrixModal', () => {
  it('renders modal title', () => {
    renderModal()
    expect(screen.getByText('Proof Matrix')).toBeTruthy()
  })

  it('renders algorithm label', () => {
    renderModal()
    expect(screen.getByText('HMAC-SHA256-v1')).toBeTruthy()
  })

  it('calls onClose when X is clicked', () => {
    const onClose = vi.fn()
    renderModal(onClose)
    const closeBtn = screen.getByRole('button', { name: /close proof matrix/i })
    fireEvent.click(closeBtn)
    expect(onClose).toHaveBeenCalled()
  })

  it('has re-verify button', () => {
    renderModal()
    expect(screen.getByRole('button', { name: /re-verify signature/i })).toBeTruthy()
  })

  it('has copy json button', () => {
    renderModal()
    expect(screen.getByRole('button', { name: /copy proof matrix json/i })).toBeTruthy()
  })
})
