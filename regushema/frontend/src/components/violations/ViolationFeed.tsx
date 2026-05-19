import { useState } from 'react'
import { AnimatePresence } from 'framer-motion'
import { Wifi, WifiOff, Loader2, CheckCircle, AlertCircle } from 'lucide-react'
import { ViolationCard } from './ViolationCard'
import { useViolationStore } from '../../stores/violationStore'
import type { Severity } from '../../types/rulebook'

const SEVERITIES: Severity[] = ['critical', 'high', 'medium', 'low', 'info']

const severityColors: Record<Severity, string> = {
  critical: 'text-severity-critical border-severity-critical/40',
  high: 'text-severity-high border-severity-high/40',
  medium: 'text-severity-medium border-severity-medium/40',
  low: 'text-severity-low border-severity-low/40',
  info: 'text-severity-info border-severity-info/40',
}

export function ViolationFeed() {
  const { violations, activeViolationId, setActiveViolationId, streamingStatus, streamProgress, streamMessage } =
    useViolationStore()
  const [severityFilter, setSeverityFilter] = useState<Severity | null>(null)

  const filtered = severityFilter
    ? violations.filter((v) => v.severity === severityFilter)
    : violations

  const counts = SEVERITIES.reduce(
    (acc, s) => {
      acc[s] = violations.filter((v) => v.severity === s).length
      return acc
    },
    {} as Record<Severity, number>,
  )

  return (
    <div className="flex flex-col h-full">
      {/* Header */}
      <div className="p-3 border-b border-surface-border">
        <div className="flex items-center justify-between mb-2">
          <h2 className="text-sm font-semibold text-white">Violations</h2>
          <StatusBadge status={streamingStatus} />
        </div>

        {/* Progress bar */}
        {(streamingStatus === 'streaming' || streamingStatus === 'connecting') && (
          <div className="mb-2">
            <div className="w-full bg-surface-border rounded-full h-1 mb-1">
              <div
                className="bg-brand-500 h-1 rounded-full transition-all duration-500"
                style={{ width: `${streamProgress}%` }}
              />
            </div>
            {streamMessage && (
              <p className="text-xs text-gray-500 truncate">{streamMessage}</p>
            )}
          </div>
        )}

        {/* Severity filters */}
        <div className="flex flex-wrap gap-1">
          <button
            onClick={() => setSeverityFilter(null)}
            aria-label="Show all violations"
            className={`px-2 py-0.5 rounded text-xs font-medium border transition-colors ${
              !severityFilter
                ? 'bg-surface-overlay border-surface-border text-white'
                : 'border-transparent text-gray-500 hover:text-gray-300'
            }`}
          >
            All ({violations.length})
          </button>
          {SEVERITIES.filter((s) => counts[s] > 0).map((s) => (
            <button
              key={s}
              onClick={() => setSeverityFilter(severityFilter === s ? null : s)}
              aria-label={`Filter by ${s} severity`}
              className={`px-2 py-0.5 rounded text-xs font-medium border transition-colors ${
                severityFilter === s
                  ? `${severityColors[s]} bg-surface-overlay`
                  : 'border-transparent text-gray-500 hover:text-gray-300'
              }`}
            >
              {s[0].toUpperCase() + s.slice(1)} ({counts[s]})
            </button>
          ))}
        </div>
      </div>

      {/* Violation list */}
      <div className="flex-1 overflow-y-auto p-2 space-y-1.5">
        {filtered.length === 0 ? (
          <div className="flex flex-col items-center justify-center h-32 text-gray-500 text-sm">
            {streamingStatus === 'streaming' || streamingStatus === 'connecting' ? (
              <div className="flex items-center gap-2">
                <Loader2 className="w-4 h-4 animate-spin" />
                <span>Scanning document...</span>
              </div>
            ) : (
              <span>No violations{severityFilter ? ` at ${severityFilter} level` : ''}</span>
            )}
          </div>
        ) : (
          <AnimatePresence initial={false}>
            {filtered.map((v) => (
              <ViolationCard
                key={v.id}
                violation={v}
                isActive={v.id === activeViolationId}
                onClick={() => setActiveViolationId(v.id === activeViolationId ? null : v.id)}
              />
            ))}
          </AnimatePresence>
        )}
      </div>
    </div>
  )
}

function StatusBadge({ status }: { status: string }) {
  switch (status) {
    case 'connecting':
      return (
        <span className="flex items-center gap-1 text-xs text-yellow-400">
          <Loader2 className="w-3 h-3 animate-spin" />
          Connecting
        </span>
      )
    case 'streaming':
      return (
        <span className="flex items-center gap-1 text-xs text-brand-400">
          <Wifi className="w-3 h-3" />
          Live
        </span>
      )
    case 'complete':
      return (
        <span className="flex items-center gap-1 text-xs text-green-400">
          <CheckCircle className="w-3 h-3" />
          Done
        </span>
      )
    case 'error':
      return (
        <span className="flex items-center gap-1 text-xs text-severity-critical">
          <AlertCircle className="w-3 h-3" />
          Error
        </span>
      )
    default:
      return (
        <span className="flex items-center gap-1 text-xs text-gray-500">
          <WifiOff className="w-3 h-3" />
          Idle
        </span>
      )
  }
}
