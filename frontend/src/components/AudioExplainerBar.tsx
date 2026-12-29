import { useCallback, useEffect, useRef, useState } from 'react'
import { Loader2, Square, Volume2 } from 'lucide-react'
import { fetchSpeechAudio } from '../api'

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

interface Props {
  text: string
  language: string
  labelPlay: string
  labelPlaying: string
  autoPlay?: boolean
  large?: boolean
}

export function AudioExplainerBar({
  text,
  language,
  labelPlay,
  labelPlaying,
  autoPlay = false,
  large = false,
}: Props) {
  const [speaking, setSpeaking] = useState(false)
  const [note, setNote] = useState<string | null>(null)
  const audioRef = useRef<HTMLAudioElement | null>(null)
  const autoPlayedRef = useRef<string>('')

  const stop = useCallback(() => {
    if (audioRef.current) {
      audioRef.current.pause()
      audioRef.current = null
    }
    if ('speechSynthesis' in window) {
      window.speechSynthesis.cancel()
    }
    setSpeaking(false)
  }, [])

  const play = useCallback(async () => {
    stop()
    setSpeaking(true)
    setNote(null)
    try {
      const blob = await fetchSpeechAudio(text, language)
      const url = URL.createObjectURL(blob)
      const audio = new Audio(url)
      audioRef.current = audio
      audio.onended = () => {
        URL.revokeObjectURL(url)
        audioRef.current = null
        setSpeaking(false)
      }
      audio.onerror = () => {
        URL.revokeObjectURL(url)
        audioRef.current = null
        setSpeaking(false)
      }
      await audio.play()
    } catch {
      if ('speechSynthesis' in window) {
        window.speechSynthesis.cancel()
        const utter = new SpeechSynthesisUtterance(text)
        utter.lang = SPEECH_LOCALE[language] ?? 'en-IN'
        utter.rate = 0.92
        utter.onend = () => setSpeaking(false)
        utter.onerror = () => setSpeaking(false)
        window.speechSynthesis.speak(utter)
        setNote('Playing via device voice.')
      } else {
        setNote('Audio playback unavailable in this browser.')
        setSpeaking(false)
      }
    }
  }, [language, stop, text])

  useEffect(() => {
    const key = `${language}:${text}`
    if (autoPlay && text && autoPlayedRef.current !== key) {
      autoPlayedRef.current = key
      void play()
    }
    return stop
  }, [autoPlay, language, play, stop, text])

  return (
    <div className="space-y-2">
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          onClick={speaking ? stop : play}
          className={`inline-flex items-center justify-center gap-2 rounded-xl font-bold transition ${
            large
              ? 'w-full sm:w-auto px-6 py-4 text-lg shadow-lg'
              : 'px-4 py-2.5 text-sm'
          } ${
            speaking
              ? 'bg-red-600 text-white hover:bg-red-500'
              : 'bg-amber-500 text-slate-950 hover:bg-amber-400'
          }`}
        >
          {speaking ? (
            <>
              <Square className={large ? 'h-5 w-5' : 'h-4 w-4'} />
              {labelPlaying} (Stop)
            </>
          ) : (
            <>
              <Volume2 className={large ? 'h-5 w-5' : 'h-4 w-4'} />
              {labelPlay}
            </>
          )}
        </button>
        {speaking && <Loader2 className="h-4 w-4 animate-spin text-amber-400" />}
      </div>
      {note && <p className="text-xs text-amber-300/90">{note}</p>}
    </div>
  )
}
