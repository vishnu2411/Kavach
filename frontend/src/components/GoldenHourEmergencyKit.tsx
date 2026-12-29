import { useState } from 'react'
import { Building2, CheckCircle2, Copy, Download, ExternalLink, PhoneCall, Printer, ShieldAlert } from 'lucide-react'
import type { GoldenHourPacket } from '../types'

interface Props {
  packet: GoldenHourPacket
}

export function GoldenHourEmergencyKit({ packet }: Props) {
  const [copied, setCopied] = useState(false)

  async function handleCopy() {
    await navigator.clipboard.writeText(packet.copyable_ncrp_packet)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  function handleDownloadTxt() {
    const blob = new Blob([packet.copyable_ncrp_packet], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'kavach-1930-incident-kit.txt'
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="rounded-2xl border-2 border-red-500/60 bg-red-950/30 p-5 space-y-5 shadow-xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <div className="flex items-center gap-2 text-red-300">
            <ShieldAlert className="h-5 w-5" />
            <span className="text-xs font-extrabold uppercase tracking-wider">
              Golden-Hour Emergency Mode — Act Immediately
            </span>
          </div>
          <h3 className="text-lg font-bold text-white">1930 Helpline &amp; NCRP Complaint Kit</h3>
          <p className="text-xs text-red-200/90">
            {packet.ncrp_category} → {packet.ncrp_sub_category}
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <a
            href={`tel:${packet.helpline_number}`}
            className="inline-flex items-center gap-1.5 rounded-xl bg-red-600 px-4 py-2 text-sm font-extrabold text-white shadow hover:bg-red-500"
          >
            <PhoneCall className="h-4 w-4" />
            Call {packet.helpline_number} Now
          </a>
          <a
            href={packet.ncrp_portal_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 rounded-xl border border-red-400/50 bg-slate-900 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-800"
          >
            cybercrime.gov.in
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
        </div>
      </div>

      {/* RBI 5-Calendar-Day Dual-Reporting Rule (Effective 1 Jan 2027) */}
      <div className="rounded-xl border border-amber-500/40 bg-amber-950/30 p-4 space-y-2">
        <p className="text-xs font-extrabold uppercase tracking-wider text-amber-300">
          {packet.rbi_5_day_rule_headline}
        </p>
        <ul className="space-y-1.5 text-xs leading-relaxed text-amber-100">
          {packet.rbi_5_day_checklist.map((item, i) => (
            <li key={i} className="flex items-start gap-2">
              <CheckCircle2 className="mt-0.5 h-3.5 w-3.5 shrink-0 text-amber-400" />
              <span>{item}</span>
            </li>
          ))}
        </ul>
      </div>

      {/* Rapid Containment & Detected Bank Freeze Helplines */}
      <div className="space-y-3">
        <p className="text-xs font-bold uppercase tracking-wider text-red-200">Immediate Containment Steps</p>
        <ul className="space-y-1.5 text-xs text-slate-100">
          {packet.containment_steps.map((step, i) => (
            <li key={i} className="flex items-start gap-2">
              <span className="mt-1.5 h-1.5 w-1.5 shrink-0 rounded-full bg-red-400" />
              <span>{step}</span>
            </li>
          ))}
        </ul>

        {packet.bank_contacts.length > 0 && (
          <div className="grid gap-3 sm:grid-cols-2">
            {packet.bank_contacts.map((bank) => (
              <div key={bank.bank_name} className="rounded-xl border border-slate-700 bg-slate-950/80 p-3.5 space-y-1">
                <div className="flex items-center gap-2 text-amber-400">
                  <Building2 className="h-4 w-4" />
                  <p className="text-sm font-bold text-white">{bank.bank_name}</p>
                </div>
                <p className="text-xs font-semibold text-emerald-300">24×7 Fraud Helpline: {bank.toll_free}</p>
                <p className="text-xs text-slate-300">{bank.freeze_steps}</p>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Copyable & Downloadable Ephemeral NCRP Packet */}
      <div className="space-y-2">
        <div className="flex flex-wrap items-center justify-between gap-2">
          <p className="text-xs font-bold uppercase tracking-wider text-slate-300">
            Pre-filled NCRP / 1930 Packet (Client-Side Only — Nothing Stored)
          </p>
          <div className="flex flex-wrap gap-2">
            <button
              type="button"
              onClick={handleCopy}
              className="inline-flex items-center gap-1.5 rounded-lg bg-amber-500 px-3 py-1.5 text-xs font-bold text-slate-950 hover:bg-amber-400"
            >
              <Copy className="h-3.5 w-3.5" />
              {copied ? 'Copied!' : 'Copy Packet'}
            </button>
            <button
              type="button"
              onClick={handleDownloadTxt}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-600 bg-slate-800 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
            >
              <Download className="h-3.5 w-3.5" />
              Download .TXT
            </button>
            <button
              type="button"
              onClick={() => window.print()}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-600 bg-slate-800 px-3 py-1.5 text-xs font-semibold text-white hover:bg-slate-700"
            >
              <Printer className="h-3.5 w-3.5" />
              Print
            </button>
          </div>
        </div>
        <pre className="whitespace-pre-wrap rounded-xl border border-slate-800 bg-slate-950 p-4 font-mono text-xs leading-relaxed text-slate-200">
          {packet.copyable_ncrp_packet}
        </pre>
      </div>
    </div>
  )
}
