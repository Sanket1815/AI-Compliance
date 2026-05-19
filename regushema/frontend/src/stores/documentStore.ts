import { create } from 'zustand'
import type { Document, DocumentListItem } from '../types/document'

interface DocumentStore {
  documents: DocumentListItem[]
  activeDocumentId: string | null
  activeDocument: Document | null
  uploadProgress: number
  isUploading: boolean

  setDocuments: (docs: DocumentListItem[]) => void
  setActiveDocumentId: (id: string | null) => void
  setActiveDocument: (doc: Document | null) => void
  setUploadProgress: (pct: number) => void
  setIsUploading: (v: boolean) => void
  updateDocumentStatus: (id: string, status: string) => void
  removeDocument: (id: string) => void
}

export const useDocumentStore = create<DocumentStore>((set) => ({
  documents: [],
  activeDocumentId: null,
  activeDocument: null,
  uploadProgress: 0,
  isUploading: false,

  setDocuments: (documents) => set({ documents }),

  setActiveDocumentId: (activeDocumentId) => set({ activeDocumentId }),

  setActiveDocument: (activeDocument) =>
    set({ activeDocument, activeDocumentId: activeDocument?.id ?? null }),

  setUploadProgress: (uploadProgress) => set({ uploadProgress }),

  setIsUploading: (isUploading) => set({ isUploading }),

  updateDocumentStatus: (id, status) =>
    set((state) => ({
      documents: state.documents.map((d) => (d.id === id ? { ...d, status: status as DocumentListItem['status'] } : d)),
      activeDocument:
        state.activeDocument?.id === id
          ? { ...state.activeDocument, status: status as Document['status'] }
          : state.activeDocument,
    })),

  removeDocument: (id) =>
    set((state) => ({
      documents: state.documents.filter((d) => d.id !== id),
      activeDocumentId: state.activeDocumentId === id ? null : state.activeDocumentId,
      activeDocument: state.activeDocument?.id === id ? null : state.activeDocument,
    })),
}))
