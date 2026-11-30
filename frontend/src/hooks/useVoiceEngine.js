import { useCallback, useEffect, useRef, useState } from 'react';

export default function useVoiceEngine(onFinalTranscript) {
  const callback = useRef(onFinalTranscript);
  callback.current = onFinalTranscript;
  const recognitionRef = useRef(null);
  const latestTranscriptRef = useRef('');
  const confidenceRef = useRef(0.92);
  const submittedRef = useRef(false);
  const timer = useRef(null);
  const voicesRef = useRef([]);
  const mutedRef = useRef(false);
  const [sttLang, setSttLang] = useState('en-IN');
  const [isListening, setIsListening] = useState(false);
  const [interimTranscript, setInterimTranscript] = useState('');
  const [micError, setMicError] = useState('');
  const [isMuted, setIsMuted] = useState(false);
  const [lastSpoken, setLastSpoken] = useState('');
  const isSupported = Boolean(window.SpeechRecognition || window.webkitSpeechRecognition);

  const currentAudioRef = useRef(null);
  const ttsAbortControllerRef = useRef(null);
  const autoListenTimerRef = useRef(null);
  const fallbackTimerRef = useRef(null);
  const isLiveSessionRef = useRef(false);
  const generation = useRef(0);
  const startRef = useRef(null);
  const [isSpeaking, setIsSpeaking] = useState(false);

  const interruptSpeech = useCallback(() => {
    generation.current += 1;
    isLiveSessionRef.current = false;
    ttsAbortControllerRef.current?.abort();
    clearTimeout(autoListenTimerRef.current);
    clearTimeout(fallbackTimerRef.current);
    const audio = currentAudioRef.current;
    if (audio) {
      audio.onended = null;
      audio.onerror = null;
      audio.pause();
      audio.currentTime = 0;
      URL.revokeObjectURL(audio.src);
      currentAudioRef.current = null;
    }
    window.speechSynthesis?.cancel();
    setIsSpeaking(false);
  }, []);

  const speak = useCallback(async (text, shouldAutoListenAfter = false) => {
    const live = isLiveSessionRef.current;
    interruptSpeech();
    isLiveSessionRef.current = live && shouldAutoListenAfter;
    if (!text) return;
    setLastSpoken(text);
    const turn = generation.current;
    const done = () => {
      if (turn !== generation.current) return;
      setIsSpeaking(false);
      if (isLiveSessionRef.current && shouldAutoListenAfter)
        autoListenTimerRef.current = setTimeout(() => {
          if (turn === generation.current && isLiveSessionRef.current) startRef.current?.();
        }, 350);
    };
    if (mutedRef.current) { done(); return; }
    setIsSpeaking(true);
    const controller = new AbortController();
    ttsAbortControllerRef.current = controller;
    const deadline = setTimeout(() => controller.abort(), 6500);
    const fallback = () => {
      if (turn !== generation.current) return;
      if (!window.speechSynthesis) { done(); return; }
      window.speechSynthesis.cancel();
      fallbackTimerRef.current = setTimeout(() => {
        if (turn !== generation.current) return;
        const utterance = new SpeechSynthesisUtterance(text);
        const selected = voicesRef.current.find(v => v.lang === 'hi-IN') || voicesRef.current.find(v => v.lang === 'en-IN');
        if (selected) utterance.voice = selected;
        utterance.lang = selected?.lang || 'hi-IN';
        utterance.rate = 1.08;
        utterance.onend = done;
        utterance.onerror = () => { isLiveSessionRef.current = false; done(); };
        try { window.speechSynthesis.speak(utterance); } catch { done(); }
      }, 120);
    };
    try {
      const response = await fetch('/api/tts', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify({text}), signal:controller.signal,
      });
      if (!response.ok) throw new Error('Neural speech unavailable');
      const blob = await response.blob();
      if (turn !== generation.current) return;
      const audio = new Audio(URL.createObjectURL(blob));
      currentAudioRef.current = audio;
      audio.onended = () => { URL.revokeObjectURL(audio.src); currentAudioRef.current=null; done(); };
      audio.onerror = () => { URL.revokeObjectURL(audio.src); currentAudioRef.current=null; fallback(); };
      await audio.play();
    } catch {
      if (turn === generation.current) fallback();
    } finally { clearTimeout(deadline); }
  }, [interruptSpeech]);

  const stopListening = useCallback((discard = false) => {
    if (discard) { submittedRef.current = true; latestTranscriptRef.current = ''; }
    clearTimeout(timer.current);
    try { recognitionRef.current?.stop(); } catch { /* Recognition already ended. */ }
  }, []);

  const startListening = useCallback(() => {
    const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;
    if (!Recognition) {
      setMicError('Microphone unavailable here. Type a command or tap a sample below.');
      return;
    }
    if (recognitionRef.current) return;
    interruptSpeech();
    isLiveSessionRef.current = true;
    const recognition = new Recognition();
    recognitionRef.current = recognition;
    latestTranscriptRef.current = '';
    confidenceRef.current = 0.92;
    submittedRef.current = false;
    setInterimTranscript('');
    setMicError('');
    recognition.lang = sttLang;
    recognition.interimResults = true;
    recognition.continuous = false;
    recognition.onstart = () => setIsListening(true);
    recognition.onresult = (event) => {
      // Rebuild from all results: final and interim entries both survive onend.
      latestTranscriptRef.current = Array.from(event.results).map(result => result[0].transcript).join(' ').trim();
      confidenceRef.current = event.results[0]?.[0]?.confidence ?? 0.92;
      // Some engines use zero to mean "not supplied", including interim results.
      if (confidenceRef.current === 0) confidenceRef.current = 0.92;
      setInterimTranscript(latestTranscriptRef.current);
      clearTimeout(timer.current);
      timer.current = setTimeout(() => {
        try { recognition.stop(); } catch { /* Natural end won the race. */ }
      }, 1500);
    };
    recognition.onerror = (event) => {
      const messages = {
        'no-speech': 'Awaz nahi mili. Dobara boliye, ya command type karein.',
        'not-allowed': 'Allow microphone access in your browser, then try again.',
        network: 'Speech service unavailable. Type or use a sample command.',
        'audio-capture': 'Microphone not found. You can still type a command.',
      };
      isLiveSessionRef.current = false;
      if (event.error !== 'aborted') setMicError(messages[event.error] || 'Voice capture ended. Please try again.');
    };
    recognition.onend = () => {
      clearTimeout(timer.current);
      recognitionRef.current = null;
      setIsListening(false);
      const transcript = latestTranscriptRef.current.trim();
      if (transcript && !submittedRef.current) {
        submittedRef.current = true;
        callback.current?.(transcript, confidenceRef.current);
      }
    };
    try { recognition.start(); }
    catch {
      recognitionRef.current = null;
      setIsListening(false);
      setMicError('Unable to start microphone. Please try again.');
    }
  }, [sttLang, interruptSpeech]);
  startRef.current = startListening;

  useEffect(() => {
    const loadVoices = () => { voicesRef.current = window.speechSynthesis?.getVoices() || []; };
    loadVoices();
    window.speechSynthesis?.addEventListener('voiceschanged', loadVoices);
    return () => {
      interruptSpeech();
      clearTimeout(timer.current);
      if (recognitionRef.current) {
        recognitionRef.current.onend = null;
        recognitionRef.current.abort();
      }
      window.speechSynthesis?.removeEventListener('voiceschanged', loadVoices);
      window.speechSynthesis?.cancel();
    };
  }, []);

  return {
    getSpeechTurn: () => generation.current,
    isSpeaking, interruptSpeech, beginSession: () => { isLiveSessionRef.current = true; },
    sttLang, toggleSttLang: () => { if (!recognitionRef.current) setSttLang(lang => lang === 'en-IN' ? 'hi-IN' : 'en-IN'); },
    isSupported, isListening, interimTranscript, micError, isMuted, lastSpoken,
    toggleMute: () => {
      mutedRef.current = !mutedRef.current;
      setIsMuted(mutedRef.current);
      if (mutedRef.current) interruptSpeech();
    },
    speak, replaySpeech: () => speak(lastSpoken), startListening, stopListening,
  };
}
