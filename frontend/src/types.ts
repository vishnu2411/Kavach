export type VerdictType = 'SCAM' | 'SUSPICIOUS' | 'SAFE'
export type SeverityType = 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW'

export interface ExtractedMessage {
  raw_text: string
  english_summary: string
  detected_language: string
  input_modality: 'text' | 'image' | 'audio' | 'url'
  upi_ids: string[]
  phone_numbers: string[]
  urls: string[]
  amounts: string[]
  claimed_entity: string
  transaction_refs: string[]
  asks_for_payment_or_pin: boolean
  already_paid: boolean
}

export interface RuleFlag {
  code: string
  title: string
  severity: SeverityType
  detail: string
  rbi_ref: string
}

export interface RuleEngineResult {
  risk_score: number
  minimum_verdict_floor: VerdictType
  flags: RuleFlag[]
  candidate_pattern_tags: string[]
  suspicious_domains: string[]
}

export interface MatchedPattern {
  pattern_id: string
  pattern_name: string
  rbi_section: string
  rbi_precaution: string
  why_it_matches: string
}

export interface RbiProactiveResponse {
  recommended_reply: string
  should_reply_to_sender: boolean
  do_now_steps: string[]
  rbi_golden_rules: string[]
}

export interface Ncrp1930Draft {
  helpline_number: string
  portal_url: string
  rbi_cms_url: string
  urgency_banner: string
  incident_category: string
  incident_sub_category: string
  suspect_phone_numbers: string[]
  suspect_upi_ids: string[]
  suspect_urls: string[]
  claimed_entity: string
  amounts_mentioned: string[]
  transaction_refs: string[]
  complaint_narrative: string
  rbi_zero_liability_note: string
}

export interface DecodedQR {
  raw_payload: string
  is_upi_pay: boolean
  payee_vpa: string
  payee_name: string
  amount: string
  currency: string
  note: string
}

export interface ReadResultSummary {
  contains_qr_code?: boolean
  decoded_qrs?: DecodedQR[]
  escalation_arc_detected?: boolean
  platform_migration_detected?: boolean
}

export interface LiveCallAlert {
  alert_level: 'CLEAR' | 'WARNING' | 'CRITICAL'
  matched_pattern_id: string
  banner_text: string
  flags: string[]
}

export interface OfficialAlternative {
  sector: string
  title: string
  safe_method: string
  official_portal: string
  helpline: string
}

export type IncidentLossStatus = 'UNKNOWN' | 'ATTEMPT_ONLY' | 'MONEY_LOST_OR_OTP_SHARED'

export interface BankFreezeContact {
  bank_name: string
  toll_free: string
  freeze_steps: string
  official_portal: string
}

export interface ChakshuPacket {
  portal_name: string
  portal_url: string
  communication_medium: string
  suspect_numbers: string[]
  suspect_urls: string[]
  suspect_upi_ids: string[]
  screenshot_reminder: string
  incident_summary: string
  show_tafcop: boolean
  tafcop_note: string
}

export interface GoldenHourPacket {
  helpline_number: string
  ncrp_portal_url: string
  ncrp_category: string
  ncrp_sub_category: string
  rbi_5_day_rule_headline: string
  rbi_5_day_checklist: string[]
  containment_steps: string[]
  bank_contacts: BankFreezeContact[]
  copyable_ncrp_packet: string
}

export interface IncidentKit {
  loss_status: IncidentLossStatus
  primary_route: 'CHAKSHU_SAATHI' | 'GOLDEN_HOUR_1930'
  matched_pattern_id: string
  chakshu: ChakshuPacket
  golden_hour: GoldenHourPacket
}

export interface KavachVerdict {
  verdict: VerdictType
  confidence: number
  response_language: string
  headline: string
  reasons: string[]
  voice_script: string
  extracted: ExtractedMessage
  rule_result: RuleEngineResult
  read_result?: ReadResultSummary | null
  matched_patterns: MatchedPattern[]
  proactive_response: RbiProactiveResponse
  official_alternative?: OfficialAlternative | null
  incident_kit?: IncidentKit | null
  ncrp_draft: Ncrp1930Draft
  pipeline_mode: 'live_agent' | 'fallback_rules'
}

export interface StepEvent {
  step: 'read' | 'check' | 'judge' | 'action'
  status: 'pending' | 'running' | 'done'
  message: string
}

export interface HealthStatus {
  status: string
  privacy_mode: string
  live_ai_configured: boolean
  rbi_patterns_loaded: number
  models: {
    reader: string
    judge: string
    tts: string
  }
}
