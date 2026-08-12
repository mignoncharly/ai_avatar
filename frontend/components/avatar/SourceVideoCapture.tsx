"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { Camera, Monitor, RefreshCcw, Smartphone, Square, Upload, CheckCircle2, ChevronRight, Play } from "lucide-react";
import QRCode from "qrcode";
import { motion, AnimatePresence } from "framer-motion";

import { useDictionary } from "@/lib/i18n-client";
import { apiFetch, authHeaders } from "@/lib/api";
import { getStoredToken } from "@/lib/auth";
import type {
  AvatarCaptureSessionCreateResponse,
  AvatarCaptureSessionRead,
} from "@/types/api";

export type PhoneCaptureSource = {
  sessionId: string;
  captureUrl: string;
  status: string;
  storageKey: string | null;
  filename: string | null;
};

type SourceVideoCaptureProps = {
  file: File | null;
  phoneCaptureSource: PhoneCaptureSource | null;
  onChange: (file: File | null) => void;
  onPhoneCaptureChange: (source: PhoneCaptureSource | null) => void;
};

export function SourceVideoCapture({
  file,
  phoneCaptureSource,
  onChange,
  onPhoneCaptureChange,
}: SourceVideoCaptureProps) {
  const dict = useDictionary();
  const [mode, setMode] = useState<"webcam" | "upload" | "phone">("webcam");
  const [isRecording, setIsRecording] = useState(false);
  const [countdown, setCountdown] = useState<number | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [phoneError, setPhoneError] = useState<string | null>(null);
  const [isCreatingPhoneSession, setIsCreatingPhoneSession] = useState(false);
  const [qrCodeUrl, setQrCodeUrl] = useState<string | null>(null);
  const [devices, setDevices] = useState<MediaDeviceInfo[]>([]);
  const [selectedDeviceId, setSelectedDeviceId] = useState("");
  const [orientation, setOrientation] = useState<"landscape" | "portrait">("landscape");
  
  const videoRef = useRef<HTMLVideoElement>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const chunksRef = useRef<BlobPart[]>([]);

  const stopStream = useCallback(() => {
    streamRef.current?.getTracks().forEach((track) => track.stop());
    streamRef.current = null;
  }, []);

  const startStream = useCallback(async () => {
    try {
      setError(null);
      if (!navigator.mediaDevices?.getUserMedia) {
        setError(dict.errors.generic);
        return;
      }

      stopStream();
      const stream = await navigator.mediaDevices.getUserMedia({
        audio: true,
        video: {
          deviceId: selectedDeviceId ? { exact: selectedDeviceId } : undefined,
          width: orientation === "landscape" ? { ideal: 1280 } : { ideal: 720 },
          height: orientation === "landscape" ? { ideal: 720 } : { ideal: 1280 },
          facingMode: "user",
        },
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.removeAttribute("src");
        videoRef.current.srcObject = stream;
        videoRef.current.controls = false;
      }

      const availableDevices = await navigator.mediaDevices.enumerateDevices();
      setDevices(availableDevices.filter((device) => device.kind === "videoinput"));
    } catch (caughtError) {
      console.error("Camera access failed:", caughtError);
      setError(dict.errors.generic);
    }
  }, [orientation, selectedDeviceId, stopStream, dict]);

  useEffect(() => {
    if (!file || !videoRef.current) return;
    const videoElement = videoRef.current;
    const url = URL.createObjectURL(file);
    videoElement.srcObject = null;
    videoElement.src = url;
    videoElement.controls = true;
    videoElement.load();

    return () => {
      URL.revokeObjectURL(url);
      videoElement.removeAttribute("src");
      videoElement.controls = false;
    };
  }, [file]);

  useEffect(() => {
    if (!phoneCaptureSource?.captureUrl) return;
    let isActive = true;
    QRCode.toDataURL(phoneCaptureSource.captureUrl, {
      errorCorrectionLevel: "M",
      margin: 1,
      width: 220,
      color: { dark: "#020617", light: "#ffffff" },
    }).then((url) => {
      if (isActive) setQrCodeUrl(url);
    });
    return () => { isActive = false; };
  }, [phoneCaptureSource?.captureUrl]);

  useEffect(() => {
    if (mode !== "phone" || !phoneCaptureSource || phoneCaptureSource.status === "uploaded") return;

    const token = getStoredToken();
    if (!token) return;

    const interval = window.setInterval(async () => {
      try {
        const session = await apiFetch<AvatarCaptureSessionRead>(
          `/api/v1/avatar-capture-sessions/${phoneCaptureSource.sessionId}`,
          { headers: authHeaders(token) },
        );
        onPhoneCaptureChange({
          sessionId: session.id,
          captureUrl: phoneCaptureSource.captureUrl,
          status: session.status,
          storageKey: session.storage_key,
          filename: session.filename,
        });
      } catch (caughtError) {
        console.error("Phone poll error:", caughtError);
      }
    }, 3000);

    return () => window.clearInterval(interval);
  }, [mode, onPhoneCaptureChange, phoneCaptureSource]);

  useEffect(() => {
    if (mode !== "webcam" || file) {
      stopStream();
      return;
    }
    // Webcam mode must immediately synchronize the video element with a live MediaStream.
    // eslint-disable-next-line react-hooks/set-state-in-effect
    startStream();
    return () => stopStream();
  }, [file, mode, startStream, stopStream]);

  function handleRecordClick() {
    if (isRecording) {
      recorderRef.current?.stop();
      setIsRecording(false);
      return;
    }

    setCountdown(3);
    const interval = window.setInterval(() => {
      setCountdown((current) => {
        if (current === 1) {
          window.clearInterval(interval);
          startRecording();
          return null;
        }
        return current ? current - 1 : null;
      });
    }, 1000);
  }

  function startRecording() {
    if (!streamRef.current) return;
    chunksRef.current = [];
    const mimeType = MediaRecorder.isTypeSupported("video/webm;codecs=vp9,opus")
      ? "video/webm;codecs=vp9,opus"
      : "video/webm";
    const recorder = new MediaRecorder(streamRef.current, { mimeType });
    recorderRef.current = recorder;
    recorder.ondataavailable = (event) => {
      if (event.data.size > 0) chunksRef.current.push(event.data);
    };
    recorder.onstop = () => {
      const blob = new Blob(chunksRef.current, { type: mimeType });
      const recordedFile = new File([blob], `avatar-source-${Date.now()}.webm`, { type: mimeType });
      onChange(recordedFile);
      stopStream();
    };
    recorder.start();
    setIsRecording(true);
  }

  async function createPhoneSession() {
    const token = getStoredToken();
    if (!token) return;
    setPhoneError(null);
    setIsCreatingPhoneSession(true);
    try {
      const session = await apiFetch<AvatarCaptureSessionCreateResponse>("/api/v1/avatar-capture-sessions", {
        method: "POST",
        headers: authHeaders(token),
      });
      onChange(null);
      onPhoneCaptureChange({
        sessionId: session.id,
        captureUrl: session.capture_url,
        status: session.status,
        storageKey: null,
        filename: null,
      });
    } catch (err) {
      setPhoneError(dict.errors.generic);
    } finally {
      setIsCreatingPhoneSession(false);
    }
  }

  return (
    <div className="space-y-6">
      <div className="grid rounded-2xl bg-slate-100 p-1 font-bold text-slate-500 sm:grid-cols-3">
        {[
          { id: "webcam", label: dict.avatar.webcam, icon: Camera },
          { id: "upload", label: dict.common.upload, icon: Upload },
          { id: "phone", label: dict.avatar.phone, icon: Smartphone },
        ].map((m) => (
          <button
            key={m.id}
            type="button"
            onClick={() => {
              onChange(null);
              onPhoneCaptureChange(null);
              setMode(m.id as any);
            }}
            className={`flex items-center justify-center gap-2 rounded-xl px-4 py-2.5 transition-all ${
              mode === m.id ? "bg-white text-slate-950 shadow-sm" : "hover:text-slate-900"
            }`}
          >
            <m.icon size={16} />
            {m.label}
          </button>
        ))}
      </div>

      <AnimatePresence mode="wait">
        {mode === "webcam" && (
          <motion.div
            key="webcam"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="space-y-4"
          >
            <div className={`relative mx-auto overflow-hidden rounded-[2rem] bg-slate-950 shadow-2xl transition-all duration-500 ${
              orientation === "portrait" ? "aspect-[9/16] max-h-[500px] max-w-sm" : "aspect-video max-w-2xl"
            }`}>
              <video ref={videoRef} autoPlay muted playsInline className="h-full w-full object-cover" />
              <div className="absolute inset-x-0 bottom-0 bg-gradient-to-t from-slate-950/80 to-transparent p-6">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-2">
                    <div className={`h-2 w-2 rounded-full ${isRecording ? "bg-red-500 animate-pulse" : "bg-teal-500"}`} />
                    <span className="text-[10px] font-black uppercase tracking-widest text-white">
                      {isRecording ? dict.avatar.recording : file ? dict.common.preview : dict.avatar.live}
                    </span>
                  </div>
                </div>
              </div>
              {countdown !== null && (
                <div className="absolute inset-0 flex items-center justify-center bg-slate-950/40 backdrop-blur-sm text-8xl font-black text-white">
                  {countdown}
                </div>
              )}
            </div>

            <div className="flex flex-wrap items-center justify-center gap-3">
              <select
                value={orientation}
                onChange={(e) => setOrientation(e.target.value as any)}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm font-bold outline-none"
                disabled={isRecording || !!file}
              >
                <option value="landscape">{dict.avatar.landscape}</option>
                <option value="portrait">{dict.avatar.portrait}</option>
              </select>
              <select
                value={selectedDeviceId}
                onChange={(e) => setSelectedDeviceId(e.target.value)}
                className="rounded-xl border border-slate-200 bg-white px-4 py-2 text-sm font-bold outline-none"
                disabled={isRecording || !!file}
              >
                <option value="">{dict.avatar.defaultCamera}</option>
                {devices.map((d, i) => (
                  <option key={d.deviceId} value={d.deviceId}>{d.label || `Camera ${i+1}`}</option>
                ))}
              </select>
            </div>


            <div className="flex justify-center pt-2">
              {file ? (
                <div className="flex items-center gap-4">
                  <button
                    type="button"
                    onClick={() => { onChange(null); startStream(); }}
                    className="flex items-center gap-2 rounded-full border border-slate-200 bg-white px-6 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"
                  >
                    <RefreshCcw size={16} /> {dict.avatar.recordCameraBtn}
                  </button>
                  <div className="flex items-center gap-2 rounded-full bg-teal-600 px-6 py-3 text-sm font-bold text-white">
                    <CheckCircle2 size={16} /> {dict.avatar.videoCaptured}
                  </div>
                </div>
              ) : (
                <button
                  type="button"
                  onClick={handleRecordClick}
                  className={`flex h-16 w-16 items-center justify-center rounded-full transition-all hover:scale-110 active:scale-95 ${
                    isRecording ? "bg-red-500 shadow-lg shadow-red-200" : "bg-slate-950 shadow-lg shadow-slate-200"
                  }`}
                >
                  {isRecording ? <Square className="text-white" size={24} /> : <Play className="ml-1 text-white" size={24} fill="currentColor" />}
                </button>
              )}
            </div>
          </motion.div>
        )}

        {mode === "upload" && (
          <motion.div
            key="upload"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="flex flex-col items-center justify-center rounded-[2rem] border-2 border-dashed border-slate-200 bg-slate-50 py-12 px-6 text-center"
          >
            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-white shadow-sm mb-4">
              <Upload className="text-slate-400" size={24} />
            </div>
            <h3 className="text-lg font-black text-slate-900">{dict.avatar.uploadFootage}</h3>
            <p className="mt-2 text-sm font-medium text-slate-500 max-w-sm">
              {dict.avatar.uploadFootageDesc}
            </p>
            <input
              type="file"
              accept="video/mp4,video/quicktime,video/webm"
              onChange={(e) => onChange(e.target.files?.[0] ?? null)}
              className="mt-6 block w-full text-sm font-semibold text-slate-600 file:mr-4 file:rounded-full file:border-0 file:bg-slate-950 file:px-6 file:py-3 file:text-sm file:font-bold file:text-white cursor-pointer"
            />
            {file && (
              <div className="mt-6 flex items-center gap-2 rounded-full bg-teal-50 px-4 py-2 text-xs font-bold text-teal-700">
                <CheckCircle2 size={14} /> {file.name}
              </div>
            )}
          </motion.div>
        )}

        {mode === "phone" && (
          <motion.div
            key="phone"
            initial={{ opacity: 0, y: 10 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -10 }}
            className="rounded-[2rem] border border-slate-200 bg-white p-8 shadow-sm text-center"
          >
            {!phoneCaptureSource ? (
              <>
                <div className="flex h-16 w-16 items-center justify-center rounded-full bg-teal-50 text-teal-600 mx-auto mb-4">
                  <Smartphone size={24} />
                </div>
                <h3 className="text-lg font-black text-slate-900">{dict.avatar.recordPhone}</h3>
                <p className="mt-2 text-sm font-medium text-slate-500 max-w-sm mx-auto">
                  {dict.avatar.recordPhoneDesc}
                </p>
                <button
                  type="button"
                  onClick={createPhoneSession}
                  disabled={isCreatingPhoneSession}
                  className="mt-6 rounded-full bg-slate-950 px-8 py-3 text-sm font-bold text-white transition hover:bg-teal-700 disabled:opacity-50"
                >
                  {isCreatingPhoneSession ? dict.avatar.generating : dict.avatar.generateMobileLink}
                </button>
              </>
            ) : (
              <div className="grid gap-8 md:grid-cols-2 text-left items-center">
                <div className="mx-auto flex h-52 w-52 items-center justify-center rounded-3xl border-4 border-slate-50 bg-white p-2 shadow-inner">
                  {qrCodeUrl ? (
                    <img src={qrCodeUrl} alt="QR" className="h-full w-full" />
                  ) : (
                    <div className="h-8 w-8 animate-spin border-4 border-teal-500 border-t-transparent rounded-full" />
                  )}
                </div>
                <div className="space-y-4">
                  <div>
                    <p className="text-[10px] font-black uppercase tracking-widest text-slate-400">{dict.common.status}</p>
                    <p className="mt-1 text-sm font-bold text-teal-700 capitalize">{phoneCaptureSource.status}</p>
                  </div>
                  <div>
                    <p className="text-[10px] font-black uppercase tracking-widest text-slate-400">{dict.avatar.mobileLink}</p>
                    <p className="mt-1 break-all text-xs font-mono text-slate-500 bg-slate-50 p-3 rounded-xl border border-slate-100">
                      {phoneCaptureSource.captureUrl}
                    </p>
                  </div>
                  {phoneCaptureSource.status === "uploaded" ? (
                    <div className="flex items-center gap-2 rounded-xl bg-teal-500 p-3 text-white text-sm font-bold">
                      <CheckCircle2 size={16} /> {dict.avatar.received}
                    </div>
                  ) : (
                    <p className="text-xs font-medium text-slate-500">
                      {dict.avatar.scanQr}
                    </p>
                  )}
                  <button
                    type="button"
                    onClick={createPhoneSession}
                    className="text-xs font-bold text-slate-400 hover:text-slate-950 transition-colors"
                  >
                    {dict.avatar.resetNewLink}
                  </button>
                </div>
              </div>
            )}
            {phoneError && <p className="mt-4 text-xs font-bold text-red-500">{phoneError}</p>}
          </motion.div>
        )}
      </AnimatePresence>

      {error && (
        <div className="flex items-center gap-2 rounded-2xl bg-amber-50 p-4 text-sm font-bold text-amber-700 border border-amber-100">
          <ChevronRight size={16} /> {error}
        </div>
      )}
    </div>
  );
}
