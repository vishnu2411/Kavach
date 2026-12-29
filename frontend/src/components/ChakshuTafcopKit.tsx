import { useState } from 'react'
import { Copy, Download, ExternalLink, ShieldCheck, Smartphone } from 'lucide-react'
import type { ChakshuPacket } from '../types'

interface Props {
  packet: ChakshuPacket
}

export function ChakshuTafcopKit({ packet }: Props) {
  const [copied, setCopied] = useState(false)

  async function handleCopy() {
    await navigator.clipboard.writeText(packet.incident_summary)
    setCopied(true)
    setTimeout(() => setCopied(false), 2000)
  }

  function handleDownloadTxt() {
    const blob = new Blob([packet.incident_summary], { type: 'text/plain;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    const a = document.createElement('a')
    a.href = url
    a.download = 'kavach-chakshu-report.txt'
    a.click()
    URL.revokeObjectURL(url)
  }

  return (
    <div className="rounded-2xl border border-sky-500/40 bg-sky-950/20 p-5 space-y-4 shadow-xl">
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div className="space-y-1">
          <div className="flex items-center gap-2 text-sky-300">
            <ShieldCheck className="h-5 w-5" />
            <span className="text-xs font-extrabold uppercase tracking-wider">
              No Money Lost — Report Suspect Communication
            </span>
          </div>
          <h3 className="text-lg font-bold text-white">{packet.portal_name}</h3>
          <p className="text-xs text-slate-300">
            Medium: <strong>{packet.communication_medium}</strong> · Helps DoT block scam numbers &amp; URLs nationwide
          </p>
        </div>

        <div className="flex flex-wrap gap-2">
          <a
            href={packet.portal_url}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1.5 rounded-xl bg-sky-500 px-4 py-2 text-xs font-bold text-slate-950 hover:bg-sky-400"
          >
            Open sancharsaathi.gov.in
            <ExternalLink className="h-3.5 w-3.5" />
          </a>
          <button
            type="button"
            onClick={handleCopy}
            className="inline-flex items-center gap-1.5 rounded-xl bg-amber-500 px-3 py-2 text-xs font-bold text-slate-950 hover:bg-amber-400"
          >
            <Copy className="h-3.5 w-3.5" />
            {copied ? 'Copied!' : 'Copy Chakshu Summary'}
          </button>
          <button
            type="button"
            onClick={handleDownloadTxt}
            className="inline-flex items-center gap-1.5 rounded-xl border border-slate-600 bg-slate-800 px-3 py-2 text-xs font-semibold text-white hover:bg-slate-700"
          >
            <Download className="h-3.5 w-3.5" />
            Download .TXT
          </button>
        </div>
      </div>

      <p className="rounded-xl border border-sky-500/30 bg-sky-500/10 px-3.5 py-2.5 text-xs text-sky-100">
        {packet.screenshot_reminder}
      </p>

      <pre className="whitespace-pre-wrap rounded-xl border border-slate-800 bg-slate-950 p-4 font-mono text-xs leading-relaxed text-slate-200">
        {packet.incident_summary}
      </pre>

      {packet.show_tafcop && (
        <div className="rounded-xl border border-amber-500/40 bg-amber-950/30 p-4 space-y-2">
          <div className="flex items-center gap-2 text-amber-300">
            <Smartphone className="h-4 w-4" />
            <p className="text-xs font-extrabold uppercase tracking-wider">
              Verify SIMs Issued on Your Aadhaar — Sanchar Saathi TAFCOP
            </p>
          </div>
          <p className="text-xs leading-relaxed text-amber-100">{packet.tafcop_note}</p>
        </div>
      )}
    </div>
  )
}
