import { Tag } from 'lucide-react'
import type { RuleDefinition } from '../../types/rulebook'

const severityColors: Record<string, string> = {
  critical: 'text-severity-critical bg-severity-critical-bg',
  high: 'text-severity-high bg-severity-high-bg',
  medium: 'text-severity-medium bg-severity-medium-bg',
  low: 'text-severity-low bg-severity-low-bg',
  info: 'text-severity-info bg-severity-info-bg',
}

interface Props {
  rule: RuleDefinition
}

export function RuleCard({ rule }: Props) {
  return (
    <div className="p-3 rounded-lg border border-surface-border bg-surface-overlay space-y-2">
      <div className="flex items-center gap-2">
        <span className="text-xs font-mono text-gray-500">{rule.id}</span>
        <span
          className={`text-xs font-semibold px-1.5 py-0.5 rounded font-mono ${severityColors[rule.severity] ?? ''}`}
        >
          {rule.severity.toUpperCase()}
        </span>
        <span className="text-xs text-gray-400 bg-surface-border px-1.5 py-0.5 rounded">
          {rule.rule_type.replace('_', ' ')}
        </span>
      </div>
      <p className="text-sm font-medium text-white">{rule.name}</p>
      <p className="text-xs text-gray-400 leading-relaxed">{rule.description}</p>
      {rule.tags.length > 0 && (
        <div className="flex flex-wrap gap-1">
          {rule.tags.map((tag) => (
            <span
              key={tag}
              className="flex items-center gap-0.5 text-xs text-gray-500 bg-surface-border px-1.5 py-0.5 rounded"
            >
              <Tag className="w-2.5 h-2.5" />
              {tag}
            </span>
          ))}
        </div>
      )}
    </div>
  )
}
