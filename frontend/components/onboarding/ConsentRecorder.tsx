"use client";

import { useState, useRef, useEffect } from "react";
import { AlertCircle, Camera, StopCircle, RefreshCcw, CheckCircle2 } from "lucide-react";
import { useDictionary } from "@/lib/i18n-client";

type ConsentRecorderProps = {
  onComplete: (file: File) => void;
};

export function ConsentRecorder({ onComplete }: ConsentRecorderProps) {
  const dict = useDictionary();
  const [isRecording, setIsRecording] = useState(false);
  const [recordedBlob, setRecordedBlob] = useState<Blob | null>(null);
  const [countdown, setCountdown] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const mediaRecorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);

  const startStream = async () => {
    try {
      setError(null);
      if (!navigator.mediaDevices?.getUserMedia) {
        setError(dict.errors.generic);
        return;
      }

      streamRef.current?.getTracks().forEach((track) => track.stop());
      const stream = await navigator.mediaDevices.getUserMedia({ video: true, audio: true });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }
    } catch (err) {
      console.error("Error accessing camera:", err);
      setError(dict.errors.generic);
    }
  };

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      void startStream();
    }, 0);

    return () => {
      window.clearTimeout(timeout);
      streamRef.current?.getTracks().forEach((track) => track.stop());
    };
  }, []);

  const handleStartRecording = () => {
    setCountdown(3);
    const interval = setInterval(() => {
      setCountdown((prev) => {
        if (prev === 1) {
          clearInterval(interval);
          startRecording();
          return null;
        }
        return prev ? prev - 1 : null;
      });
    }, 1000);
  };

  const startRecording = () => {
    if (!streamRef.current) {
      setError(dict.errors.generic);
      return;
    }

    if (typeof MediaRecorder === "undefined") {
      setError(dict.errors.generic);
      return;
    }
    
    const chunks: BlobPart[] = [];
    const mimeType = MediaRecorder.isTypeSupported("video/webm") ? "video/webm" : "";
    const recorder = new MediaRecorder(streamRef.current, mimeType ? { mimeType } : undefined);
    mediaRecorderRef.current = recorder;
    
    recorder.ondataavailable = (e) => {
      if (e.data.size > 0) {
        chunks.push(e.data);
      }
    };
    recorder.onstop = () => {
      const blob = new Blob(chunks, { type: mimeType || "video/webm" });
      setRecordedBlob(blob);
    };
    
    recorder.start();
    setIsRecording(true);
  };

  const stopRecording = () => {
    mediaRecorderRef.current?.stop();
    setIsRecording(false);
  };

  const handleConfirm = () => {
    if (recordedBlob) {
      const file = new File([recordedBlob], "consent.webm", { type: "video/webm" });
      streamRef.current?.getTracks().forEach((track) => track.stop());
      onComplete(file);
    }
  };

  const reset = () => {
    setError(null);
    setRecordedBlob(null);
    startStream();
  };

  return (
    <div className="flex flex-col items-center gap-6">
      <div className="relative aspect-video w-full overflow-hidden rounded-2xl bg-slate-900 shadow-2xl">
        {recordedBlob ? (
          <video 
            src={URL.createObjectURL(recordedBlob)} 
            controls 
            className="h-full w-full object-cover"
          />
        ) : (
          <>
            <video 
              ref={videoRef} 
              autoPlay 
              muted 
              playsInline 
              className="h-full w-full object-cover"
            />
            {countdown !== null && (
              <div className="absolute inset-0 flex items-center justify-center bg-black/40 backdrop-blur-sm">
                <span className="text-8xl font-black text-white">{countdown}</span>
              </div>
            )}
            {isRecording && (
              <div className="absolute top-4 left-4 flex items-center gap-2 rounded-full bg-red-600 px-3 py-1 text-xs font-bold text-white animate-pulse">
                <div className="h-2 w-2 rounded-full bg-white" />
                REC
              </div>
            )}
          </>
        )}
      </div>

      {error && (
        <div className="flex w-full gap-3 rounded-2xl border border-amber-200 bg-amber-50 p-4 text-sm font-semibold text-amber-900">
          <AlertCircle className="mt-0.5 h-5 w-5 shrink-0" />
          <p>{error}</p>
        </div>
      )}

      <div className="flex gap-4">
        {!recordedBlob ? (
          <button
            onClick={isRecording ? stopRecording : handleStartRecording}
            className={`flex items-center gap-2 rounded-full px-8 py-4 text-sm font-bold text-white transition-all ${
              isRecording 
                ? "bg-red-600 hover:bg-red-700" 
                : "bg-slate-950 hover:bg-teal-700"
            }`}
          >
            {isRecording ? (
              <>
                <StopCircle size={20} /> {dict.common.cancel}
              </>
            ) : (
              <>
                <Camera size={20} /> {dict.avatar.recordCameraBtn}
              </>
            )}
          </button>
        ) : (
          <>
            <button
              onClick={reset}
              className="flex items-center gap-2 rounded-full border border-slate-200 bg-white px-8 py-4 text-sm font-bold text-slate-700 hover:bg-slate-50"
            >
              <RefreshCcw size={20} /> {dict.avatar.recordCameraBtn}
            </button>
            <button
              onClick={handleConfirm}
              className="flex items-center gap-2 rounded-full bg-teal-600 px-8 py-4 text-sm font-bold text-white hover:bg-teal-700"
            >
              <CheckCircle2 size={20} /> {dict.avatar.useThisVideo}
            </button>
          </>
        )}
      </div>
    </div>
  );
}
