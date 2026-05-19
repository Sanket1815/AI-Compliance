import { useEffect, useState } from 'react'
import { useParams } from 'react-router-dom'
import { useQuery } from '@tanstack/react-query'

import { FileText, Shield, AlertTriangle, Loader2, ExternalLink } from 'lucide-react'
import { ViolationFeed } from '../components/violations/ViolationFeed'
import { PDFViewer } from '../components/pdf/PDFViewer'
import { ProofMatrixModal } from '../components/violations/ProofMatrixModal'
import { DocumentUploader } from '../components/upload/DocumentUploader'
import { documentsApi, violationsApi } from '../api/client'
import { useViolationStore } from '../stores/violationStore'
import { useDocumentStore } from '../stores/documentStore'
import type { Violation } from '../types/violation'

const STATUS_LABELS: Record<string, string> = {
  uploaded: 'Uploaded',
  parsing: 'Parsing...',
  ready: 'Ready',
  evaluating: 'Evaluating...',
  complete: 'Complete',
  error: 'Error',
}

const STATUS_COLORS: Record<string, string> = {
  uploaded: 'text-gray-400 bg-surface-overlay',
  parsing: 'text-yellow-400 bg-yellow-400/10',
  ready: 'text-blue-400 bg-blue-400/10',
  evaluating: 'text-brand-400 bg-brand-400/10',
  complete: 'text-green-400 bg-green-400/10',
  error: 'text-severity-critical bg-severity-critical-bg',
}

export function WorkspacePage() {
  const { documentId } = useParams<{ documentId?: string }>()
  const [proofModalViolation, setProofModalViolation] = useState<Violation | null>(null)

  const { activeViolationId, violations, startStream, stopStream, setViolations } =
    useViolationStore()
  const { setActiveDocument } = useDocumentStore()

  const { data: document, isLoading: docLoading } = useQuery({
    queryKey: ['document', documentId],
    queryFn: () => documentsApi.get(documentId!),
    enabled: !!documentId,
    refetchInterval: (query) => {
      const status = query.state.data?.status
      return status === 'evaluating' || status === 'parsing' ? 3000 : false
    },
  })

  const { data: existingViolations } = useQuery({
    queryKey: ['violations', documentId],
    queryFn: () => violationsApi.list({ document_id: documentId, page_size: 200 }),
    enabled: !!documentId && document?.status === 'complete',
  })

  useEffect(() => {
    if (document) setActiveDocument(document)
  }, [document, setActiveDocument])

  useEffect(() => {
    if (!documentId) return
    if (document?.status === 'evaluating') {
      startStream(documentId)
    } else if (document?.status === 'complete' && existingViolations) {
      setViolations(existingViolations)
      stopStream()
    }
    return () => {
      stopStream()
    }
  }, [documentId, document?.status, existingViolations, startStream, stopStream, setViolations])

  const activeViolation = violations.find((v) => v.id === activeViolationId) ?? null

  if (!documentId) {
    return <DocumentUploader />
  }

  if (docLoading) {
    return (
      <div className="flex-1 flex items-center justify-center">
        <Loader2 className="w-8 h-8 animate-spin text-brand-400" />
      </div>
    )
  }

  if (!document) {
    return (
      <div className="flex-1 flex items-center justify-center text-gray-400">
        Document not found
      </div>
    )
  }

  const fileUrl = `/api/documents/${documentId}/file`

  return (
    <div className="flex-1 flex flex-col overflow-hidden">
      {/* Top bar */}
      <div className="flex items-center gap-3 px-4 py-2 border-b border-surface-border bg-surface-raised shrink-0">
        <FileText className="w-4 h-4 text-brand-400 shrink-0" />
        <span className="text-sm font-medium text-white truncate max-w-xs">
          {document.original_filename}
        </span>
        <span
          className={`text-xs font-medium px-2 py-0.5 rounded-full flex items-center gap-1 ${STATUS_COLORS[document.status] ?? ''}`}
        >
          {(document.status === 'evaluating' || document.status === 'parsing') && (
            <Loader2 className="w-3 h-3 animate-spin" />
          )}
          {STATUS_LABELS[document.status] ?? document.status}
        </span>

        <div className="flex items-center gap-3 ml-auto text-xs text-gray-400">
          {violations.length > 0 && (
            <>
              <span className="flex items-center gap-1 text-severity-critical">
                <AlertTriangle className="w-3.5 h-3.5" />
                {violations.filter((v) => v.severity === 'critical').length} critical
              </span>
              <span className="flex items-center gap-1 text-severity-high">
                <AlertTriangle className="w-3.5 h-3.5" />
                {violations.filter((v) => v.severity === 'high').length} high
              </span>
              <span className="text-gray-500">{violations.length} total</span>
            </>
          )}
          <span>{document.page_count > 0 ? `${document.page_count} pages` : ''}</span>
        </div>
      </div>

      {/* Three-column workspace */}
      <div className="flex-1 flex overflow-hidden">
        {/* Left: Violation Feed */}
        <div className="w-80 shrink-0 border-r border-surface-border overflow-hidden flex flex-col bg-surface">
          <ViolationFeed />
        </div>

        {/* Center: PDF Viewer */}
        <div className="flex-1 overflow-hidden">
          <PDFViewer
            documentId={documentId}
            fileUrl={fileUrl}
            activeViolation={activeViolation}
          />
        </div>

        {/* Right: Violation Detail */}
        <div className="w-80 shrink-0 border-l border-surface-border overflow-y-auto flex flex-col bg-surface">
          {activeViolation ? (
            <ViolationDetail
              violation={activeViolation}
              onViewProof={() => setProofModalViolation(activeViolation)}
            />
          ) : (
            <div className="flex flex-col items-center justify-center flex-1 text-gray-500 text-sm p-6 text-center">
              <Shield className="w-8 h-8 mb-2 opacity-30" />
              <p>Click a violation to see details</p>
            </div>
          )}
        </div>
      </div>

      {proofModalViolation && (
        <ProofMatrixModal
          violation={proofModalViolation}
          onClose={() => setProofModalViolation(null)}
        />
      )}
    </div>
  )
}

function ViolationDetail({
  violation,
  onViewProof,
}: {
  violation: Violation
  onViewProof: () => void
}) {
  const severityColors: Record<string, string> = {
    critical: 'text-severity-critical',
    high: 'text-severity-high',
    medium: 'text-severity-medium',
    low: 'text-severity-low',
    info: 'text-severity-info',
  }

  return (
    <div className="p-4 space-y-4">
      <div>
        <div className="flex items-center gap-2 mb-1">
          <span className={`text-xs font-semibold font-mono uppercase ${severityColors[violation.severity] ?? ''}`}>
            {violation.severity}
          </span>
          <span className="text-xs text-gray-500 font-mono">{violation.rule_id}</span>
        </div>
        <h3 className="text-sm font-semibold text-white">{violation.rule_name}</h3>
      </div>

      <div>
        <p className="text-xs text-gray-400 uppercase tracking-wider mb-1">Description</p>
        <p className="text-sm text-gray-300 leading-relaxed">{violation.description}</p>
      </div>

      <div>
        <p className="text-xs text-gray-400 uppercase tracking-wider mb-1">Location</p>
        <div className="text-xs font-mono text-gray-300 space-y-0.5">
          <p>Page {violation.page_number}</p>
          <p>Chunk #{violation.chunk_index}</p>
          {violation.bbox && (
            <p>
              BBox ({Math.round(violation.bbox.x0)},{Math.round(violation.bbox.y0)}) →
              ({Math.round(violation.bbox.x1)},{Math.round(violation.bbox.y1)})
            </p>
          )}
        </div>
      </div>

      <div>
        <p className="text-xs text-gray-400 uppercase tracking-wider mb-1">Confidence</p>
        <div className="flex items-center gap-2">
          <div className="flex-1 bg-surface-border rounded-full h-2">
            <div
              className="h-2 rounded-full bg-brand-500"
              style={{ width: `${Math.round(violation.confidence * 100)}%` }}
            />
          </div>
          <span className="text-xs font-mono text-gray-300">
            {Math.round(violation.confidence * 100)}%
          </span>
        </div>
      </div>

      <div>
        <p className="text-xs text-gray-400 uppercase tracking-wider mb-1">Offending Text</p>
        <div className="bg-surface-overlay border border-surface-border rounded-lg p-2 max-h-32 overflow-y-auto">
          <p className="text-xs font-mono text-gray-300 leading-relaxed whitespace-pre-wrap break-words">
            {violation.raw_text.slice(0, 400)}
            {violation.raw_text.length > 400 && '...'}
          </p>
        </div>
      </div>

      {violation.proof_matrix_id && (
        <button
          onClick={onViewProof}
          aria-label="View cryptographic proof matrix"
          className="flex items-center gap-2 w-full px-3 py-2 text-xs font-medium rounded-lg border border-brand-500/40 text-brand-400 hover:bg-brand-500/10 transition-colors"
        >
          <Shield className="w-3.5 h-3.5" />
          View Proof Matrix
          <ExternalLink className="w-3 h-3 ml-auto" />
        </button>
      )}
    </div>
  )
}
