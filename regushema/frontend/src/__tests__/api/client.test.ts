import { describe, it, expect, vi, beforeEach } from 'vitest'
import { documentsApi, rulebooksApi, violationsApi, ApiError } from '../../api/client'

// Mock fetch globally
const mockFetch = vi.fn()
;(globalThis as typeof globalThis & { fetch: typeof fetch }).fetch = mockFetch

function makeResponse(body: unknown, status = 200) {
  return {
    ok: status >= 200 && status < 300,
    status,
    json: () => Promise.resolve(body),
  } as Response
}

describe('API Client', () => {
  beforeEach(() => {
    vi.clearAllMocks()
  })

  describe('documentsApi', () => {
    it('list returns array', async () => {
      mockFetch.mockResolvedValue(makeResponse([{ id: '1', original_filename: 'test.pdf' }]))
      const result = await documentsApi.list()
      expect(result).toHaveLength(1)
      expect(mockFetch).toHaveBeenCalledWith('/api/documents/', expect.objectContaining({
        headers: expect.objectContaining({ Accept: 'application/json' }),
      }))
    })

    it('get fetches correct url', async () => {
      const doc = { id: 'abc', original_filename: 'test.pdf' }
      mockFetch.mockResolvedValue(makeResponse(doc))
      const result = await documentsApi.get('abc')
      expect(result.id).toBe('abc')
      expect(mockFetch).toHaveBeenCalledWith('/api/documents/abc', expect.any(Object))
    })

    it('delete calls with DELETE method', async () => {
      mockFetch.mockResolvedValue({ ok: true, status: 204, json: () => Promise.resolve(undefined) } as Response)
      await documentsApi.delete('doc1')
      expect(mockFetch).toHaveBeenCalledWith('/api/documents/doc1', expect.objectContaining({ method: 'DELETE' }))
    })
  })

  describe('rulebooksApi', () => {
    it('list returns rulebooks', async () => {
      mockFetch.mockResolvedValue(makeResponse([{ id: 'rb1', name: 'SEC' }]))
      const result = await rulebooksApi.list()
      expect(result).toHaveLength(1)
    })

    it('update calls PUT', async () => {
      mockFetch.mockResolvedValue(makeResponse({ id: 'rb1', name: 'Updated' }))
      await rulebooksApi.update('rb1', { name: 'Updated' })
      expect(mockFetch).toHaveBeenCalledWith('/api/rulebooks/rb1', expect.objectContaining({ method: 'PUT' }))
    })
  })

  describe('violationsApi', () => {
    it('list with filters builds correct query string', async () => {
      mockFetch.mockResolvedValue(makeResponse([]))
      await violationsApi.list({ document_id: 'doc1', severity: 'critical' })
      const url = mockFetch.mock.calls[0][0] as string
      expect(url).toContain('document_id=doc1')
      expect(url).toContain('severity=critical')
    })

    it('verify calls POST', async () => {
      mockFetch.mockResolvedValue(makeResponse({ valid: true, checked_at: new Date().toISOString(), violation_id: 'v1', message: 'ok' }))
      const result = await violationsApi.verify('v1')
      expect(result.valid).toBe(true)
      expect(mockFetch).toHaveBeenCalledWith('/api/violations/v1/verify', expect.objectContaining({ method: 'POST' }))
    })
  })

  describe('error handling', () => {
    it('throws ApiError on 404', async () => {
      mockFetch.mockResolvedValue({
        ok: false,
        status: 404,
        json: () => Promise.resolve({ detail: 'Not found' }),
      } as Response)
      await expect(documentsApi.get('nonexistent')).rejects.toThrow(ApiError)
    })

    it('ApiError has correct status code', async () => {
      mockFetch.mockResolvedValue({
        ok: false,
        status: 422,
        json: () => Promise.resolve({ detail: 'Validation error' }),
      } as Response)
      try {
        await documentsApi.list()
      } catch (err) {
        if (err instanceof ApiError) {
          expect(err.status).toBe(422)
          expect(err.message).toBe('Validation error')
        }
      }
    })
  })
})
