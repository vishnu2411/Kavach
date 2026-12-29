import { AlertTriangle, ShieldCheck } from 'lucide-react'
import type { IncidentLossStatus } from '../types'

interface Props {
  status: IncidentLossStatus
  onChange: (next: IncidentLossStatus) => void
}

export function LossTriagePrompt({ status, onChange }: Props) {
  const isLost = status === 'MONEY_LOST_OR_OTP_SHARED'

  return (
    <div className="rounded-2xl border border-slate-700 bg-slate-900/90 p-5 space-y-3">
      <p className="text-sm font-bold text-white">
        Did you already send money, share an OTP/PIN, or install an app?
      </p>
      <p className="text-xs text-slate-400">
        Kavach routes your report to the exact official Indian portal: <strong>Sanchar Saathi (Chakshu)</strong> for
        scam attempts, or <strong>1930 / NCRP Golden Hour</strong> if money or credentials were compromised.
      </p>
      <div className="flex flex-wrap gap-3 pt-1">
        <button
          type="button"
          onClick={() => onChange('ATTEMPT_ONLY')}
          className={`inline-flex items-center gap-2 rounded-xl border px-4 py-2.5 text-sm font-semibold transition ${
            !isLost
              ? 'border-emerald-400 bg-emerald-600 text-white shadow-md'
              : 'border-slate-700 bg-slate-950 text-slate-300 hover:border-emerald-400'
          }`}
        >
          <ShieldCheck className="h-4 w-4" />
          No, I haven&apos;t paid (Report Attempt — Chakshu)
        </button>

        <button
          type="button"
          onClick={() => onChange('MONEY_LOST_OR_OTP_SHARED')}
          className={`inline-flex items-center gap-2 rounded-xl border px-4 py-2.5 text-sm font-semibold transition ${
            isLost
              ? 'border-red-400 bg-red-600 text-white shadow-md'
              : 'border-slate-700 bg-slate-950 text-slate-300 hover:border-red-400'
          }`}
        >
          <AlertTriangle className="h-4 w-4" />
          Yes, money lost / OTP shared (1930 Emergency)
        </button>
      </div>
    </div>
  )
}
