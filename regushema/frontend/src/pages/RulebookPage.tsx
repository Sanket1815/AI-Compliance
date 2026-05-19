import { useEffect } from 'react'
import { useQuery } from '@tanstack/react-query'
import { format } from 'date-fns'
import { BookOpen, Plus, Star, Loader2 } from 'lucide-react'
import { rulebooksApi } from '../api/client'
import { useRulebookStore } from '../stores/rulebookStore'
import { RulebookEditor } from '../components/schema/RulebookEditor'
import type { RulebookListItem } from '../types/rulebook'

export function RulebookPage() {
  const { rulebooks, setRulebooks, activeRulebookId, setActiveRulebook } = useRulebookStore()

  const { data, isLoading } = useQuery({
    queryKey: ['rulebooks'],
    queryFn: rulebooksApi.list,
  })

  useEffect(() => {
    if (data) setRulebooks(data)
  }, [data, setRulebooks])

  const handleSelectRulebook = async (rb: RulebookListItem) => {
    try {
      const full = await rulebooksApi.get(rb.id)
      setActiveRulebook(full)
    } catch {
      alert('Failed to load rulebook')
    }
  }

  return (
    <div className="flex-1 flex overflow-hidden">
      {/* Left: Rulebook list */}
      <div className="w-72 shrink-0 border-r border-surface-border flex flex-col bg-surface">
        <div className="flex items-center justify-between p-4 border-b border-surface-border">
          <h2 className="text-sm font-semibold text-white">Rulebooks</h2>
          <button
            onClick={() => alert('Create new rulebook — use the import button or edit an existing one')}
            aria-label="Create new rulebook"
            className="text-gray-500 hover:text-white transition-colors"
          >
            <Plus className="w-4 h-4" />
          </button>
        </div>

        <div className="flex-1 overflow-y-auto p-2 space-y-1">
          {isLoading ? (
            <div className="flex items-center justify-center py-8">
              <Loader2 className="w-5 h-5 animate-spin text-brand-400" />
            </div>
          ) : rulebooks.length === 0 ? (
            <p className="text-xs text-gray-500 text-center py-8">No rulebooks found</p>
          ) : (
            rulebooks.map((rb) => (
              <button
                key={rb.id}
                onClick={() => void handleSelectRulebook(rb)}
                aria-label={`Select rulebook ${rb.name}`}
                className={`w-full text-left p-3 rounded-lg border transition-all ${
                  activeRulebookId === rb.id
                    ? 'border-brand-500/60 bg-brand-500/10'
                    : 'border-surface-border hover:border-surface-hover bg-surface-raised hover:bg-surface-overlay'
                }`}
              >
                <div className="flex items-center gap-2 mb-1">
                  <BookOpen className="w-3.5 h-3.5 text-brand-400 shrink-0" />
                  <span className="text-sm font-medium text-white truncate">{rb.name}</span>
                  {rb.is_default && (
                    <Star className="w-3 h-3 text-yellow-400 shrink-0" />
                  )}
                </div>
                {rb.description && (
                  <p className="text-xs text-gray-400 leading-snug line-clamp-2 mb-1">
                    {rb.description}
                  </p>
                )}
                <div className="flex items-center gap-2 text-xs text-gray-500">
                  <span>{rb.rule_count} rules</span>
                  <span>·</span>
                  <span>v{rb.version}</span>
                  <span>·</span>
                  <span>{format(new Date(rb.updated_at), 'MMM d')}</span>
                </div>
              </button>
            ))
          )}
        </div>
      </div>

      {/* Right: Monaco Editor */}
      <div className="flex-1 overflow-hidden flex flex-col">
        <RulebookEditor />
      </div>
    </div>
  )
}
