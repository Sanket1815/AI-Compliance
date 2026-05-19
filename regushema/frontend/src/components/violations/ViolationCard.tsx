import { motion } from 'framer-motion'
import { AlertTriangle, FileText, ChevronRight } from 'lucide-react'
import type { Violation } from '../../types/violation'

const severityConfig = {
  critical: { label: 'CRITICAL', textColor: 'text-severity-critical', bgColor: 'bg-severity-critical-bg', borderColor: 'border-severity-critical/30' },
  high: { label: 'HIGH', textColor: 'text-severity-high', bgColor: 'bg-severity-high-bg', borderColor: 'border-severity-high/30' },
  medium: { label: 'MEDIUM', textColor: 'text-severity-medium', bgColor: 'bg-severity-medium-bg', borderColor: 'border-severity-medium/30' },
  low: { label: 'LOW', textColor: 'text-severity-low', bgColor: 'bg-severity-low-bg', borderColor: 'border-severity-low/30' },
  info: { label: 'INFO', textColor: 'text-severity-info', bgColor: 'bg-severity-info-bg', borderColor: 'border-severity-info/30' },
}

interface Props {
  violation: Violation
  isActive: boolean
  onClick: () => void
}

export function ViolationCard({ violation, isActive, onClick }: Props) {
  const config = severityConfig[violation.severity]

  return (
    <motion.button
      layout
      initial={{ opacity: 0, x: -10 }}
      animate={{ opacity: 1, x: 0 }}
      exit={{ opacity: 0, x: -10 }}
      onClick={onClick}
      aria-label={`Violation: ${violation.rule_name} on page ${violation.page_number}`}
      className={`w-full text-left p-3 rounded-lg border transition-all ${
        isActive
          ? 'border-brand-500/60 bg-brand-500/10'
          : `${config.bgColor} ${config.borderColor} hover:border-opacity-60`
      }`}
    >
      <div className="flex items-start gap-2">
        <AlertTriangle className={`w-3.5 h-3.5 mt-0.5 shrink-0 ${config.textColor}`} />
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <span className={`text-xs font-semibold font-mono ${config.textColor}`}>
              {config.label}
            </span>
            <span className="text-xs text-gray-500 font-mono">{violation.rule_id}</span>
          </div>
          <p className="text-xs font-medium text-white leading-snug truncate">
            {violation.rule_name}
          </p>
          <p className="text-xs text-gray-400 mt-1 line-clamp-2 leading-relaxed">
            {violation.description}
          </p>
          <div className="flex items-center gap-3 mt-2">
            <div className="flex items-center gap-1 text-xs text-gray-500">
              <FileText className="w-3 h-3" />
              <span>p.{violation.page_number}</span>
            </div>
            <div className="flex-1 bg-surface-border rounded-full h-1.5 overflow-hidden">
              <div
                className={`h-full rounded-full ${config.textColor.replace('text-', 'bg-')}`}
                style={{ width: `${Math.round(violation.confidence * 100)}%` }}
              />
            </div>
            <span className="text-xs text-gray-500 font-mono">
              {Math.round(violation.confidence * 100)}%
            </span>
          </div>
        </div>
        <ChevronRight className={`w-3.5 h-3.5 shrink-0 mt-1 transition-opacity ${isActive ? 'opacity-100 text-brand-400' : 'opacity-0'}`} />
      </div>
    </motion.button>
  )
}
