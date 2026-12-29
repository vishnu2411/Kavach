import { useState } from 'react'
import { Lock, ShieldCheck, Trash2, Users, X } from 'lucide-react'
import { pairGuardian } from '../api'

interface Props {
  open: boolean
  onClose: () => void
  isPaired: boolean
  guardianLabel: string
  onPaired: (token: string, label: string) => void
  onUnpair: () => void
}

export function GuardianPairingModal({
  open,
  onClose,
  isPaired,
  guardianLabel,
  onPaired,
  onUnpair,
}: Props) {
  const [label, setLabel] = useState(guardianLabel || 'Family Guardian')
  const [webhookUrl, setWebhookUrl] = useState('')
  const [saving, setSaving] = useState(false)
  const [error, setError] = useState<string | null>(null)

  if (!open) return null

  async function handleSave(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    setSaving(true)
    try {
      const res = await pairGuardian(webhookUrl.trim(), label.trim() || 'Family Guardian')
      onPaired(res.guardian_token, label.trim() || 'Family Guardian')
      setWebhookUrl('')
      onClose()
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to pair Guardian')
    } finally {
      setSaving(false)
    }
  }

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center bg-slate-950/80 p-4 backdrop-blur-sm">
      <div className="w-full max-w-md rounded-2xl border border-slate-700 bg-slate-900 p-6 shadow-2xl space-y-4">
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2 text-amber-400">
            <Users className="h-5 w-5" />
            <h2 className="text-base font-bold text-white">Family Guardian Alerts (Opt-In)</h2>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-lg p-1 text-slate-400 hover:bg-slate-800 hover:text-white"
          >
            <X className="h-4 w-4" />
          </button>
        </div>

        <div className="rounded-xl border border-emerald-500/30 bg-emerald-950/25 p-3.5 text-xs leading-relaxed text-emerald-100 space-y-1">
          <p className="flex items-center gap-1.5 font-bold text-emerald-300">
            <Lock className="h-3.5 w-3.5" />
            Zero-Knowledge Privacy Guarantee
          </p>
          <p>
            Only <strong>scam category, severity, and timestamp</strong> are sent on high-coercion scams
            (Digital Arrest, Sextortion, Fake Customer Care). Raw messages, screenshots, audio, UPI IDs, and
            phone numbers are <strong>never</strong> shared or stored.
          </p>
        </div>

        {isPaired ? (
          <div className="rounded-xl border border-slate-700 bg-slate-950 p-4 space-y-3">
            <div className="flex items-center gap-2 text-emerald-400 text-sm font-semibold">
              <ShieldCheck className="h-4 w-4" />
              Paired on this device: {guardianLabel}
            </div>
            <p className="text-xs text-slate-400">
              Your signed Guardian token is stored strictly in this browser&apos;s local storage.
            </p>
            <button
              type="button"
              onClick={() => {
                onUnpair()
                onClose()
              }}
              className="inline-flex items-center gap-1.5 rounded-xl bg-red-600 px-3.5 py-2 text-xs font-bold text-white hover:bg-red-500"
            >
              <Trash2 className="h-3.5 w-3.5" />
              Unpair Guardian
            </button>
          </div>
        ) : (
          <form onSubmit={handleSave} className="space-y-3">
            <div className="space-y-1">
              <label className="text-xs font-medium text-slate-300">Guardian Name (stored locally)</label>
              <input
                type="text"
                value={label}
                onChange={(e) => setLabel(e.target.value)}
                placeholder="e.g., Son (Rahul)"
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white outline-none focus:border-amber-400"
              />
            </div>
            <div className="space-y-1">
              <label className="text-xs font-medium text-slate-300">
                Guardian Alert Webhook URL (Telegram/Slack/Webhook)
              </label>
              <input
                type="url"
                required
                value={webhookUrl}
                onChange={(e) => setWebhookUrl(e.target.value)}
                placeholder="https://..."
                className="w-full rounded-xl border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-white outline-none focus:border-amber-400"
              />
            </div>
            {error && <p className="text-xs text-red-400">{error}</p>}
            <button
              type="submit"
              disabled={saving}
              className="w-full rounded-xl bg-amber-500 px-4 py-2.5 text-sm font-bold text-slate-950 hover:bg-amber-400 disabled:opacity-60"
            >
              {saving ? 'Pairing...' : 'Save Opt-In Guardian Token'}
            </button>
          </form>
        )}
      </div>
    </div>
  )
}
