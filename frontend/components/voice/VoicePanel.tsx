"use client";

import { useEffect, useRef, useState } from "react";
import { Mic, MicOff, Volume2 } from "lucide-react";
import { useJarvisStore } from "@/store/useJarvisStore";

interface SpeechRecognitionInstance {
  continuous: boolean;
  interimResults: boolean;
  lang: string;
  onresult: ((e: { results: ArrayLike<ArrayLike<{ transcript: string }>> }) => void) | null;
  onerror: ((e: { error: string }) => void) | null;
  onend: (() => void) | null;
  start: () => void;
  stop: () => void;
}

export function VoicePanel() {
  const { sendChat, setCoreMode, messages } = useJarvisStore();
  const [listening, setListening] = useState(false);
  const [transcript, setTranscript] = useState("");
  const [micStatus, setMicStatus] = useState("Ready (click Push-to-Talk to request microphone permission)");
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const recognitionRef = useRef<SpeechRecognitionInstance | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  useEffect(() => {
    return () => {
      recognitionRef.current?.stop();
      streamRef.current?.getTracks().forEach((t) => t.stop());
    };
  }, []);

  const startVoice = async () => {
    const SpeechRec =
      (window as unknown as { SpeechRecognition?: new () => SpeechRecognitionInstance; webkitSpeechRecognition?: new () => SpeechRecognitionInstance })
        .SpeechRecognition ||
      (window as unknown as { webkitSpeechRecognition?: new () => SpeechRecognitionInstance }).webkitSpeechRecognition;

    if (!SpeechRec) {
      setMicStatus("Browser SpeechRecognition API unavailable. Use text chat or Chrome/Edge.");
      return;
    }

    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true });
      streamRef.current = stream;
      const audioCtx = new AudioContext();
      const analyser = audioCtx.createAnalyser();
      analyser.fftSize = 64;
      audioCtx.createMediaStreamSource(stream).connect(analyser);

      const draw = () => {
        if (!canvasRef.current || !streamRef.current) return;
        const ctx = canvasRef.current.getContext("2d");
        if (!ctx) return;
        const data = new Uint8Array(analyser.frequencyBinCount);
        analyser.getByteFrequencyData(data);
        ctx.clearRect(0, 0, 260, 48);
        data.forEach((val, idx) => {
          const h = (val / 255) * 44;
          ctx.fillStyle = "#06b6d4";
          ctx.fillRect(idx * 8, 48 - h, 5, h);
        });
        requestAnimationFrame(draw);
      };
      draw();

      const rec = new SpeechRec();
      rec.continuous = false;
      rec.interimResults = true;
      rec.lang = "en-US";
      rec.onresult = (event) => {
        const text = Array.from(event.results)
          .map((r) => r[0].transcript)
          .join(" ");
        setTranscript(text);
      };
      rec.onerror = (e) => setMicStatus(`Voice error: ${e.error}`);
      rec.onend = async () => {
        setListening(false);
        setCoreMode("idle");
        stream.getTracks().forEach((t) => t.stop());
        if (transcript.trim()) {
          await sendChat(transcript.trim());
        }
      };

      recognitionRef.current = rec;
      rec.start();
      setListening(true);
      setCoreMode("listening");
      setMicStatus("Listening...");
    } catch {
      setMicStatus("Microphone permission denied or unavailable.");
    }
  };

  const stopVoice = () => {
    recognitionRef.current?.stop();
    streamRef.current?.getTracks().forEach((t) => t.stop());
    setListening(false);
    setCoreMode("idle");
    setMicStatus("Stopped.");
  };

  const speakLastReply = () => {
    const lastAssistant = [...messages].reverse().find((m) => m.role === "assistant");
    if (!lastAssistant || !("speechSynthesis" in window)) return;
    window.speechSynthesis.cancel();
    const utter = new SpeechSynthesisUtterance(lastAssistant.content);
    setCoreMode("speaking");
    utter.onend = () => setCoreMode("idle");
    window.speechSynthesis.speak(utter);
  };

  return (
    <div className="rounded-xl border border-cyan-500/30 bg-slate-950/70 p-4 backdrop-blur-md">
      <div className="flex items-center justify-between">
        <span className="text-xs font-semibold uppercase tracking-wider text-cyan-300">Voice Interface</span>
        <div className="flex gap-2">
          <button
            onClick={listening ? stopVoice : startVoice}
            className={`flex items-center gap-1.5 rounded-lg px-3 py-1.5 text-xs font-medium transition ${
              listening ? "bg-red-500/20 text-red-300 border border-red-500/40" : "bg-cyan-500/20 text-cyan-200 border border-cyan-500/40"
            }`}
          >
            {listening ? <MicOff className="h-3.5 w-3.5" /> : <Mic className="h-3.5 w-3.5" />}
            {listening ? "Stop" : "Push to Talk"}
          </button>
          <button
            onClick={speakLastReply}
            className="flex items-center gap-1.5 rounded-lg border border-blue-500/40 bg-blue-500/20 px-3 py-1.5 text-xs text-blue-200"
          >
            <Volume2 className="h-3.5 w-3.5" /> Speak Reply
          </button>
        </div>
      </div>
      <canvas ref={canvasRef} width={260} height={48} className="mt-3 w-full rounded bg-slate-900/80" />
      <p className="mt-2 text-xs text-slate-400">{micStatus}</p>
      {transcript && <p className="mt-1 text-xs text-cyan-200">Transcript: {transcript}</p>}
    </div>
  );
}
