export type Severity = 'critical' | 'high' | 'medium' | 'low' | 'info'

export type RuleType =
  | 'must_contain'
  | 'must_not_contain'
  | 'format_check'
  | 'cross_reference'
  | 'completeness'

export interface RuleDefinition {
  id: string
  name: string
  description: string
  severity: Severity
  rule_type: RuleType
  detection_prompt: string
  applies_to_sections: string[]
  auto_remediation_hint: string
  tags: string[]
}

export interface Rulebook {
  id: string
  name: string
  description?: string | null
  rules: RuleDefinition[]
  version: number
  is_default: boolean
  created_at: string
  updated_at: string
}

export interface RulebookListItem {
  id: string
  name: string
  description?: string | null
  version: number
  is_default: boolean
  rule_count: number
  created_at: string
  updated_at: string
}
