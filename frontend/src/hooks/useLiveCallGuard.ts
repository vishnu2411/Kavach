import { useCallback, useEffect, useRef, useState } from 'react'
import type { LiveCallAlert } from '../types'

export function useLiveCallGuard() {
  const [listening, setListening] = useState(false)
  const [alert, setAlert] = useState<LiveCallAlert | null>(null)
  const [error, setError] = useState<string | null>(null)

  const wsRef = useRef<WebSocket | null>(null)
  const recorderRef = useRef<MediaRecorder | null>(null)
  const streamRef = useRef<MediaStream | null>(null)

  const stop = useCallback(() => {
    try {
      if (recorderRef.current && recorderRef.current.state !== 'inactive') {
        recorderRef.current.stop()
      }
    } catch {
      // ignore
    }
    recorderRef.current = null
    streamRef.current?.getTracks().forEach((t) => t.stop())
    streamRef.current = null
    wsRef.current?.close()
    wsRef.current = null
    setListening(false)
  }, [])

  const start = useCallback(async () => {
    setError(null)
    setAlert(null)
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      streamRef.current = stream

      const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
      const ws = new WebSocket(`${proto}//${window.location.host}/ws/live-call`)
      wsRef.current = ws

      ws.onmessage = (ev) => {
        try {
          const data = JSON.parse(ev.data) as LiveCallAlert
          setAlert(data)
          if (data.alert_level === 'CRITICAL' && 'vibrate' in navigator) {
            navigator.vibrate([300, 150, 300, 150, 400])
          }
        } catch {
          // ignore malformed frames
        }
      }

      ws.onerror = () => {
        setError('Live Call Guard connection failed. Ensure backend is running.')
        stop()
      }

      ws.onopen = () => {
        const mime = MediaRecorder.isTypeSupported('audio/webm;codecs=opus')
          ? 'audio/webm;codecs=opus'
          : 'audio/webm'
        const recorder = new MediaRecorder(stream, { mimeType: mime })
        recorderRef.current = recorder
        recorder.ondataavailable = async (e) => {
          if (e.data.size > 0 && ws.readyState === WebSocket.OPEN) {
            const buf = await e.data.arrayBuffer()
            ws.send(buf)
          }
        }
        // Rolling 10-second chunks strictly in memory
        recorder.start(10000)
        setListening(true)
      }
    } catch {
      setError('Microphone permission is required for Speakerphone Guard.')
      stop()
    }
  }, [stop])

  const simulateChunk = useCallback((transcript: string) => {
    setError(null)
    const proto = window.location.protocol === 'https:' ? 'wss:' : 'ws:'
    const ws = new WebSocket(`${proto}//${window.location.host}/ws/live-call`)
    ws.onopen = () => {
      ws.send(JSON.stringify({ transcript }))
    }
    ws.onmessage = (ev) => {
      try {
        const data = JSON.parse(ev.data) as LiveCallAlert
        setAlert(data)
        if (data.alert_level === 'CRITICAL' && 'vibrate' in navigator) {
          navigator.vibrate([300, 150, 300, 150, 400])
        }
      } catch {
        // ignore
      } finally {
        ws.close()
      }
    }
    ws.onerror = () => {
      setError('Live Call Guard WebSocket failed. Ensure backend is running.')
      ws.close()
    }
  }, [])

  useEffect(() => stop, [stop])

  return {
    listening,
    alert,
    error,
    start,
    stop,
    simulateChunk,
    dismissAlert: () => setAlert(null),
  }
}
