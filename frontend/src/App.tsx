import { useEffect, useRef, useState } from 'react'
import {
  CheckCircle2,
  Eye,
  FileImage,
  Globe,
  Loader2,
  Lock,
  MessageSquareText,
  Mic,
  PhoneCall,
  Radio,
  Shield,
  ShieldAlert,
  Square,
  Upload,
  Users,
  X,
} from 'lucide-react'
import { analyzeMessageStream, analyzeThread, fetchHealth } from './api'
import { GuardianPairingModal } from './components/GuardianPairingModal'
import { VerdictDashboard } from './components/VerdictDashboard'
import { useLiveCallGuard } from './hooks/useLiveCallGuard'
import { getUiStrings, LANGUAGES, SAMPLE_MESSAGES } from './i18n'
import type { HealthStatus, KavachVerdict, StepEvent } from './types'

type TabMode = 'text' | 'image' | 'audio' | 'live_call'

export default function App() {
  const [lang, setLang] = useState<string>(() => localStorage.getItem('kavach_pref_lang') || 'en')
  const [elderView, setElderView] = useState<boolean>(() => localStorage.getItem('kavach_elder_view') === 'true')
  const [guardianOpen, setGuardianOpen] = useState(false)
  const [guardianToken, setGuardianToken] = useState<string>(() => localStorage.getItem('kavach_guardian_token') || '')
  const [guardianLabel, setGuardianLabel] = useState<string>(() => localStorage.getItem('kavach_guardian_label') || 'Family Guardian')
  const [tab, setTab] = useState<TabMode>('text')
  const [text, setText] = useState('')
  const [file, setFile] = useState<File | null>(null)
  const [screenshots, setScreenshots] = useState<File[]>([])
  const [previewUrl, setPreviewUrl] = useState<string | null>(null)
  const [alreadyPaid, setAlreadyPaid] = useState(false)
  const liveCall = useLiveCallGuard()

  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [steps, setSteps] = useState<Record<string, StepEvent>>({})
  const [result, setResult] = useState<KavachVerdict | null>(null)
  const [health, setHealth] = useState<HealthStatus | null>(null)

  // Voice recording state
  const [recording, setRecording] = useState(false)
  const recorderRef = useRef<MediaRecorder | null>(null)
  const chunksRef = useRef<Blob[]>([])

  const ui = getUiStrings(lang)

  useEffect(() => {
    localStorage.setItem('kavach_pref_lang', lang)
  }, [lang])

  useEffect(() => {
    localStorage.setItem('kavach_elder_view', String(elderView))
  }, [elderView])

  useEffect(() => {
    fetchHealth()
      .then(setHealth)
      .catch(() => setHealth(null))
  }, [])

  useEffect(() => {
    return () => {
      if (previewUrl) URL.revokeObjectURL(previewUrl)
    }
  }, [previewUrl])

  function handleFileSelect(selected: File | null) {
    if (previewUrl) URL.revokeObjectURL(previewUrl)
    setFile(selected)
    if (selected && selected.type.startsWith('image/')) {
      setPreviewUrl(URL.createObjectURL(selected))
    } else {
      setPreviewUrl(null)
    }
  }

  async function toggleRecording() {
    if (recording) {
      recorderRef.current?.stop()
      setRecording(false)
      return
    }
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const recorder = new MediaRecorder(stream)
      chunksRef.current = []
      recorder.ondataavailable = (e) => {
        if (e.data.size > 0) chunksRef.current.push(e.data)
      }
      recorder.onstop = () => {
        const blob = new Blob(chunksRef.current, { type: 'audio/webm' })
        const recordedFile = new File([blob], 'voice-note.webm', { type: 'audio/webm' })
        handleFileSelect(recordedFile)
        stream.getTracks().forEach((t) => t.stop())
      }
      recorderRef.current = recorder
      recorder.start()
      setRecording(true)
    } catch {
      setError('Microphone access was denied. You can upload an audio file instead.')
    }
  }

  function handleScreenshotsSelect(selectedList: FileList | null) {
    if (!selectedList) return
    const next = Array.from(selectedList).slice(0, 5)
    setScreenshots(next)
    handleFileSelect(next[0] ?? null)
  }

  async function loadSampleScreenshots(urls: string[]) {
    setError(null)
    try {
      const loaded = await Promise.all(
        urls.map(async (u) => {
          const res = await fetch(u)
          const blob = await res.blob()
          const name = u.split('/').pop() || 'sample.png'
          return new File([blob], name, { type: blob.type || 'image/png' })
        }),
      )
      setScreenshots(loaded)
      handleFileSelect(loaded[0] ?? null)
    } catch {
      setError('Could not load sample screenshot.')
    }
  }

  async function loadSampleAudio(url: string) {
    setError(null)
    try {
      const res = await fetch(url)
      const blob = await res.blob()
      const name = url.split('/').pop() || 'sample.mp3'
      handleFileSelect(new File([blob], name, { type: blob.type || 'audio/mpeg' }))
    } catch {
      setError('Could not load sample voice note.')
    }
  }

  async function handleAnalyze(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    setResult(null)

    if (tab === 'text' && !text.trim()) {
      setError('Please paste an SMS, WhatsApp message, or payment link to check.')
      return
    }
    if (tab === 'image' && screenshots.length === 0) {
      setError('Please upload 1 to 5 screenshots first.')
      return
    }
    if (tab === 'audio' && !file) {
      setError('Please upload or record a voice note first.')
      return
    }

    setLoading(true)
    setSteps({
      read: { step: 'read', status: 'running', message: 'Reading input...' },
      check: { step: 'check', status: 'pending', message: 'Waiting for rules...' },
      judge: { step: 'judge', status: 'pending', message: 'Waiting for RBI Judge...' },
    })

    try {
      if (tab === 'image' && screenshots.length > 1) {
        const threadData = new FormData()
        threadData.append('response_language', lang)
        threadData.append('already_paid', String(alreadyPaid))
        screenshots.forEach((img) => threadData.append('files', img))
        if (text.trim()) threadData.append('messages', text.trim())
        const verdict = await analyzeThread(threadData)
        setSteps({
          read: { step: 'read', status: 'done', message: `Analyzed ${screenshots.length} chronological screenshots.` },
          check: { step: 'check', status: 'done', message: 'QR & multi-turn escalation rules complete.' },
          judge: { step: 'judge', status: 'done', message: `Verdict ready: ${verdict.verdict}` },
        })
        setResult(verdict)
      } else {
        const formData = new FormData()
        formData.append('response_language', lang)
        formData.append('preferred_output_language', lang)
        formData.append('already_paid', String(alreadyPaid))
        if (text.trim()) formData.append('text', text.trim())
        if (tab === 'image' && screenshots[0]) formData.append('file', screenshots[0])
        if (tab === 'audio' && file) formData.append('file', file)

        const verdict = await analyzeMessageStream(formData, (ev) => {
          setSteps((prev) => ({ ...prev, [ev.step]: ev }))
        })
        setSteps((prev) => ({
          read:
            prev.read.status === 'done'
              ? prev.read
              : {
                  step: 'read',
                  status: 'done',
                  message: `Detected ${verdict.extracted.detected_language}; extracted entities.`,
                },
          check:
            prev.check.status === 'done'
              ? prev.check
              : {
                  step: 'check',
                  status: 'done',
                  message: `RBI BE(A)WARE rule check complete (${verdict.rule_result.flags.length} flags).`,
                },
          judge: {
            step: 'judge',
            status: 'done',
            message: `Verdict ready: ${verdict.verdict}`,
          },
        }))
        setResult(verdict)
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Something went wrong')
    } finally {
      setLoading(false)
    }
  }

  return (
    <div className="min-h-screen bg-[#0B1526] text-slate-100">
      {/* Header */}
      <header className="border-b border-slate-800/80 bg-[#0B1526]/90 backdrop-blur sticky top-0 z-10">
        <div className="mx-auto flex max-w-5xl items-center justify-between gap-4 px-4 py-3.5">
          <div className="flex min-w-0 flex-1 items-center gap-3">
            <div className="flex h-10 w-10 shrink-0 items-center justify-center rounded-xl bg-amber-500/15 border border-amber-500/40 text-amber-400">
              <Shield className="h-5 w-5" />
            </div>
            <div className="min-w-0">
              <h1 className="text-lg font-bold tracking-tight text-white">
                Kavach <span className="text-amber-400">· AI for Bharat</span>
              </h1>
              <p className="text-xs text-slate-400 leading-snug">{ui.tagline}</p>
            </div>
          </div>

          <div className="flex shrink-0 items-center gap-2">
            <button
              type="button"
              onClick={() => setGuardianOpen(true)}
              title="Pair Family Guardian (Metadata-Only Alerts)"
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
                guardianToken
                  ? 'border-emerald-400 bg-emerald-600/20 text-emerald-200'
                  : 'border-slate-700 bg-slate-900 text-slate-200 hover:border-amber-400'
              }`}
            >
              <Users className="h-3.5 w-3.5" />
              <span className="hidden md:inline">{guardianToken ? 'Guardian On' : 'Guardian'}</span>
            </button>
            <button
              type="button"
              onClick={() => setElderView((v) => !v)}
              aria-pressed={elderView}
              className={`inline-flex items-center gap-1.5 rounded-xl border px-3 py-1.5 text-xs font-semibold transition ${
                elderView
                  ? 'border-amber-400 bg-amber-500 text-slate-950'
                  : 'border-slate-700 bg-slate-900 text-slate-200 hover:border-amber-400'
              }`}
            >
              <Eye className="h-3.5 w-3.5" />
              <span className="hidden sm:inline">Elder View</span>
            </button>
            <div className="flex items-center gap-2 rounded-xl border border-slate-700 bg-slate-900 px-2.5 py-1.5">
              <Globe className="h-4 w-4 text-amber-400" />
              <select
                aria-label="Response language"
                value={lang}
                onChange={(e) => setLang(e.target.value)}
                className="bg-transparent text-sm font-medium text-white outline-none cursor-pointer"
              >
                {LANGUAGES.map((l) => (
                  <option key={l.code} value={l.code} className="bg-slate-900 text-white">
                    {l.native} ({l.label})
                  </option>
                ))}
              </select>
            </div>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-5xl space-y-6 px-4 py-8">
        {/* Privacy & Status Strip */}
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-slate-800 bg-slate-900/50 px-4 py-2.5 text-xs text-slate-300">
          <span className="inline-flex items-center gap-2">
            <Lock className="h-3.5 w-3.5 text-emerald-400" />
            {ui.privacyBadge}
          </span>
          {health && (
            <span className="text-slate-400">
              RBI Patterns: <strong className="text-slate-200">{health.rbi_patterns_loaded}</strong> · Mode:{' '}
              <strong className={health.live_ai_configured ? 'text-emerald-400' : 'text-amber-400'}>
                {health.live_ai_configured ? 'Live Gemini + Antigravity' : 'Deterministic RBI Rules (add GEMINI_API_KEY for full AI)'}
              </strong>
            </span>
          )}
        </div>

        {/* Input Card */}
        <form
          onSubmit={handleAnalyze}
          className="rounded-2xl border border-slate-800 bg-slate-900/70 p-6 shadow-xl space-y-5"
        >
          <div className="flex flex-wrap items-center justify-between gap-3">
            <h2 className="text-base font-semibold text-white">{ui.forwardTitle}</h2>
            <div className="inline-flex flex-wrap rounded-xl border border-slate-800 bg-slate-950 p-1">
              {(
                [
                  { id: 'text', label: ui.tabText, icon: MessageSquareText },
                  { id: 'image', label: `${ui.tabScreenshot} (1-5)`, icon: FileImage },
                  { id: 'audio', label: ui.tabAudio, icon: Mic },
                  { id: 'live_call', label: 'Live Call Guard', icon: Radio },
                ] as const
              ).map((item) => {
                const Icon = item.icon
                const active = tab === item.id
                return (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => {
                      setTab(item.id)
                      setError(null)
                    }}
                    className={`inline-flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-semibold transition ${
                      active ? 'bg-amber-500 text-slate-950' : 'text-slate-300 hover:text-white'
                    }`}
                  >
                    <Icon className="h-3.5 w-3.5" />
                    {item.label}
                  </button>
                )
              })}
            </div>
          </div>

          {tab === 'text' && (
            <div className="space-y-3">
              <textarea
                rows={4}
                value={text}
                onChange={(e) => setText(e.target.value)}
                placeholder={ui.placeholder}
                className="w-full rounded-xl border border-slate-700 bg-slate-950 p-4 text-sm text-white placeholder-slate-500 outline-none focus:border-amber-400"
              />
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs text-slate-400">{ui.samplesLabel}</span>
                {SAMPLE_MESSAGES.map((s) => (
                  <button
                    key={s.label}
                    type="button"
                    onClick={() => setText(s.text)}
                    className="rounded-lg border border-slate-700 bg-slate-800/80 px-2.5 py-1 text-xs text-slate-200 transition hover:border-amber-400 hover:text-amber-300"
                  >
                    <span className="mr-1 font-bold text-amber-400">{s.langTag}</span>
                    {s.label}
                  </button>
                ))}
              </div>
            </div>
          )}

          {tab === 'image' && (
            <div className="space-y-3">
              <label className="flex cursor-pointer flex-col items-center justify-center rounded-xl border-2 border-dashed border-slate-700 bg-slate-950/70 p-8 text-center transition hover:border-amber-400">
                <Upload className="mb-2 h-8 w-8 text-amber-400" />
                <p className="text-sm font-medium text-white">
                  {screenshots.length > 0
                    ? `${screenshots.length} screenshot(s) selected: ${screenshots.map((s, i) => `${i + 1}. ${s.name}`).join(', ')}`
                    : 'Click to upload 1–5 chronological screenshots (WhatsApp, SMS, UPI QR)'}
                </p>
                <p className="mt-1 text-xs text-slate-400">
                  Decodes embedded UPI QR codes automatically · Processed strictly in RAM
                </p>
                <input
                  type="file"
                  multiple
                  accept="image/png,image/jpeg,image/webp"
                  className="hidden"
                  onChange={(e) => handleScreenshotsSelect(e.target.files)}
                />
                {previewUrl && (
                  <img
                    src={previewUrl}
                    alt="Uploaded screenshot preview"
                    className="mt-4 max-h-56 rounded-lg border border-slate-700 object-contain"
                  />
                )}
              </label>
              <div className="flex flex-wrap items-center gap-2">
                <span className="text-xs text-slate-400">Try sample screenshots:</span>
                <button
                  type="button"
                  onClick={() => loadSampleScreenshots(['/samples/sample_olx_qr_scam.png'])}
                  className="rounded-lg border border-slate-700 bg-slate-800/80 px-2.5 py-1 text-xs text-slate-200 transition hover:border-amber-400 hover:text-amber-300"
                >
                  <span className="mr-1 font-bold text-amber-400">QR</span>
                  OLX UPI QR Scam (₹15,000)
                </button>
                <button
                  type="button"
                  onClick={() =>
                    loadSampleScreenshots([
                      '/samples/sample_telegram_turn1.png',
                      '/samples/sample_telegram_turn2.png',
                    ])
                  }
                  className="rounded-lg border border-slate-700 bg-slate-800/80 px-2.5 py-1 text-xs text-slate-200 transition hover:border-amber-400 hover:text-amber-300"
                >
                  <span className="mr-1 font-bold text-amber-400">2-Turn</span>
                  Telegram Grooming Thread
                </button>
              </div>
            </div>
          )}

          {tab === 'live_call' && (
            <div className="flex flex-col items-center justify-center gap-4 rounded-xl border-2 border-dashed border-amber-500/40 bg-slate-950/70 p-8 text-center">
              <PhoneCall className={`h-9 w-9 ${liveCall.listening ? 'animate-pulse text-red-400' : 'text-amber-400'}`} />
              <div className="space-y-1">
                <p className="text-sm font-semibold text-white">Speakerphone Guard (Live Call Protection)</p>
                <p className="text-xs text-slate-400 max-w-md">
                  Put a suspicious call on speakerphone and tap Listen. Kavach screens rolling 10-second audio windows strictly in RAM and alerts immediately on Digital Arrest, OTP, or AnyDesk cues.
                </p>
              </div>
              <button
                type="button"
                onClick={liveCall.listening ? liveCall.stop : liveCall.start}
                className={`inline-flex items-center gap-2 rounded-xl px-5 py-2.5 text-sm font-bold transition ${
                  liveCall.listening
                    ? 'bg-red-600 text-white hover:bg-red-500'
                    : 'bg-amber-500 text-slate-950 hover:bg-amber-400'
                }`}
              >
                {liveCall.listening ? <Square className="h-4 w-4" /> : <Radio className="h-4 w-4" />}
                {liveCall.listening ? 'Stop Listening' : 'Start Speakerphone Guard'}
              </button>
              <div className="flex flex-wrap items-center justify-center gap-2 pt-2 border-t border-slate-800 w-full">
                <span className="text-xs text-slate-400">Test Live Call Guard (WS):</span>
                <button
                  type="button"
                  onClick={() =>
                    liveCall.simulateChunk(
                      'CBI Cyber Cell se bol raha hoon, call mat kaatna, digital arrest warrant issue hua hai.',
                    )
                  }
                  className="rounded-lg border border-red-500/40 bg-red-950/40 px-2.5 py-1 text-xs font-medium text-red-200 hover:bg-red-900/60"
                >
                  Simulate: CBI Digital Arrest Scam
                </button>
                <button
                  type="button"
                  onClick={() =>
                    liveCall.simulateChunk(
                      'Customer care speaking: please download AnyDesk from Play Store and tell me the 9 digit code.',
                    )
                  }
                  className="rounded-lg border border-amber-500/40 bg-amber-950/40 px-2.5 py-1 text-xs font-medium text-amber-200 hover:bg-amber-900/60"
                >
                  Simulate: AnyDesk Support Scam
                </button>
                <button
                  type="button"
                  onClick={() =>
                    liveCall.simulateChunk('Hello mom, I am reaching home in 15 minutes, keep dinner ready.')
                  }
                  className="rounded-lg border border-emerald-500/40 bg-emerald-950/40 px-2.5 py-1 text-xs font-medium text-emerald-200 hover:bg-emerald-900/60"
                >
                  Simulate: Safe Family Call
                </button>
              </div>
              {liveCall.alert && (
                <p className="text-xs font-medium text-amber-300">{liveCall.alert.banner_text}</p>
              )}
              {liveCall.error && <p className="text-xs text-red-400">{liveCall.error}</p>}
            </div>
          )}

          {tab === 'audio' && (
            <div className="flex flex-col items-center justify-center gap-4 rounded-xl border-2 border-dashed border-slate-700 bg-slate-950/70 p-8 text-center">
              <div className="flex flex-wrap items-center gap-3">
                <button
                  type="button"
                  onClick={toggleRecording}
                  className={`inline-flex items-center gap-2 rounded-xl px-4 py-2.5 text-sm font-semibold transition ${
                    recording
                      ? 'bg-red-600 text-white hover:bg-red-500'
                      : 'bg-amber-500 text-slate-950 hover:bg-amber-400'
                  }`}
                >
                  {recording ? <Square className="h-4 w-4" /> : <Mic className="h-4 w-4" />}
                  {recording ? 'Stop Recording' : 'Record Voice Note'}
                </button>
                <label className="inline-flex cursor-pointer items-center gap-2 rounded-xl border border-slate-600 bg-slate-800 px-4 py-2.5 text-sm font-semibold text-white hover:bg-slate-700">
                  <Upload className="h-4 w-4" />
                  Upload Audio File
                  <input
                    type="file"
                    accept="audio/*"
                    className="hidden"
                    onChange={(e) => handleFileSelect(e.target.files?.[0] ?? null)}
                  />
                </label>
              </div>
              <p className="text-xs text-slate-400">
                {file ? `Selected audio: ${file.name}` : 'Supports MP3, WAV, OGG, M4A, WEBM voice notes in any Indian language'}
              </p>
              <div className="flex flex-wrap items-center justify-center gap-2 pt-2 border-t border-slate-800 w-full">
                <span className="text-xs text-slate-400">Try sample voice notes:</span>
                <button
                  type="button"
                  onClick={() => loadSampleAudio('/samples/sample_digital_arrest_hinglish.mp3')}
                  className="rounded-lg border border-slate-700 bg-slate-800/80 px-2.5 py-1 text-xs text-slate-200 transition hover:border-amber-400 hover:text-amber-300"
                >
                  <span className="mr-1 font-bold text-amber-400">Hinglish</span>
                  Digital Arrest Voice Note
                </button>
                <button
                  type="button"
                  onClick={() => loadSampleAudio('/samples/sample_electricity_telugu.mp3')}
                  className="rounded-lg border border-slate-700 bg-slate-800/80 px-2.5 py-1 text-xs text-slate-200 transition hover:border-amber-400 hover:text-amber-300"
                >
                  <span className="mr-1 font-bold text-amber-400">TE</span>
                  Electricity Disconnect Voice Note
                </button>
              </div>
            </div>
          )}

          <div className="flex flex-wrap items-center justify-between gap-4 pt-1">
            <label className="inline-flex cursor-pointer items-center gap-2.5 text-xs text-slate-300">
              <input
                type="checkbox"
                checked={alreadyPaid}
                onChange={(e) => setAlreadyPaid(e.target.checked)}
                className="h-4 w-4 rounded border-slate-600 accent-amber-500"
              />
              {ui.alreadyPaidLabel}
            </label>

            <button
              type="submit"
              disabled={loading}
              className="inline-flex items-center gap-2 rounded-xl bg-amber-500 px-6 py-3 text-sm font-bold text-slate-950 shadow-lg shadow-amber-500/20 transition hover:bg-amber-400 disabled:opacity-60"
            >
              {loading ? <Loader2 className="h-4 w-4 animate-spin" /> : <Shield className="h-4 w-4" />}
              {loading ? ui.checkingButton : ui.checkButton}
            </button>
          </div>
        </form>

        {/* Live 3-Step Pipeline Progress */}
        {(loading || Object.keys(steps).length > 0) && (
          <div className="grid gap-3 sm:grid-cols-3">
            {(
              [
                { key: 'read', title: '1 · Read (Gemini)' },
                { key: 'check', title: '2 · Check (RBI Rules)' },
                { key: 'judge', title: '3 · Judge (Antigravity)' },
              ] as const
            ).map((s) => {
              const ev = steps[s.key]
              const status = ev?.status ?? 'pending'
              return (
                <div
                  key={s.key}
                  className={`rounded-xl border px-4 py-3 text-xs transition ${
                    status === 'done'
                      ? 'border-emerald-500/40 bg-emerald-950/20 text-emerald-200'
                      : status === 'running'
                        ? 'border-amber-500/50 bg-amber-950/20 text-amber-200'
                        : 'border-slate-800 bg-slate-900/40 text-slate-400'
                  }`}
                >
                  <div className="flex items-center justify-between font-semibold">
                    <span>{s.title}</span>
                    {status === 'done' && <CheckCircle2 className="h-4 w-4 text-emerald-400" />}
                    {status === 'running' && <Loader2 className="h-4 w-4 animate-spin text-amber-400" />}
                  </div>
                  <p className="mt-1 truncate text-[11px] opacity-85">{ev?.message ?? 'Pending...'}</p>
                </div>
              )
            })}
          </div>
        )}

        {error && (
          <div className="rounded-xl border border-red-500/40 bg-red-950/30 p-4 text-sm text-red-200">
            {error}
          </div>
        )}

        {result && <VerdictDashboard result={result} ui={ui} elderView={elderView} />}
      </main>

      <GuardianPairingModal
        open={guardianOpen}
        onClose={() => setGuardianOpen(false)}
        isPaired={Boolean(guardianToken)}
        guardianLabel={guardianLabel}
        onPaired={(token, label) => {
          localStorage.setItem('kavach_guardian_token', token)
          localStorage.setItem('kavach_guardian_label', label)
          setGuardianToken(token)
          setGuardianLabel(label)
        }}
        onUnpair={() => {
          localStorage.removeItem('kavach_guardian_token')
          localStorage.removeItem('kavach_guardian_label')
          setGuardianToken('')
          setGuardianLabel('Family Guardian')
        }}
      />

      {/* Fullscreen High-Contrast Live Call Guard Alert Overlay */}
      {liveCall.alert?.alert_level === 'CRITICAL' && (
        <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-red-900/95 p-6 text-center text-white backdrop-blur-sm">
          <ShieldAlert className="mb-4 h-20 w-20 animate-bounce text-amber-300" />
          <h2 className="text-3xl font-extrabold tracking-tight sm:text-5xl">
            {liveCall.alert.banner_text}
          </h2>
          <p className="mt-4 max-w-lg text-base text-red-100">
            Disconnect the call immediately. Do NOT share any OTP, UPI PIN, install AnyDesk, or transfer money. Call 1930 if needed.
          </p>
          <button
            type="button"
            onClick={() => {
              liveCall.stop()
              liveCall.dismissAlert()
            }}
            className="mt-8 inline-flex items-center gap-2 rounded-xl bg-white px-6 py-3 text-base font-bold text-red-900 shadow-xl hover:bg-red-50"
          >
            <X className="h-5 w-5" />
            I Hung Up — Dismiss Alert
          </button>
        </div>
      )}
    </div>
  )
}
