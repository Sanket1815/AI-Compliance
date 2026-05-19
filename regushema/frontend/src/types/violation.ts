import type { Severity } from './rulebook'

export interface BBox {
  x0: number
  y0: number
  x1: number
  y1: number
  page: number
}

export interface Violation {
  id: string
  document_id: string
  rule_id: string
  rule_name: string
  severity: Severity
  description: string
  page_number: number
  chunk_index: number
  raw_text: string
  bbox: BBox
  confidence: number
  proof_matrix_id?: string | null
  created_at: string
}

export interface ProofMatrix {
  id: string
  violation_id: string
  document_id: string
  rule_id: string
  document_hash: string
  chunk_hash: string
  rule_snapshot: Record<string, unknown>
  bbox_snapshot: BBox
  page_snapshot_hash: string
  composite_hash: string
  timestamp: string
  algorithm: string
  nonce: string
  signature: string
}

export interface ViolationWithProof extends Violation {
  proof_matrix?: ProofMatrix | null
}

export interface ProofVerification {
  valid: boolean
  checked_at: string
  violation_id: string
  message: string
}

export type AgentEventType =
  | 'chunk_start'
  | 'chunk_complete'
  | 'violation_found'
  | 'rule_complete'
  | 'evaluation_complete'
  | 'error'

export interface AgentEvent {
  event_type: AgentEventType
  chunk_index: number
  total_chunks: number
  rule_id?: string | null
  violation?: Violation | null
  proof_matrix?: ProofMatrix | null
  progress_pct: number
  message: string
  timestamp: string
}
