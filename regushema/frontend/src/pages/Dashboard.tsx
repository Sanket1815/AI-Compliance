import { useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useNavigate } from 'react-router-dom'
import { format } from 'date-fns'
import { FileText, CheckCircle, Clock, Loader2, Trash2, Plus } from 'lucide-react'
import { documentsApi } from '../api/client'
import { useDocumentStore } from '../stores/documentStore'
import type { DocumentListItem } from '../types/document'

const STATUS_COLORS: Record<string, string> = {
  complete: 'text-green-400',
  evaluating: 'text-brand-400',
  error: 'text-severity-critical',
  parsing: 'text-yellow-400',
  ready: 'text-blue-400',
  uploaded: 'text-gray-400',
}


function formatBytes(bytes: number): string {
  if (bytes < 1024) return `${bytes} B`
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`
}

export function Dashboard() {
  const navigate = useNavigate()
  const { setDocuments } = useDocumentStore()

  const { data: documents, isLoading, refetch } = useQuery({
    queryKey: ['documents'],
    queryFn: documentsApi.list,
    refetchInterval: 5000,
  })

  useEffect(() => {
    if (documents) setDocuments(documents)
  }, [documents, setDocuments])

  const handleDelete = async (e: React.MouseEvent, id: string) => {
    e.stopPropagation()
    if (!confirm('Delete this document and all its violations?')) return
    try {
      await documentsApi.delete(id)
      void refetch()
    } catch {
      alert('Failed to delete document')
    }
  }

  return (
    <div className="flex-1 overflow-y-auto p-6">
      <div className="max-w-6xl mx-auto">
        <div className="flex items-center justify-between mb-6">
          <h1 className="text-2xl font-semibold text-white">Dashboard</h1>
          <button
            onClick={() => navigate('/workspace')}
            aria-label="Upload new document"
            className="flex items-center gap-2 px-4 py-2 bg-brand-500 hover:bg-brand-600 text-white rounded-lg text-sm font-medium transition-colors"
          >
            <Plus className="w-4 h-4" />
            Upload Document
          </button>
        </div>

        {isLoading ? (
          <div className="flex items-center justify-center py-24">
            <Loader2 className="w-8 h-8 animate-spin text-brand-400" />
          </div>
        ) : !documents || documents.length === 0 ? (
          <div className="flex flex-col items-center justify-center py-24 text-gray-500">
            <FileText className="w-12 h-12 mb-3 opacity-30" />
            <p className="text-lg font-medium">No documents yet</p>
            <p className="text-sm mt-1">Upload a PDF to get started</p>
            <button
              onClick={() => navigate('/workspace')}
              className="mt-4 px-4 py-2 bg-brand-500 hover:bg-brand-600 text-white rounded-lg text-sm font-medium transition-colors"
            >
              Upload your first document
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {documents.map((doc) => (
              <DocumentCard
                key={doc.id}
                doc={doc}
                onClick={() => navigate(`/workspace/${doc.id}`)}
                onDelete={(e) => void handleDelete(e, doc.id)}
              />
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

function DocumentCard({
  doc,
  onClick,
  onDelete,
}: {
  doc: DocumentListItem
  onClick: () => void
  onDelete: (e: React.MouseEvent) => void
}) {
  const statusClass = STATUS_COLORS[doc.status] ?? 'text-gray-400'

  return (
    <button
      onClick={onClick}
      aria-label={`Open document ${doc.original_filename}`}
      className="text-left p-4 rounded-xl border border-surface-border bg-surface-raised hover:border-brand-500/40 hover:bg-surface-overlay transition-all group"
    >
      <div className="flex items-start justify-between mb-3">
        <div className="flex items-center gap-2 min-w-0">
          <FileText className="w-5 h-5 text-brand-400 shrink-0" />
          <span className="text-sm font-medium text-white truncate">
            {doc.original_filename}
          </span>
        </div>
        <button
          onClick={onDelete}
          aria-label={`Delete ${doc.original_filename}`}
          className="opacity-0 group-hover:opacity-100 text-gray-500 hover:text-severity-critical transition-all ml-2 shrink-0"
        >
          <Trash2 className="w-4 h-4" />
        </button>
      </div>

      <div className="flex items-center justify-between">
        <div className="space-y-1">
          <div className="flex items-center gap-1.5">
            {doc.status === 'evaluating' ? (
              <Loader2 className={`w-3.5 h-3.5 animate-spin ${statusClass}`} />
            ) : doc.status === 'complete' ? (
              <CheckCircle className={`w-3.5 h-3.5 ${statusClass}`} />
            ) : (
              <Clock className={`w-3.5 h-3.5 ${statusClass}`} />
            )}
            <span className={`text-xs font-medium capitalize ${statusClass}`}>{doc.status}</span>
          </div>
          <p className="text-xs text-gray-500">
            {doc.page_count > 0 ? `${doc.page_count} pages · ` : ''}
            {formatBytes(doc.file_size_bytes)}
          </p>
          <p className="text-xs text-gray-500">
            {format(new Date(doc.created_at), 'MMM d, yyyy HH:mm')}
          </p>
        </div>

        {doc.violation_count > 0 && (
          <div className="flex flex-col items-center">
            <span className="text-2xl font-bold text-severity-high">{doc.violation_count}</span>
            <span className="text-xs text-gray-500">violations</span>
          </div>
        )}

        {doc.violation_count === 0 && doc.status === 'complete' && (
          <div className="flex items-center gap-1 text-green-400 text-xs font-medium">
            <CheckCircle className="w-4 h-4" />
            Clean
          </div>
        )}
      </div>
    </button>
  )
}
