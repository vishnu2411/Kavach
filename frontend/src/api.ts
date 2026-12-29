import type { HealthStatus, KavachVerdict, StepEvent } from './types'

export async function fetchHealth(): Promise<HealthStatus> {
  const res = await fetch('/api/v1/health')
  if (!res.ok) throw new Error('Backend health check failed')
  return res.json()
}

async function analyzeMessageFallback(formData: FormData): Promise<KavachVerdict> {
  const res = await fetch('/api/v1/analyze', {
    method: 'POST',
    body: formData,
  })
  if (!res.ok) {
    let detail = `Analysis failed (${res.status})`
    try {
      const err = await res.json()
      if (err?.detail) detail = err.detail
    } catch {
      // ignore
    }
    throw new Error(detail)
  }
  return res.json()
}

export async function analyzeMessageStream(
  formData: FormData,
  onStep: (ev: StepEvent) => void,
): Promise<KavachVerdict> {
  let res: Response
  try {
    res = await fetch('/api/v1/analyze/stream', {
      method: 'POST',
      body: formData,
    })
  } catch {
    return analyzeMessageFallback(formData)
  }

  if (!res.ok) {
    let detail = `Analysis failed (${res.status})`
    try {
      const err = await res.json()
      if (err?.detail) detail = err.detail
    } catch {
      // ignore json parse error
    }
    throw new Error(detail)
  }

  const reader = res.body?.getReader()
  if (!reader) return analyzeMessageFallback(formData)

  const decoder = new TextDecoder()
  let buffer = ''
  let finalVerdict: KavachVerdict | null = null

  try {
    while (true) {
      const { done, value } = await reader.read()
      if (done) break

      buffer += decoder.decode(value, { stream: true })
      const blocks = buffer.split('\n\n')
      buffer = blocks.pop() ?? ''

      for (const block of blocks) {
        let eventName = 'message'
        let dataLine = ''
        for (const line of block.split('\n')) {
          if (line.startsWith(':')) continue
          if (line.startsWith('event:')) eventName = line.slice(6).trim()
          else if (line.startsWith('data:')) dataLine += line.slice(5).trim()
        }
        if (!dataLine) continue
        const parsed = JSON.parse(dataLine)

        if (eventName === 'step') {
          onStep(parsed as StepEvent)
        } else if (eventName === 'result') {
          finalVerdict = parsed as KavachVerdict
        } else if (eventName === 'error') {
          throw new Error(parsed.detail || 'Pipeline error')
        }
      }
    }
  } catch (err) {
    if (!finalVerdict && err instanceof TypeError) {
      return analyzeMessageFallback(formData)
    }
    throw err
  }

  if (!finalVerdict) {
    return analyzeMessageFallback(formData)
  }
  return finalVerdict
}

export async function analyzeThread(formData: FormData): Promise<KavachVerdict> {
  const res = await fetch('/api/v1/analyze/thread', {
    method: 'POST',
    body: formData,
  })
  if (!res.ok) {
    let detail = `Thread analysis failed (${res.status})`
    try {
      const err = await res.json()
      if (err?.detail) detail = err.detail
    } catch {
      // ignore
    }
    throw new Error(detail)
  }
  return res.json()
}

export async function fetchSpeechAudio(text: string, language: string): Promise<Blob> {
  const res = await fetch('/api/v1/tts', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ text: text.slice(0, 600), language }),
  })
  if (!res.ok) {
    let detail = 'TTS unavailable'
    try {
      const err = await res.json()
      if (err?.detail) detail = err.detail
    } catch {
      // ignore
    }
    throw new Error(detail)
  }
  return res.blob()
}

export async function pairGuardian(
  webhookUrl: string,
  guardianLabel: string,
): Promise<{ guardian_token: string; privacy_notice: string }> {
  const res = await fetch('/api/v1/guardian/pair', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ webhook_url: webhookUrl, guardian_label: guardianLabel }),
  })
  if (!res.ok) {
    const err = await res.json().catch(() => ({}))
    throw new Error(err?.detail || 'Guardian pairing failed')
  }
  return res.json()
}

export async function notifyGuardian(
  guardianToken: string,
  verdict: string,
  matchedPatternId: string,
): Promise<{ sent: boolean }> {
  const res = await fetch('/api/v1/guardian/notify', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({
      guardian_token: guardianToken,
      verdict,
      matched_pattern_id: matchedPatternId,
    }),
  })
  if (!res.ok) return { sent: false }
  return res.json()
}
