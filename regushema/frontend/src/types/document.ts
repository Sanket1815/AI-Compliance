export type DocumentStatus =
  | 'uploaded'
  | 'parsing'
  | 'ready'
  | 'evaluating'
  | 'complete'
  | 'error'

export interface Document {
  id: string
  filename: string
  original_filename: string
  file_hash: string
  file_size_bytes: number
  page_count: number
  status: DocumentStatus
  error_message?: string | null
  created_at: string
  updated_at: string
  rulebook_id?: string | null
  violation_count: number
  critical_count: number
  high_count: number
}

export interface DocumentListItem {
  id: string
  original_filename: string
  file_size_bytes: number
  page_count: number
  status: DocumentStatus
  created_at: string
  updated_at: string
  rulebook_id?: string | null
  violation_count: number
}
