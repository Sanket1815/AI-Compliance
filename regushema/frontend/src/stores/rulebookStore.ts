import { create } from 'zustand'
import type { Rulebook, RulebookListItem } from '../types/rulebook'

interface RulebookStore {
  rulebooks: RulebookListItem[]
  activeRulebookId: string | null
  activeRulebook: Rulebook | null
  editorContent: string

  setRulebooks: (rulebooks: RulebookListItem[]) => void
  setActiveRulebookId: (id: string | null) => void
  setActiveRulebook: (rb: Rulebook | null) => void
  setEditorContent: (content: string) => void
  updateRulebookInList: (rb: Rulebook) => void
  removeRulebook: (id: string) => void
}

export const useRulebookStore = create<RulebookStore>((set) => ({
  rulebooks: [],
  activeRulebookId: null,
  activeRulebook: null,
  editorContent: '',

  setRulebooks: (rulebooks) => set({ rulebooks }),

  setActiveRulebookId: (activeRulebookId) => set({ activeRulebookId }),

  setActiveRulebook: (activeRulebook) =>
    set({
      activeRulebook,
      activeRulebookId: activeRulebook?.id ?? null,
      editorContent: activeRulebook ? JSON.stringify(activeRulebook.rules, null, 2) : '',
    }),

  setEditorContent: (editorContent) => set({ editorContent }),

  updateRulebookInList: (rb) =>
    set((state) => ({
      rulebooks: state.rulebooks.map((r) =>
        r.id === rb.id
          ? { ...r, name: rb.name, version: rb.version, rule_count: rb.rules.length, updated_at: rb.updated_at }
          : r,
      ),
      activeRulebook: state.activeRulebook?.id === rb.id ? rb : state.activeRulebook,
    })),

  removeRulebook: (id) =>
    set((state) => ({
      rulebooks: state.rulebooks.filter((r) => r.id !== id),
      activeRulebookId: state.activeRulebookId === id ? null : state.activeRulebookId,
      activeRulebook: state.activeRulebook?.id === id ? null : state.activeRulebook,
    })),
}))
