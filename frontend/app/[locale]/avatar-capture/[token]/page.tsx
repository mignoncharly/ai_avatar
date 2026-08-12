"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { useParams } from "next/navigation";
import { Camera, CheckCircle2, RefreshCcw, Square, Upload } from "lucide-react";

import { useDictionary } from "@/lib/i18n-client";
import { apiFetch } from "@/lib/api";
import type { AvatarCaptureUploadUrlResponse, PublicAvatarCaptureSessionRead } from "@/types/api";

type UploadStatus = "checking" | "ready" | "recording" | "uploading" | "uploaded" | "expired" | "failed";

export default function AvatarCapturePage() {
  const params = useParams<{ token: string }>();
  const dict = useDictionary();
  const token = params.token;
  const [mode, setMode] = useState<"record" | "upload">("record");
  const [status, setStatus] = useState<UploadStatus>("checking");
  const [file, setFile] = useState<File | null>(null);
  const [progress, setProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const [countdown, setCountdown] = useState<number | null>(null);
  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const recorderRef = useRef<MediaRecorder | null>(null);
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
        video: { facingMode: "user", width: { ideal: 1280 }, height: { ideal: 720 } },
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.removeAttribute("src");
        videoRef.current.srcObject = stream;
        videoRef.current.controls = false;
      }
    } catch (caughtError) {
      console.error("Phone camera access failed:", caughtError);
      setError(dict.errors.generic);
    }
  }, [stopStream, dict]);

  useEffect(() => {
    async function loadSession() {
      try {
        const session = await apiFetch<PublicAvatarCaptureSessionRead>(
          `/api/v1/avatar-capture-sessions/public/${token}`,
        );
        setStatus(session.status === "uploaded" ? "uploaded" : "ready");
      } catch (caughtError) {
        setStatus("expired");
        setError(caughtError instanceof Error ? caughtError.message : dict.errors.generic);
      }
    }

    void loadSession();
  }, [token, dict]);

  useEffect(() => {
    if (mode !== "record" || file || status !== "ready") {
      stopStream();
      return;
    }

    const timeout = window.setTimeout(() => {
      void startStream();
    }, 0);

    return () => {
      window.clearTimeout(timeout);
      stopStream();
    };
  }, [file, mode, startStream, status, stopStream]);

  useEffect(() => {
    if (!file || !videoRef.current) {
      return;
    }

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

  function handleRecordClick() {
    if (status === "recording") {
      recorderRef.current?.stop();
      setStatus("ready");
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
    if (!streamRef.current) {
      setError(dict.errors.generic);
      return;
    }
    if (typeof MediaRecorder === "undefined") {
      setError(dict.errors.generic);
      return;
    }

    chunksRef.current = [];
    const mimeType = MediaRecorder.isTypeSupported("video/webm;codecs=vp9,opus")
      ? "video/webm;codecs=vp9,opus"
      : MediaRecorder.isTypeSupported("video/webm")
        ? "video/webm"
        : "";
    const recorder = new MediaRecorder(streamRef.current, mimeType ? { mimeType } : undefined);
    recorderRef.current = recorder;
    recorder.ondataavailable = (event) => {
      if (event.data.size > 0) {
        chunksRef.current.push(event.data);
      }
    };
    recorder.onstop = () => {
      const type = mimeType || "video/webm";
      setFile(new File([new Blob(chunksRef.current, { type })], `phone-source-${Date.now()}.webm`, { type }));
      stopStream();
    };
    recorder.start();
    setStatus("recording");
  }

  async function uploadPhoneVideo() {
    if (!file) {
      setError(dict.errors.missingFiles);
      return;
    }

    setStatus("uploading");
    setProgress(0);
    setError(null);

    try {
      const upload = await apiFetch<AvatarCaptureUploadUrlResponse>(
        `/api/v1/avatar-capture-sessions/public/${token}/upload-url`,
        {
          method: "POST",
          body: JSON.stringify({
            filename: file.name,
            content_type: file.type || "video/webm",
            size_bytes: file.size,
          }),
        },
      );
      await uploadFile(upload, file, setProgress);
      await apiFetch<PublicAvatarCaptureSessionRead>(`/api/v1/avatar-capture-sessions/public/${token}/complete`, {
        method: "POST",
        body: JSON.stringify({ storage_key: upload.storage_key }),
      });
      setStatus("uploaded");
      setProgress(100);
    } catch (caughtError) {
      setStatus("failed");
      setError(caughtError instanceof Error ? caughtError.message : dict.errors.generic);
    }
  }

  const canCapture = status === "ready" || status === "recording" || status === "failed";

  return (
    <main className="mx-auto max-w-3xl rounded-3xl border border-slate-200 bg-white/90 p-5 shadow-sm sm:p-8">
      <p className="text-center text-xs font-black uppercase tracking-[0.28em] text-teal-700">{dict.avatar.phoneCaptureTitle}</p>
      <h1 className="mt-3 text-center text-3xl font-black tracking-tight text-slate-950">
        {dict.avatar.recordSourceVideo}
      </h1>
      <p className="mx-auto mt-3 max-w-xl text-center text-sm font-semibold text-slate-500">
        {dict.avatar.phoneCaptureDesc}
      </p>

      <div className="mt-6 grid rounded-full border border-slate-200 bg-slate-50 p-1 text-sm font-black text-slate-500 sm:grid-cols-2">
        <button
          type="button"
          onClick={() => {
            setFile(null);
            setMode("record");
          }}
          className={`rounded-full px-4 py-3 transition ${mode === "record" ? "bg-slate-950 text-white" : ""}`}
          disabled={!canCapture}
        >
          {dict.avatar.recordCameraBtn}
        </button>
        <button
          type="button"
          onClick={() => {
            stopStream();
            setFile(null);
            setMode("upload");
          }}
          className={`rounded-full px-4 py-3 transition ${mode === "upload" ? "bg-slate-950 text-white" : ""}`}
          disabled={!canCapture}
        >
          {dict.avatar.uploadVideoBtn}
        </button>
      </div>

      <section className="mt-6 space-y-5">
        {mode === "record" ? (
          <div className="relative aspect-video overflow-hidden rounded-3xl bg-slate-950">
            <video ref={videoRef} autoPlay muted playsInline className="h-full w-full object-cover" />
            {countdown !== null ? (
              <div className="absolute inset-0 flex items-center justify-center bg-slate-950/50 text-7xl font-black text-white">
                {countdown}
              </div>
            ) : null}
          </div>
        ) : (
          <label className="block rounded-3xl border border-dashed border-slate-300 bg-slate-50 p-6 text-center">
            <Upload className="mx-auto h-9 w-9 text-teal-700" />
            <span className="mt-3 block text-sm font-black text-slate-950">{dict.avatar.chooseFootage}</span>
            <input
              type="file"
              accept="video/mp4,video/quicktime,video/webm"
              className="mt-4 block w-full text-sm font-semibold text-slate-600 file:mr-4 file:rounded-full file:border-0 file:bg-slate-950 file:px-4 file:py-2 file:text-sm file:font-bold file:text-white"
              onChange={(event) => setFile(event.target.files?.[0] ?? null)}
              disabled={!canCapture}
            />
          </label>
        )}

        <div className="rounded-3xl border border-teal-100 bg-teal-50/60 p-5 text-sm font-semibold text-slate-700">
          <p className="font-black text-slate-950">{dict.avatar.readScriptTitle}</p>
          <p className="mt-2">
            {dict.avatar.readScriptText}
          </p>
        </div>

        {file ? (
          <p className="rounded-2xl bg-slate-50 px-4 py-3 text-sm font-bold text-slate-700">{dict.avatar.selected} {file.name}</p>
        ) : null}

        {status === "uploading" ? (
          <div>
            <div className="mb-2 flex justify-between text-xs font-bold uppercase tracking-[0.2em] text-slate-500">
              <span>{dict.common.upload}</span>
              <span>{progress}%</span>
            </div>
            <div className="h-3 overflow-hidden rounded-full bg-slate-200">
              <div className="h-full rounded-full bg-teal-600 transition-all" style={{ width: `${progress}%` }} />
            </div>
          </div>
        ) : null}

        {status === "uploaded" ? (
          <p className="rounded-2xl bg-teal-50 px-4 py-3 text-sm font-black text-teal-800">
            {dict.avatar.uploadCompleteDesktop}
          </p>
        ) : null}

        {error ? <p className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-bold text-red-700">{error}</p> : null}

        <div className="flex flex-col gap-3 sm:flex-row sm:justify-center">
          {mode === "record" && status !== "uploaded" ? (
            <button
              type="button"
              onClick={handleRecordClick}
              disabled={!canCapture}
              className={`inline-flex items-center justify-center gap-2 rounded-full px-6 py-3 text-sm font-black text-white transition disabled:cursor-not-allowed disabled:opacity-60 ${
                status === "recording" ? "bg-red-600" : "bg-slate-950 hover:bg-teal-700"
              }`}
            >
              {status === "recording" ? <Square size={18} /> : <Camera size={18} />}
              {status === "recording" ? dict.common.cancel : dict.avatar.recordCameraBtn}
            </button>
          ) : null}
          {file && status !== "uploaded" ? (
            <>
              <button
                type="button"
                onClick={() => setFile(null)}
                className="inline-flex items-center justify-center gap-2 rounded-full border border-slate-200 bg-white px-6 py-3 text-sm font-black text-slate-700"
              >
                <RefreshCcw size={18} />
                {dict.avatar.chooseFootage}
              </button>
              <button
                type="button"
                onClick={uploadPhoneVideo}
                disabled={status === "uploading"}
                className="inline-flex items-center justify-center gap-2 rounded-full bg-teal-600 px-6 py-3 text-sm font-black text-white transition hover:bg-teal-700 disabled:cursor-not-allowed disabled:opacity-60"
              >
                <CheckCircle2 size={18} />
                {dict.avatar.uploadToDesktop}
              </button>
            </>
          ) : null}
        </div>
      </section>
    </main>
  );
}

function uploadFile(
  upload: AvatarCaptureUploadUrlResponse,
  file: File,
  onProgress: (progress: number) => void,
): Promise<void> {
  return new Promise((resolve, reject) => {
    const request = new XMLHttpRequest();
    request.open(upload.method, upload.upload_url);
    Object.entries(upload.headers).forEach(([key, value]) => request.setRequestHeader(key, value));
    request.upload.onprogress = (event) => {
      if (event.lengthComputable) {
        onProgress(Math.round((event.loaded / event.total) * 100));
      }
    };
    request.onload = () => {
      if (request.status >= 200 && request.status < 300) {
        onProgress(100);
        resolve();
      } else {
        reject(new Error(`Upload failed with status ${request.status}.`));
      }
    };
    request.onerror = () => reject(new Error("Upload failed before completion."));
    request.send(file);
  });
}
