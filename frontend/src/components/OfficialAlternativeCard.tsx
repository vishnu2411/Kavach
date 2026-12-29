import { ShieldCheck } from 'lucide-react'
import type { OfficialAlternative } from '../types'

interface Props {
  card: OfficialAlternative
  large?: boolean
}

export function OfficialAlternativeCard({ card, large = false }: Props) {
  return (
    <div className="rounded-2xl border border-emerald-500/40 bg-emerald-950/25 p-5 space-y-2.5">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex items-center gap-2 text-emerald-300">
          <ShieldCheck className={large ? 'h-6 w-6' : 'h-5 w-5'} />
          <span className="text-xs font-bold uppercase tracking-wider">
            Zero-Trust Safe Verification · {card.sector}
          </span>
        </div>
        {card.official_portal && (
          <span className="rounded-full border border-emerald-500/40 bg-emerald-500/15 px-3 py-0.5 font-mono text-xs font-semibold text-emerald-200">
            Official: {card.official_portal}
          </span>
        )}
      </div>

      <h3 className={large ? 'text-xl font-bold text-white' : 'text-base font-semibold text-white'}>
        {card.title}
      </h3>
      <p className={large ? 'text-lg leading-relaxed text-emerald-100' : 'text-sm leading-relaxed text-emerald-100/90'}>
        {card.safe_method}
      </p>
      <p className="text-xs font-medium text-emerald-300/90">
        Verified Helpline: <strong>{card.helpline}</strong>
      </p>
    </div>
  )
}
