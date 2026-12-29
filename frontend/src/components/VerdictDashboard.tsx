import { useState } from 'react'
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  Copy,
  ExternalLink,
  PhoneCall,
  ShieldAlert,
  ShieldCheck,
  Volume2,
  Loader2,
} from 'lucide-react'
import { fetchSpeechAudio } from '../api'
import type { UiStrings } from '../i18n'
import type { KavachVerdict } from '../types'

interface Props {
  result: KavachVerdict
  ui: UiStrings
}

const VERDICT_STYLES = {
  SCAM: {
    badge: 'bg-red-600 text-white border-red-400',
    card: 'border-red-500/40 bg-red-950/25',
    icon: ShieldAlert,
    label: 'SCAM',
  },
  SUSPICIOUS: {
    badge: 'bg-amber-500 text-slate-950 border-amber-300',
    card: 'border-amber-500/40 bg-amber-950/20',
    icon: AlertTriangle,
    label: 'SUSPICIOUS',
  },
  SAFE: {
    badge: 'bg-emerald-600 text-white border-emerald-400',
    card: 'border-emerald-500/40 bg-emerald-950/20',
    icon: ShieldCheck,
    label: 'SAFE',
  },
}

const SPEECH_LOCALE: Record<string, string> = {
  en: 'en-IN',
  hi: 'hi-IN',
  te: 'te-IN',
  ta: 'ta-IN',
  kn: 'kn-IN',
  ml: 'ml-IN',
  bn: 'bn-IN',
  mr: 'mr-IN',
  gu: 'gu-IN',
}

export function VerdictDashboard({ result, ui }: Props) {
  const [speaking, setSpeaking] = useState(false)
  const [audioNote, setAudioNote] = useState<string | null>(null)
  const [copied, setCopied] = useState(false)

  const style = VERDICT_STYLES[result.verdict]
  const VerdictIcon = style.icon

  async function handleReadAloud() {
    setSpeaking(true)
    setAudioNote(null)
    try {
      const blob = await fetchSpeechAudio(result.voice_script, result.response_language)
      const url = URL.createObjectURL(blob)
      const audio = new Audio(url)
      audio.onended = () => {
        URL.revokeObjectURL(url)
        setSpeaking(false)
      }
      audio.onerror = () => {
        URL.revokeObjectURL(url)
        setSpeaking(false)
      }
      await audio.play()
    } catch {
      // Graceful fallback to browser Web Speech API when Gemini TTS key is not configured
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel()
        const utter = new SpeechSynthesisUtterance(result.voice_script)
        utter.lang = SPEECH_LOCALE[result.response_language] ?? 'en-IN'
        utter.rate = 0.95
        utter.onend = () => setSpeaking(false)
        utter.onerror = () => setSpeaking(false)
        window.speechSynthesis.speak(utter)
        setAudioNote('Playing via browser voice (configure GEMINI_API_KEY for Gemini native Indian TTS).')
      } else {
        setAudioNote('Audio playback unavailable in this browser.')
        setSpeaking(false)
      }
    }
  }

  async function handleCopyDraft() {
    await navigator.clipboard.writeText(result.ncrp_draft.complaint_narrative)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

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

          <button
            type="button"
            onClick={handleReadAloud}
            disabled={speaking}
            className="inline-flex items-center gap-2 rounded-xl bg-amber-500 px-4 py-2.5 text-sm font-semibold text-slate-950 transition hover:bg-amber-400 disabled:opacity-60"
          >
            {speaking ? <Loader2 className="h-4 w-4 animate-spin" /> : <Volume2 className="h-4 w-4" />}
            {speaking ? ui.playingAudio : ui.readAloud}
          </button>
        </div>

        <p className="mt-4 rounded-xl bg-slate-900/60 p-3.5 text-sm leading-relaxed text-slate-200">
          {result.voice_script}
        </p>
        {audioNote && <p className="mt-2 text-xs text-amber-300/90">{audioNote}</p>}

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

      {/* Two-Column Details: Why + Proactive RBI Response */}
      <div className="grid gap-6 md:grid-cols-2">
        {/* Why */}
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

        {/* Proactive RBI Response */}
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

      {/* Pre-filled 1930 & cybercrime.gov.in Complaint */}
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
    </section>
  )
}
