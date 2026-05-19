import type { Document, DocumentListItem } from '../types/document'
import type { Rulebook, RulebookListItem } from '../types/rulebook'
import type {
  ProofMatrix,
  ProofVerification,
  Violation,
  ViolationWithProof,
} from '../types/violation'

const BASE_URL = '/api'

class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message)
    this.name = 'ApiError'
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${BASE_URL}${path}`, {
    headers: {
      Accept: 'application/json',
      ...options?.headers,
    },
    ...options,
  })

  if (!response.ok) {
    let message = `HTTP ${response.status}`
    try {
      const err = (await response.json()) as { detail?: string }
      message = err.detail ?? message
    } catch {
      // ignore parse errors
    }
    throw new ApiError(response.status, message)
  }

  if (response.status === 204) return undefined as T
  return response.json() as Promise<T>
}

// Documents
export const documentsApi = {
  upload: (file: File, rulebookId?: string): Promise<Document> => {
    const form = new FormData()
    form.append('file', file)
    if (rulebookId) form.append('rulebook_id', rulebookId)
    return request<Document>('/documents/upload', { method: 'POST', body: form })
  },

  list: (): Promise<DocumentListItem[]> => request<DocumentListItem[]>('/documents/'),

  get: (id: string): Promise<Document> => request<Document>(`/documents/${id}`),

  delete: (id: string): Promise<void> => request<void>(`/documents/${id}`, { method: 'DELETE' }),
}

// Rulebooks
export const rulebooksApi = {
  list: (): Promise<RulebookListItem[]> => request<RulebookListItem[]>('/rulebooks/'),

  get: (id: string): Promise<Rulebook> => request<Rulebook>(`/rulebooks/${id}`),

  create: (data: unknown): Promise<Rulebook> =>
    request<Rulebook>('/rulebooks/', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }),

  update: (id: string, data: unknown): Promise<Rulebook> =>
    request<Rulebook>(`/rulebooks/${id}`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(data),
    }),

  delete: (id: string): Promise<void> =>
    request<void>(`/rulebooks/${id}`, { method: 'DELETE' }),

  export: (id: string): void => {
    window.open(`${BASE_URL}/rulebooks/${id}/export`, '_blank')
  },

  import: (file: File): Promise<Rulebook> => {
    const form = new FormData()
    form.append('file', file)
    return request<Rulebook>('/rulebooks/import', { method: 'POST', body: form })
  },
}

// Violations
export const violationsApi = {
  list: (params: {
    document_id?: string
    severity?: string
    rule_id?: string
    page?: number
    page_size?: number
  }): Promise<Violation[]> => {
    const qs = new URLSearchParams()
    if (params.document_id) qs.set('document_id', params.document_id)
    if (params.severity) qs.set('severity', params.severity)
    if (params.rule_id) qs.set('rule_id', params.rule_id)
    if (params.page) qs.set('page', String(params.page))
    if (params.page_size) qs.set('page_size', String(params.page_size))
    return request<Violation[]>(`/violations/?${qs.toString()}`)
  },

  get: (id: string): Promise<ViolationWithProof> =>
    request<ViolationWithProof>(`/violations/${id}`),

  getProof: (id: string): Promise<ProofMatrix> =>
    request<ProofMatrix>(`/violations/${id}/proof`),

  verify: (id: string): Promise<ProofVerification> =>
    request<ProofVerification>(`/violations/${id}/verify`, { method: 'POST' }),
}

// Health
export const healthApi = {
  check: (): Promise<{ status: string; db: string; redis: string }> =>
    request('/health'),
}

export { ApiError }
