import { useEffect, useRef, useState } from 'react'
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Copy,
  ExternalLink,
  PhoneCall,
  ShieldAlert,
  ShieldCheck,
  Users,
} from 'lucide-react'
import { notifyGuardian } from '../api'
import type { UiStrings } from '../i18n'
import type { IncidentLossStatus, KavachVerdict } from '../types'
import { AudioExplainerBar } from './AudioExplainerBar'
import { ChakshuTafcopKit } from './ChakshuTafcopKit'
import { GoldenHourEmergencyKit } from './GoldenHourEmergencyKit'
import { LossTriagePrompt } from './LossTriagePrompt'
import { OfficialAlternativeCard } from './OfficialAlternativeCard'

interface Props {
  result: KavachVerdict
  ui: UiStrings
  elderView?: boolean
}

const LOCALIZED_SCAM_BADGE: Record<string, Record<'SCAM' | 'SUSPICIOUS' | 'SAFE', string>> = {
  en: { SCAM: 'SCAM — DO NOT PAY', SUSPICIOUS: 'SUSPICIOUS — VERIFY FIRST', SAFE: 'SAFE' },
  hi: { SCAM: 'खतरा (SCAM) — पैसे न भेजें', SUSPICIOUS: 'संदिग्ध — पहले जांचें', SAFE: 'सुरक्षित (SAFE)' },
  te: { SCAM: 'మోసం (SCAM) — డబ్బు పంపవద్దు', SUSPICIOUS: 'అనుమానాస్పదం — నిర్ధారించుకోండి', SAFE: 'సురక్షితం (SAFE)' },
  ta: { SCAM: 'மோசடி (SCAM) — பணம் அனுப்பாதீர்', SUSPICIOUS: 'சந்தேகம் — சரிபார்க்கவும்', SAFE: 'பாதுகாப்பு (SAFE)' },
  kn: { SCAM: 'ಮೋಸ (SCAM) — ಹಣ ಕಳುಹಿಸಬೇಡಿ', SUSPICIOUS: 'ಅನುಮಾನಾಸ್ಪದ', SAFE: 'ಸುರಕ್ಷಿತ (SAFE)' },
  ml: { SCAM: 'തട്ടിപ്പ് (SCAM) — പണം അയക്കരുത്', SUSPICIOUS: 'സംശയാസ്പദം', SAFE: 'സുരക്ഷിതം (SAFE)' },
  bn: { SCAM: 'প্রতারণা (SCAM) — টাকা পাঠাবেন না', SUSPICIOUS: 'সন্দেহজনক', SAFE: 'নিরাপদ (SAFE)' },
  mr: { SCAM: 'फसवणूक (SCAM) — पैसे पाठवू नका', SUSPICIOUS: 'संशयास्पद', SAFE: 'सुरक्षित (SAFE)' },
  gu: { SCAM: 'છેતરપિંડી (SCAM) — પૈસા ન મોકલો', SUSPICIOUS: 'શંકાસ્પદ', SAFE: 'સુરક્ષિત (SAFE)' },
}

const VERDICT_STYLES = {
  SCAM: {
    badge: 'bg-red-600 text-white border-red-400',
    card: 'border-red-500/50 bg-red-950/35',
    icon: ShieldAlert,
    label: 'SCAM',
  },
  SUSPICIOUS: {
    badge: 'bg-amber-500 text-slate-950 border-amber-300',
    card: 'border-amber-500/50 bg-amber-950/25',
    icon: AlertTriangle,
    label: 'SUSPICIOUS',
  },
  SAFE: {
    badge: 'bg-emerald-600 text-white border-emerald-400',
    card: 'border-emerald-500/40 bg-emerald-950/25',
    icon: ShieldCheck,
    label: 'SAFE',
  },
}

export function VerdictDashboard({ result, ui, elderView = false }: Props) {
  const [copied, setCopied] = useState(false)
  const [guardianNotified, setGuardianNotified] = useState(false)
  const notifiedKeyRef = useRef<string>('')
  const [lossStatus, setLossStatus] = useState<IncidentLossStatus>(
    result.incident_kit?.loss_status ??
      (result.extracted.already_paid ? 'MONEY_LOST_OR_OTP_SHARED' : 'ATTEMPT_ONLY'),
  )

  const matchedPatternId = result.incident_kit?.matched_pattern_id ?? 'other_scam'
  const categoryTitle = result.matched_patterns[0]?.pattern_name ?? 'Suspected Financial Scam'
  // Strictly redacted category-only WhatsApp share text (zero raw SMS, phones, UPIs, or URLs)
  const redactedFamilyText = `Kavach Warning: A high-confidence '${categoryTitle}' scam was just detected on my phone. Please call me right now to double-check before I transfer any money or share any code.`
  const familyShareUrl = `https://wa.me/?text=${encodeURIComponent(redactedFamilyText)}`

  useEffect(() => {
    const token = localStorage.getItem('kavach_guardian_token')
    const key = `${result.verdict}:${matchedPatternId}:${result.headline}`
    if (token && result.verdict === 'SCAM' && notifiedKeyRef.current !== key) {
      notifiedKeyRef.current = key
      void notifyGuardian(token, result.verdict, matchedPatternId).then((r) => {
        if (r.sent) setGuardianNotified(true)
      })
    }
  }, [matchedPatternId, result.headline, result.verdict])

  const style = VERDICT_STYLES[result.verdict]
  const VerdictIcon = style.icon
  const localizedBanner =
    (LOCALIZED_SCAM_BADGE[result.response_language] ?? LOCALIZED_SCAM_BADGE.en)[result.verdict]

  async function handleCopyDraft() {
    await navigator.clipboard.writeText(result.ncrp_draft.complaint_narrative)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  // ==================== ELDER VIEW (Low-Literacy, High-Contrast, Auto-Audio) ====================
  if (elderView) {
    return (
      <section className="space-y-5">
        <div className={`rounded-2xl border-2 p-6 shadow-2xl space-y-5 ${style.card}`}>
          <div className={`flex items-center gap-3 rounded-xl border px-4 py-3 text-xl font-extrabold sm:text-2xl ${style.badge}`}>
            <VerdictIcon className="h-8 w-8 shrink-0" />
            <span>{localizedBanner}</span>
          </div>

          <h2 className="text-xl font-bold leading-snug text-white sm:text-2xl">{result.headline}</h2>

          <AudioExplainerBar
            text={result.voice_script}
            language={result.response_language}
            labelPlay={ui.readAloud}
            labelPlaying={ui.playingAudio}
            autoPlay={result.verdict !== 'SAFE'}
            large
          />

          <p className="rounded-xl bg-slate-950/70 p-4 text-lg leading-relaxed text-slate-100">
            {result.voice_script}
          </p>

          {result.read_result?.decoded_qrs && result.read_result.decoded_qrs.length > 0 && (
            <div className="rounded-xl border-2 border-red-400 bg-red-950/70 p-4 text-lg font-semibold text-red-100">
              Scanning a QR code sends money; it NEVER receives money.
              {result.read_result.decoded_qrs[0].payee_vpa && (
                <p className="mt-1 font-mono text-base text-amber-300">
                  Payee: {result.read_result.decoded_qrs[0].payee_vpa}
                  {result.read_result.decoded_qrs[0].amount ? ` · ₹${result.read_result.decoded_qrs[0].amount}` : ''}
                </p>
              )}
            </div>
          )}

          <div className="space-y-3">
            <h3 className="text-lg font-bold text-amber-300">{ui.doNowTitle}</h3>
            <ol className="space-y-3 text-lg text-white">
              {result.proactive_response.do_now_steps.slice(0, 3).map((step, i) => (
                <li key={i} className="flex items-start gap-3">
                  <CheckCircle2 className="mt-1 h-6 w-6 shrink-0 text-emerald-400" />
                  <span>{step}</span>
                </li>
              ))}
            </ol>
          </div>

          {result.verdict !== 'SAFE' && (
            <div className="space-y-3">
              <a
                href="tel:1930"
                className="flex w-full items-center justify-center gap-3 rounded-2xl bg-red-600 px-6 py-4 text-xl font-extrabold text-white shadow-xl hover:bg-red-500"
              >
                <PhoneCall className="h-6 w-6" />
                Call 1930 Cyber Crime Helpline
              </a>
              <a
                href={familyShareUrl}
                target="_blank"
                rel="noreferrer"
                className="flex w-full items-center justify-center gap-3 rounded-2xl border-2 border-emerald-400 bg-emerald-700 px-6 py-4 text-lg font-extrabold text-white shadow-xl hover:bg-emerald-600"
              >
                <Users className="h-6 w-6" />
                Alert Family Member on WhatsApp (Private)
              </a>
              {guardianNotified && (
                <p className="text-center text-sm font-semibold text-emerald-300">
                  Metadata-only Guardian alert sent (category &amp; time only — zero message details).
                </p>
              )}
            </div>
          )}
        </div>

        {result.official_alternative && (
          <OfficialAlternativeCard card={result.official_alternative} large />
        )}
      </section>
    )
  }

  // ==================== STANDARD FULL VIEW ====================
  return (
    <section className="space-y-6">
      {/* Main Verdict Banner */}
      <div className={`rounded-2xl border p-6 shadow-xl ${style.card}`}>
        <div className="flex flex-wrap items-start justify-between gap-4">
          <div className="space-y-2">
            <div className="flex flex-wrap items-center gap-3">
              <span
                className={`inline-flex items-center gap-2 rounded-lg border px-3.5 py-1.5 text-sm font-bold tracking-wider ${style.badge}`}
              >
                <VerdictIcon className="h-4 w-4" />
                {style.label}
              </span>
              <span className="text-sm font-medium text-slate-300">
                Confidence: <strong className="text-white">{result.confidence}%</strong>
              </span>
              <span className="rounded-full bg-slate-800/80 px-2.5 py-0.5 text-xs text-slate-300">
                Detected: {result.extracted.detected_language}
              </span>
              {result.pipeline_mode === 'fallback_rules' && (
                <span className="rounded-full border border-amber-500/40 bg-amber-500/10 px-2.5 py-0.5 text-xs text-amber-300">
                  Deterministic RBI Rule Mode
                </span>
              )}
            </div>
            <h2 className="text-xl font-bold text-white sm:text-2xl">{result.headline}</h2>
          </div>

          <AudioExplainerBar
            text={result.voice_script}
            language={result.response_language}
            labelPlay={ui.readAloud}
            labelPlaying={ui.playingAudio}
          />
        </div>

        <p className="mt-4 rounded-xl bg-slate-900/60 p-3.5 text-sm leading-relaxed text-slate-200">
          {result.voice_script}
        </p>

        {result.verdict !== 'SAFE' && (
          <div className="mt-4 flex flex-wrap items-center gap-3">
            <a
              href={familyShareUrl}
              target="_blank"
              rel="noreferrer"
              className="inline-flex items-center gap-2 rounded-xl border border-emerald-400/60 bg-emerald-600/20 px-4 py-2 text-xs font-bold text-emerald-200 transition hover:bg-emerald-600/35"
            >
              <Users className="h-4 w-4" />
              Alert Family Member (Redacted WhatsApp Share)
            </a>
            {guardianNotified && (
              <span className="rounded-full border border-emerald-500/40 bg-emerald-500/15 px-3 py-1 text-xs font-medium text-emerald-300">
                Guardian Notified (Metadata Only)
              </span>
            )}
          </div>
        )}

        {result.read_result?.decoded_qrs && result.read_result.decoded_qrs.length > 0 && (
          <div className="mt-4 rounded-xl border border-red-500/50 bg-red-950/50 p-4 text-sm text-red-100 space-y-1">
            <p className="font-bold text-red-300">
              Decoded QR Code Warning — Scanning a QR code sends money; it never receives money.
            </p>
            {result.read_result.decoded_qrs.map((qr, i) => (
              <p key={i} className="text-xs font-mono text-red-200">
                {qr.is_upi_pay
                  ? `UPI Payee: ${qr.payee_vpa || 'unknown'}${qr.amount ? ` | Pre-filled Amount: ₹${qr.amount}` : ''}${qr.payee_name ? ` | Name: ${qr.payee_name}` : ''}`
                  : `Decoded QR Payload: ${qr.raw_payload}`}
              </p>
            ))}
          </div>
        )}
      </div>

      {/* Zero-Trust Official Alternative Card directly below verdict */}
      {result.official_alternative && (
        <OfficialAlternativeCard card={result.official_alternative} />
      )}

      {/* Two-Column Details: Why + Proactive RBI Response */}
      <div className="grid gap-6 md:grid-cols-2">
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
          <h3 className="text-base font-semibold text-amber-400">{ui.whyTitle}</h3>
          <ul className="space-y-2.5 text-sm text-slate-200">
            {result.reasons.map((reason, idx) => (
              <li key={idx} className="flex items-start gap-2.5">
                <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-amber-400" />
                <span>{reason}</span>
              </li>
            ))}
          </ul>

          {result.rule_result.flags.length > 0 && (
            <div className="pt-2 border-t border-slate-800 space-y-2">
              <p className="text-xs font-semibold uppercase tracking-wider text-slate-400">
                Deterministic Rule Signals (Risk Score {result.rule_result.risk_score}/100)
              </p>
              <div className="flex flex-wrap gap-2">
                {result.rule_result.flags.map((flag) => (
                  <span
                    key={flag.code}
                    title={flag.detail}
                    className={`rounded-md px-2.5 py-1 text-xs font-medium ${
                      flag.severity === 'CRITICAL'
                        ? 'bg-red-500/20 text-red-300 border border-red-500/30'
                        : flag.severity === 'HIGH'
                          ? 'bg-amber-500/20 text-amber-300 border border-amber-500/30'
                          : 'bg-slate-800 text-slate-300 border border-slate-700'
                    }`}
                  >
                    {flag.title}
                  </span>
                ))}
              </div>
            </div>
          )}
        </div>

        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-4">
          <h3 className="text-base font-semibold text-amber-400">{ui.doNowTitle}</h3>
          <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 p-3.5 text-sm text-amber-100">
            <p className="font-semibold text-amber-300 mb-1">
              {result.proactive_response.should_reply_to_sender
                ? 'Safe Suggested Reply:'
                : 'RBI Guidance — Do Not Engage:'}
            </p>
            <p>{result.proactive_response.recommended_reply}</p>
          </div>

          <ol className="space-y-2 text-sm text-slate-200">
            {result.proactive_response.do_now_steps.map((step, i) => (
              <li key={i} className="flex items-start gap-2.5">
                <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-400" />
                <span>{step}</span>
              </li>
            ))}
          </ol>
        </div>
      </div>

      {/* Matched RBI BE(A)WARE Guidelines */}
      {result.matched_patterns.length > 0 && (
        <div className="rounded-2xl border border-slate-800 bg-slate-900/70 p-5 space-y-3">
          <div className="flex items-center gap-2 text-amber-400">
            <BookOpen className="h-4 w-4" />
            <h3 className="text-base font-semibold">{ui.rbiTitle}</h3>
          </div>
          <div className="grid gap-3 sm:grid-cols-2">
            {result.matched_patterns.map((p) => (
              <div key={p.pattern_id} className="rounded-xl border border-slate-800 bg-slate-950/60 p-3.5 space-y-1">
                <p className="text-sm font-semibold text-white">{p.pattern_name}</p>
                <p className="text-xs font-medium text-amber-400">{p.rbi_section}</p>
                <p className="text-xs text-slate-300 leading-relaxed">{p.rbi_precaution}</p>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Smart Post-Verdict Routing Kit (1930 + RBI 5-day vs. Sanchar Saathi Chakshu + TAFCOP) */}
      {result.incident_kit && result.verdict !== 'SAFE' ? (
        <div className="space-y-4">
          <LossTriagePrompt status={lossStatus} onChange={setLossStatus} />
          {lossStatus === 'MONEY_LOST_OR_OTP_SHARED' ? (
            <GoldenHourEmergencyKit packet={result.incident_kit.golden_hour} />
          ) : (
            <ChakshuTafcopKit packet={result.incident_kit.chakshu} />
          )}
        </div>
      ) : (
        <div className="rounded-2xl border border-slate-700 bg-slate-900/90 p-5 space-y-4">
          <div className="flex flex-wrap items-center justify-between gap-3">
            <div>
              <h3 className="text-base font-semibold text-white">{ui.ncrpTitle}</h3>
              <p className="text-xs text-slate-400">
                {result.ncrp_draft.incident_category} · {result.ncrp_draft.incident_sub_category}
              </p>
            </div>
            <div className="flex flex-wrap gap-2">
              <a
                href="tel:1930"
                className="inline-flex items-center gap-1.5 rounded-lg bg-red-600 px-3 py-1.5 text-xs font-semibold text-white hover:bg-red-500"
              >
                <PhoneCall className="h-3.5 w-3.5" />
                Call 1930
              </a>
              <a
                href={result.ncrp_draft.portal_url}
                target="_blank"
                rel="noreferrer"
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-600 bg-slate-800 px-3 py-1.5 text-xs font-semibold text-slate-100 hover:bg-slate-700"
              >
                cybercrime.gov.in
                <ExternalLink className="h-3.5 w-3.5" />
              </a>
              <button
                type="button"
                onClick={handleCopyDraft}
                className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 px-3 py-1.5 text-xs font-semibold text-slate-950 hover:bg-amber-400"
              >
                <Copy className="h-3.5 w-3.5" />
                {copied ? ui.copied : ui.copyDraft}
              </button>
            </div>
          </div>

          <div className="rounded-xl border border-amber-500/30 bg-amber-500/10 px-3.5 py-2.5 text-xs font-medium text-amber-200">
            {result.ncrp_draft.urgency_banner}
          </div>

          <pre className="whitespace-pre-wrap rounded-xl border border-slate-800 bg-slate-950 p-4 font-mono text-xs leading-relaxed text-slate-200">
            {result.ncrp_draft.complaint_narrative}
          </pre>

          <p className="text-xs text-slate-400">{result.ncrp_draft.rbi_zero_liability_note}</p>
        </div>
      )}
    </section>
  )
}
