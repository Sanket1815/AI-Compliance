import { useState } from 'react'
import Editor from '@monaco-editor/react'
import { Save, Download, Upload, AlertCircle, CheckCircle, Loader2 } from 'lucide-react'
import { useMutation } from '@tanstack/react-query'
import { rulebooksApi } from '../../api/client'
import { useRulebookStore } from '../../stores/rulebookStore'
import { RuleCard } from './RuleCard'
import type { RuleDefinition } from '../../types/rulebook'

const RULE_SCHEMA = {
  $schema: 'http://json-schema.org/draft-07/schema#',
  type: 'array',
  items: {
    type: 'object',
    required: ['id', 'name', 'description', 'severity', 'rule_type', 'detection_prompt'],
    properties: {
      id: { type: 'string' },
      name: { type: 'string' },
      description: { type: 'string' },
      severity: { type: 'string', enum: ['critical', 'high', 'medium', 'low', 'info'] },
      rule_type: {
        type: 'string',
        enum: ['must_contain', 'must_not_contain', 'format_check', 'cross_reference', 'completeness'],
      },
      detection_prompt: { type: 'string' },
      applies_to_sections: { type: 'array', items: { type: 'string' } },
      auto_remediation_hint: { type: 'string' },
      tags: { type: 'array', items: { type: 'string' } },
    },
  },
}

export function RulebookEditor() {
  const { activeRulebook, editorContent, setEditorContent, updateRulebookInList } =
    useRulebookStore()
  const [parseError, setParseError] = useState<string | null>(null)
  const [savedOk, setSavedOk] = useState(false)

  const parsedRules: RuleDefinition[] = (() => {
    try {
      return JSON.parse(editorContent) as RuleDefinition[]
    } catch {
      return []
    }
  })()

  const updateMutation = useMutation({
    mutationFn: (rules: RuleDefinition[]) => {
      if (!activeRulebook) throw new Error('No rulebook selected')
      return rulebooksApi.update(activeRulebook.id, { rules })
    },
    onSuccess: (updated) => {
      updateRulebookInList(updated)
      setSavedOk(true)
      setTimeout(() => setSavedOk(false), 2000)
    },
  })

  const handleSave = () => {
    try {
      const rules = JSON.parse(editorContent) as RuleDefinition[]
      setParseError(null)
      updateMutation.mutate(rules)
    } catch (err) {
      setParseError(err instanceof Error ? err.message : 'Invalid JSON')
    }
  }

  const handleImport = () => {
    const input = document.createElement('input')
    input.type = 'file'
    input.accept = '.json'
    input.onchange = (e) => {
      const file = (e.target as HTMLInputElement).files?.[0]
      if (!file) return
      const reader = new FileReader()
      reader.onload = (ev) => {
        const text = ev.target?.result as string
        setEditorContent(text)
      }
      reader.readAsText(file)
    }
    input.click()
  }

  if (!activeRulebook) {
    return (
      <div className="flex items-center justify-center h-full text-gray-500 text-sm">
        Select a rulebook to edit
      </div>
    )
  }

  return (
    <div className="flex flex-col h-full">
      {/* Toolbar */}
      <div className="flex items-center justify-between p-3 border-b border-surface-border">
        <div className="flex items-center gap-2">
          <span className="text-sm font-medium text-white truncate max-w-xs">
            {activeRulebook.name}
          </span>
          <span className="text-xs text-gray-500 font-mono">v{activeRulebook.version}</span>
          {!parseError && (
            <span className="text-xs text-gray-400">
              {parsedRules.length} rule{parsedRules.length !== 1 ? 's' : ''}
            </span>
          )}
        </div>
        <div className="flex items-center gap-2">
          {parseError && (
            <span className="flex items-center gap-1 text-xs text-severity-critical">
              <AlertCircle className="w-3 h-3" />
              Invalid JSON
            </span>
          )}
          {savedOk && (
            <span className="flex items-center gap-1 text-xs text-green-400">
              <CheckCircle className="w-3 h-3" />
              Saved
            </span>
          )}
          <button
            onClick={handleImport}
            aria-label="Import rulebook JSON"
            className="flex items-center gap-1.5 px-2.5 py-1.5 text-xs rounded-md bg-surface-overlay hover:bg-surface-hover text-gray-300 hover:text-white border border-surface-border transition-colors"
          >
            <Upload className="w-3.5 h-3.5" />
            Import
          </button>
          <button
            onClick={() => rulebooksApi.export(activeRulebook.id)}
            aria-label="Export rulebook JSON"
            className="flex items-center gap-1.5 px-2.5 py-1.5 text-xs rounded-md bg-surface-overlay hover:bg-surface-hover text-gray-300 hover:text-white border border-surface-border transition-colors"
          >
            <Download className="w-3.5 h-3.5" />
            Export
          </button>
          <button
            onClick={handleSave}
            disabled={updateMutation.isPending || !!parseError}
            aria-label="Save rulebook"
            className="flex items-center gap-1.5 px-3 py-1.5 text-xs font-medium rounded-md bg-brand-500 hover:bg-brand-600 text-white transition-colors disabled:opacity-50 disabled:cursor-not-allowed"
          >
            {updateMutation.isPending ? (
              <Loader2 className="w-3.5 h-3.5 animate-spin" />
            ) : (
              <Save className="w-3.5 h-3.5" />
            )}
            Save
          </button>
        </div>
      </div>

      <div className="flex flex-1 overflow-hidden">
        {/* Monaco Editor */}
        <div className="flex-1 overflow-hidden">
          <Editor
            height="100%"
            defaultLanguage="json"
            value={editorContent}
            onChange={(val) => setEditorContent(val ?? '')}
            theme="vs-dark"
            options={{
              minimap: { enabled: false },
              fontSize: 12,
              fontFamily: 'JetBrains Mono, monospace',
              lineNumbers: 'on',
              wordWrap: 'on',
              scrollBeyondLastLine: false,
              tabSize: 2,
              automaticLayout: true,
            }}
            beforeMount={(monaco) => {
              monaco.languages.json.jsonDefaults.setDiagnosticsOptions({
                validate: true,
                schemas: [{ uri: 'rules-schema.json', fileMatch: ['*'], schema: RULE_SCHEMA }],
              })
            }}
          />
        </div>

        {/* Rule preview panel */}
        <div className="w-72 border-l border-surface-border overflow-y-auto p-3 space-y-2">
          <p className="text-xs text-gray-500 font-medium uppercase tracking-wider mb-2">
            Preview
          </p>
          {parsedRules.map((rule) => (
            <RuleCard key={rule.id} rule={rule} />
          ))}
          {parsedRules.length === 0 && (
            <p className="text-xs text-gray-500">Edit JSON to see rule preview</p>
          )}
        </div>
      </div>
    </div>
  )
}
