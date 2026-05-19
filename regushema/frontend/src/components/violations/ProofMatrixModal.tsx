import { useState } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { X, Shield, CheckCircle, XCircle, Copy, Loader2 } from 'lucide-react'
import { useMutation, useQuery } from '@tanstack/react-query'
import { violationsApi } from '../../api/client'
import type { Violation } from '../../types/violation'
import { format } from 'date-fns'

interface Props {
  violation: Violation
  onClose: () => void
}

export function ProofMatrixModal({ violation, onClose }: Props) {
  const [copied, setCopied] = useState(false)
  const [verifyResult, setVerifyResult] = useState<{ valid: boolean; message: string } | null>(null)

  const { data: proof, isLoading } = useQuery({
    queryKey: ['proof', violation.id],
    queryFn: () => violationsApi.getProof(violation.id),
    enabled: !!violation.proof_matrix_id,
  })

  const verifyMutation = useMutation({
    mutationFn: () => violationsApi.verify(violation.id),
    onSuccess: (data) => setVerifyResult({ valid: data.valid, message: data.message }),
  })

  const copyJson = () => {
    if (!proof) return
    navigator.clipboard.writeText(JSON.stringify(proof, null, 2)).then(() => {
      setCopied(true)
      setTimeout(() => setCopied(false), 2000)
    }).catch(() => {/* ignore */})
  }

  const truncate = (s: string, n = 20) => s.length > n ? `${s.slice(0, n)}...` : s

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="fixed inset-0 z-50 flex items-center justify-center bg-black/70 backdrop-blur-sm p-4"
        onClick={onClose}
      >
        <motion.div
          initial={{ scale: 0.95, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          exit={{ scale: 0.95, opacity: 0 }}
          onClick={(e) => e.stopPropagation()}
          className="w-full max-w-2xl bg-surface-raised border border-surface-border rounded-xl shadow-2xl overflow-hidden"
          role="dialog"
          aria-label="Proof Matrix"
          aria-modal="true"
        >
          {/* Header */}
          <div className="flex items-center justify-between p-4 border-b border-surface-border">
            <div className="flex items-center gap-2">
              <Shield className="w-5 h-5 text-brand-400" />
              <span className="font-semibold text-white">Proof Matrix</span>
              {proof && (
                <span className="text-xs font-mono text-gray-400 bg-surface-overlay px-2 py-0.5 rounded">
                  {proof.algorithm}
                </span>
              )}
              {verifyResult && (
                <span
                  className={`flex items-center gap-1 text-xs font-medium ${verifyResult.valid ? 'text-green-400' : 'text-severity-critical'}`}
                >
                  {verifyResult.valid ? (
                    <CheckCircle className="w-3.5 h-3.5" />
                  ) : (
                    <XCircle className="w-3.5 h-3.5" />
                  )}
                  {verifyResult.valid ? 'SIGNATURE VALID' : 'SIGNATURE INVALID'}
                </span>
              )}
            </div>
            <button
              onClick={onClose}
              aria-label="Close proof matrix"
              className="text-gray-500 hover:text-white transition-colors"
            >
              <X className="w-5 h-5" />
            </button>
          </div>

          {/* Body */}
          <div className="p-4">
            {isLoading ? (
              <div className="flex items-center justify-center py-12">
                <Loader2 className="w-6 h-6 animate-spin text-brand-400" />
              </div>
            ) : !proof ? (
              <p className="text-gray-400 text-sm text-center py-8">No proof matrix available</p>
            ) : (
              <div className="font-mono text-xs space-y-0">
                <ProofRow label="Document Hash" value={proof.document_hash} />
                <ProofRow label="Chunk Hash" value={proof.chunk_hash} />
                <ProofRow
                  label="Rule Snapshot"
                  value={`${proof.rule_id} · ${truncate(JSON.stringify(proof.rule_snapshot))}`}
                />
                <ProofRow
                  label="BBox Snapshot"
                  value={`{x0:${Math.round((proof.bbox_snapshot as {x0:number}).x0)}, y0:${Math.round((proof.bbox_snapshot as {y0:number}).y0)}, x1:${Math.round((proof.bbox_snapshot as {x1:number}).x1)}, y1:${Math.round((proof.bbox_snapshot as {y1:number}).y1)}}`}
                />
                <ProofRow label="Page Hash" value={proof.page_snapshot_hash} />
                <ProofRow label="Composite Hash" value={proof.composite_hash} highlight />
                <ProofRow label="Nonce" value={proof.nonce} />
                <ProofRow label="Signature" value={proof.signature} highlight />
                <ProofRow
                  label="Timestamp"
                  value={format(new Date(proof.timestamp), "yyyy-MM-dd'T'HH:mm:ss.SSS'Z'")}
                />
              </div>
            )}
          </div>

          {/* Footer */}
          <div className="flex items-center gap-2 p-4 border-t border-surface-border">
            <button
              onClick={() => verifyMutation.mutate()}
              disabled={verifyMutation.isPending || !violation.proof_matrix_id}
              aria-label="Re-verify signature"
              className="flex items-center gap-2 px-3 py-1.5 text-xs font-medium rounded-md bg-brand-500 hover:bg-brand-600 text-white transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {verifyMutation.isPending ? (
                <Loader2 className="w-3.5 h-3.5 animate-spin" />
              ) : (
                <Shield className="w-3.5 h-3.5" />
              )}
              Re-verify Signature
            </button>
            <button
              onClick={copyJson}
              disabled={!proof}
              aria-label="Copy proof matrix JSON"
              className="flex items-center gap-2 px-3 py-1.5 text-xs font-medium rounded-md bg-surface-overlay hover:bg-surface-hover text-gray-300 hover:text-white transition-colors disabled:opacity-50"
            >
              <Copy className="w-3.5 h-3.5" />
              {copied ? 'Copied!' : 'Copy JSON'}
            </button>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  )
}

function ProofRow({
  label,
  value,
  highlight,
}: {
  label: string
  value: string
  highlight?: boolean
}) {
  return (
    <div
      className={`flex gap-4 py-1.5 px-2 rounded ${highlight ? 'bg-surface-overlay' : 'hover:bg-surface-overlay/50'}`}
    >
      <span className="text-gray-500 w-36 shrink-0">{label}</span>
      <span className={`truncate ${highlight ? 'text-brand-300' : 'text-gray-300'}`}>{value}</span>
    </div>
  )
}
