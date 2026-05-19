import { create } from 'zustand'
import type { AgentEvent, Violation } from '../types/violation'

export type StreamingStatus = 'idle' | 'connecting' | 'streaming' | 'complete' | 'error'

interface ViolationStore {
  violations: Violation[]
  activeViolationId: string | null
  streamingStatus: StreamingStatus
  streamProgress: number
  streamMessage: string
  eventSource: EventSource | null

  setViolations: (violations: Violation[]) => void
  addViolation: (violation: Violation) => void
  setActiveViolationId: (id: string | null) => void
  setStreamingStatus: (status: StreamingStatus) => void
  setStreamProgress: (pct: number) => void
  setStreamMessage: (msg: string) => void
  clearViolations: () => void

  startStream: (documentId: string) => void
  stopStream: () => void
}

export const useViolationStore = create<ViolationStore>((set, get) => ({
  violations: [],
  activeViolationId: null,
  streamingStatus: 'idle',
  streamProgress: 0,
  streamMessage: '',
  eventSource: null,

  setViolations: (violations) => set({ violations }),

  addViolation: (violation) =>
    set((state) => ({
      violations: [...state.violations, violation],
    })),

  setActiveViolationId: (activeViolationId) => set({ activeViolationId }),

  setStreamingStatus: (streamingStatus) => set({ streamingStatus }),

  setStreamProgress: (streamProgress) => set({ streamProgress }),

  setStreamMessage: (streamMessage) => set({ streamMessage }),

  clearViolations: () => set({ violations: [], streamProgress: 0, streamMessage: '' }),

  startStream: (documentId: string) => {
    const existing = get().eventSource
    if (existing) {
      existing.close()
    }

    set({ streamingStatus: 'connecting', violations: [], streamProgress: 0 })

    const es = new EventSource(`/api/stream/${documentId}`)

    es.onopen = () => {
      set({ streamingStatus: 'streaming' })
    }

    es.onmessage = (event: MessageEvent<string>) => {
      try {
        const agentEvent = JSON.parse(event.data) as AgentEvent

        set({ streamProgress: agentEvent.progress_pct, streamMessage: agentEvent.message })

        if (agentEvent.event_type === 'violation_found' && agentEvent.violation) {
          get().addViolation(agentEvent.violation)
        }

        if (agentEvent.event_type === 'evaluation_complete') {
          set({ streamingStatus: 'complete' })
          es.close()
        }

        if (agentEvent.event_type === 'error') {
          set({ streamingStatus: 'error', streamMessage: agentEvent.message })
          es.close()
        }
      } catch {
        // ignore parse errors on heartbeat events
      }
    }

    es.onerror = () => {
      const status = get().streamingStatus
      if (status !== 'complete') {
        set({ streamingStatus: 'error', streamMessage: 'Connection error' })
      }
      es.close()
    }

    set({ eventSource: es })
  },

  stopStream: () => {
    const es = get().eventSource
    if (es) {
      es.close()
    }
    set({ eventSource: null, streamingStatus: 'idle' })
  },
}))
