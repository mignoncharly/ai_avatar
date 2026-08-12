"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import { usePathname, useRouter } from "next/navigation";
import { 
  ArrowRight, 
  Upload, 
  Video, 
  Mic, 
  Check, 
  Play, 
  Users, 
  GraduationCap, 
  Briefcase, 
  Megaphone, 
  Camera,
  X,
  FileAudio,
  CheckCircle2,
  Loader2,
  Sparkles,
  PlayCircle,
  Download,
  Share2,
  RefreshCw,
  ShieldCheck
} from "lucide-react";
import { motion } from "framer-motion";

import { OnboardingData } from "@/app/[locale]/onboarding/page";
import { ConsentRecorder } from "./ConsentRecorder";
import { useDictionary } from "@/lib/i18n-client";
import { getStoredToken } from "@/lib/auth";
import { apiFetch, authHeaders } from "@/lib/api";
import {
  uploadFilesWithCombinedProgress,
  waitForAvatarReady,
  waitForDatasetValidation,
  waitForVideoDone,
} from "@/lib/onboardingFlow";
import { localeFromPathname, withLocale } from "@/lib/routing";
import type { 
  DatasetRead, 
  DatasetUploadUrlResponse,
  DatasetValidationQueuedResponse,
  AvatarQueuedResponse,
  DownloadUrlResponse,
  ScriptGenerateResponse,
  VideoEstimateResponse,
  VideoQueuedResponse
} from "@/types/api";

// --- Step 1: Welcome ---
export function Step1Welcome({ onNext }: { onNext: () => void }) {
  const dict = useDictionary();
  return (
    <div className="flex flex-col items-center text-center">
      <div className="mb-8 flex h-20 w-20 items-center justify-center rounded-[2rem] bg-teal-600 text-white shadow-xl shadow-teal-100">
        <Play size={40} fill="currentColor" />
      </div>
      <h1 className="text-4xl font-black tracking-tight text-slate-950 md:text-5xl">
        {dict.onboarding.welcomeTitle.split("<br />")[0]} <br /> {dict.onboarding.welcomeTitle.split("<br />")[1]}
      </h1>
      <p className="mt-6 max-w-lg text-lg text-slate-600">
        {dict.onboarding.welcomeDesc}
      </p>

      <div className="mt-12 grid w-full gap-4 md:grid-cols-3">
        {[
          { icon: Upload, title: dict.onboarding.step1Title, desc: dict.onboarding.step1Desc },
          { icon: Users, title: dict.onboarding.intentTitle, desc: dict.onboarding.intentDesc },
          { icon: Video, title: dict.onboarding.trainingTitle, desc: dict.onboarding.trainingDesc },
        ].map((item, idx) => (
          <div key={idx} className="flex flex-col items-center rounded-3xl border border-slate-100 bg-white p-6 shadow-sm">
            <div className="mb-4 flex h-12 w-12 items-center justify-center rounded-2xl bg-slate-50 text-teal-600">
              <item.icon size={24} />
            </div>
            <h3 className="text-sm font-bold text-slate-900">{item.title}</h3>
            <p className="mt-2 text-xs text-slate-500 leading-relaxed">{item.desc}</p>
          </div>
        ))}
      </div>

      <button
        onClick={onNext}
        className="mt-12 flex items-center gap-2 rounded-full bg-slate-950 px-10 py-4 text-lg font-bold text-white shadow-xl shadow-slate-200 transition-transform hover:scale-105 active:scale-95"
      >
        {dict.onboarding.startSetup} <ArrowRight size={20} />
      </button>
    </div>
  );
}

// --- Step 2: Intent ---
export function Step2Intent({ 
  data, 
  onUpdate, 
  onNext, 
  onBack 
}: { 
  data: OnboardingData; 
  onUpdate: (u: Partial<OnboardingData>) => void; 
  onNext: () => void;
  onBack: () => void;
}) {
  const dict = useDictionary();
  const intents = [
    { id: "personal", label: dict.onboarding.intentPersonal, icon: Users },
    { id: "explainer", label: dict.onboarding.intentExplainer, icon: Play },
    { id: "course", label: dict.onboarding.intentCourse, icon: GraduationCap },
    { id: "agency", label: dict.onboarding.intentAgency, icon: Briefcase },
    { id: "social", label: dict.onboarding.intentSocial, icon: Megaphone },
  ];

  return (
    <div className="flex flex-col">
      <h1 className="text-3xl font-black tracking-tight text-slate-950">
        {dict.onboarding.intentTitle.split("<br />")[0]} <br /> {dict.onboarding.intentTitle.split("<br />")[1]}
      </h1>
      <p className="mt-4 text-slate-600">
        {dict.onboarding.intentDesc}
      </p>

      <div className="mt-10 grid gap-3">
        {intents.map((intent) => (
          <button
            key={intent.id}
            onClick={() => onUpdate({ intent: intent.id })}
            className={`flex items-center gap-4 rounded-2xl border p-5 transition-all ${
              data.intent === intent.id
                ? "border-teal-600 bg-teal-50 ring-1 ring-teal-600"
                : "border-slate-200 bg-white hover:border-slate-300"
            }`}
          >
            <div className={`flex h-10 w-10 items-center justify-center rounded-xl ${
              data.intent === intent.id ? "bg-teal-600 text-white" : "bg-slate-100 text-slate-500"
            }`}>
              <intent.icon size={20} />
            </div>
            <span className={`font-bold ${data.intent === intent.id ? "text-teal-900" : "text-slate-700"}`}>
              {intent.label}
            </span>
            {data.intent === intent.id && <Check className="ml-auto text-teal-600" size={20} />}
          </button>
        ))}
      </div>

      <div className="mt-12 flex items-center justify-between">
        <button onClick={onBack} className="font-bold text-slate-400 hover:text-slate-600">{dict.common.back}</button>
        <button
          onClick={onNext}
          disabled={!data.intent}
          className="flex items-center gap-2 rounded-full bg-slate-950 px-8 py-3 text-sm font-bold text-white shadow-lg transition-transform hover:scale-105 disabled:opacity-50"
        >
          {dict.common.continue} <ArrowRight size={18} />
        </button>
      </div>
    </div>
  );
}

// --- Step 3: Training Video ---
export function Step3TrainingVideo({ 
  data, 
  onUpdate, 
  onNext, 
  onBack 
}: { 
  data: OnboardingData; 
  onUpdate: (u: Partial<OnboardingData>) => void; 
  onNext: () => void;
  onBack: () => void;
}) {
  const dict = useDictionary();
  const [isDragging, setIsDragging] = useState(false);

  const handleFile = (file: File) => {
    if (file.type.startsWith("video/")) {
      onUpdate({ trainingVideo: file });
    }
  };

  return (
    <div className="flex flex-col">
      <h1 className="text-3xl font-black tracking-tight text-slate-950">
        {dict.onboarding.trainingTitle.split("<br />")[0]} <br /> {dict.onboarding.trainingTitle.split("<br />")[1]}
      </h1>
      <p className="mt-4 text-slate-600">
        {dict.onboarding.trainingDesc} 
      </p>

      <div className="mt-10 grid gap-8 lg:grid-cols-[1fr_280px]">
        <div className="flex flex-col gap-6">
          {!data.trainingVideo ? (
            <div
              onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={(e) => { e.preventDefault(); setIsDragging(false); handleFile(e.dataTransfer.files[0]); }}
              className={`relative flex min-h-[300px] flex-col items-center justify-center rounded-[2.5rem] border-2 border-dashed transition-colors ${
                isDragging ? "border-teal-600 bg-teal-50" : "border-slate-200 bg-white"
              }`}
            >
              <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-slate-50 text-teal-600">
                <Upload size={32} />
              </div>
              <p className="text-lg font-bold text-slate-900">{dict.onboarding.dragDropVideo}</p>
              <p className="mt-2 text-sm text-slate-500">{dict.onboarding.browseFiles}</p>
              <input
                type="file"
                accept="video/*"
                onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
                className="absolute inset-0 cursor-pointer opacity-0"
              />
            </div>
          ) : (
            <div className="relative overflow-hidden rounded-[2.5rem] bg-slate-900 shadow-2xl">
              <video 
                src={URL.createObjectURL(data.trainingVideo)} 
                controls 
                className="aspect-video w-full object-cover"
              />
              <button 
                onClick={() => onUpdate({ trainingVideo: null })}
                className="absolute top-4 right-4 flex h-10 w-10 items-center justify-center rounded-full bg-white/20 text-white backdrop-blur-md hover:bg-white/40 transition-colors"
              >
                <X size={20} />
              </button>
            </div>
          )}
        </div>

        <div className="rounded-3xl border border-slate-100 bg-white p-6 shadow-sm">
          <h3 className="text-sm font-black uppercase tracking-widest text-slate-400">{dict.onboarding.requirements}</h3>
          <ul className="mt-4 space-y-3">
            {[
              dict.onboarding.reqFace,
              dict.onboarding.reqLighting,
              dict.onboarding.reqQuiet,
              dict.onboarding.req1080p,
              dict.onboarding.reqDuration,
              dict.onboarding.reqNoCuts,
            ].map((req, i) => (
              <li key={i} className="flex items-start gap-3 text-sm font-bold text-slate-600">
                <div className="mt-1 flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-teal-50 text-teal-600">
                  <Check size={10} strokeWidth={4} />
                </div>
                {req}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="mt-12 flex items-center justify-between">
        <button onClick={onBack} className="font-bold text-slate-400 hover:text-slate-600">{dict.common.back}</button>
        <button
          onClick={onNext}
          disabled={!data.trainingVideo}
          className="flex items-center gap-2 rounded-full bg-slate-950 px-8 py-3 text-sm font-bold text-white shadow-lg transition-transform hover:scale-105 disabled:opacity-50"
        >
          {dict.onboarding.looksGood} <ArrowRight size={18} />
        </button>
      </div>
    </div>
  );
}

// --- Step 4: Voice Audio ---
export function Step4VoiceAudio({ 
  data, 
  onUpdate, 
  onNext, 
  onBack 
}: { 
  data: OnboardingData; 
  onUpdate: (u: Partial<OnboardingData>) => void; 
  onNext: () => void;
  onBack: () => void;
}) {
  const dict = useDictionary();
  const [isDragging, setIsDragging] = useState(false);

  const handleFile = (file: File) => {
    if (file.type.startsWith("audio/") || file.type === "video/mp4") {
      onUpdate({ voiceAudio: file });
    }
  };

  return (
    <div className="flex flex-col">
      <h1 className="text-3xl font-black tracking-tight text-slate-950">
        {dict.onboarding.voiceTitle.split("<br />")[0]} <br /> {dict.onboarding.voiceTitle.split("<br />")[1]}
      </h1>
      <p className="mt-4 text-slate-600">
        {dict.onboarding.voiceDesc}
      </p>

      <div className="mt-10 grid gap-8 lg:grid-cols-[1fr_280px]">
        <div className="flex flex-col gap-6">
          {!data.voiceAudio ? (
            <div
              onDragOver={(e) => { e.preventDefault(); setIsDragging(true); }}
              onDragLeave={() => setIsDragging(false)}
              onDrop={(e) => { e.preventDefault(); setIsDragging(false); handleFile(e.dataTransfer.files[0]); }}
              className={`relative flex min-h-[300px] flex-col items-center justify-center rounded-[2.5rem] border-2 border-dashed transition-colors ${
                isDragging ? "border-teal-600 bg-teal-50" : "border-slate-200 bg-white"
              }`}
            >
              <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-slate-50 text-teal-600">
                <Mic size={32} />
              </div>
              <p className="text-lg font-bold text-slate-900">{dict.onboarding.uploadVoice}</p>
              <p className="mt-2 text-sm text-slate-500">{dict.onboarding.voiceFormats}</p>
              <input
                type="file"
                accept="audio/*,video/mp4"
                onChange={(e) => e.target.files?.[0] && handleFile(e.target.files[0])}
                className="absolute inset-0 cursor-pointer opacity-0"
              />
            </div>
          ) : (
            <div className="flex flex-col gap-4 rounded-[2.5rem] border border-slate-200 bg-white p-8">
              <div className="flex items-center gap-4">
                <div className="flex h-12 w-12 items-center justify-center rounded-full bg-teal-50 text-teal-600">
                  <FileAudio size={24} />
                </div>
                <div className="flex-1 overflow-hidden">
                  <p className="truncate font-bold text-slate-900">{data.voiceAudio.name}</p>
                  <p className="text-xs text-slate-500">{(data.voiceAudio.size / 1024 / 1024).toFixed(1)} MB</p>
                </div>
                <button 
                  onClick={() => onUpdate({ voiceAudio: null })}
                  className="text-slate-400 hover:text-red-500 transition-colors"
                >
                  <X size={20} />
                </button>
              </div>
              <audio 
                src={URL.createObjectURL(data.voiceAudio)} 
                controls 
                className="w-full"
              />
            </div>
          )}
        </div>

        <div className="rounded-3xl border border-slate-100 bg-white p-6 shadow-sm">
          <h3 className="text-sm font-black uppercase tracking-widest text-slate-400">{dict.onboarding.requirements}</h3>
          <ul className="mt-4 space-y-3">
            {[
              dict.onboarding.reqVoiceDuration,
              dict.onboarding.reqClearSpeech,
              dict.onboarding.reqMinNoise,
              dict.onboarding.reqNoMusic,
              dict.onboarding.reqVoiceFormats,
            ].map((req, i) => (
              <li key={i} className="flex items-start gap-3 text-sm font-bold text-slate-600">
                <div className="mt-1 flex h-4 w-4 shrink-0 items-center justify-center rounded-full bg-teal-50 text-teal-600">
                  <Check size={10} strokeWidth={4} />
                </div>
                {req}
              </li>
            ))}
          </ul>
        </div>
      </div>

      <div className="mt-12 flex items-center justify-between">
        <button onClick={onBack} className="font-bold text-slate-400 hover:text-slate-600">{dict.common.back}</button>
        <button
          onClick={onNext}
          disabled={!data.voiceAudio}
          className="flex items-center gap-2 rounded-full bg-slate-950 px-8 py-3 text-sm font-bold text-white shadow-lg transition-transform hover:scale-105 disabled:opacity-50"
        >
          {dict.common.continue} <ArrowRight size={18} />
        </button>
      </div>
    </div>
  );
}

// --- Step 5: Consent ---
export function Step5Consent({ 
  data, 
  onUpdate, 
  onNext, 
  onBack 
}: { 
  data: OnboardingData; 
  onUpdate: (u: Partial<OnboardingData>) => void; 
  onNext: () => void;
  onBack: () => void;
}) {
  const dict = useDictionary();
  const [mode, setMode] = useState<"choose" | "record" | "upload">("choose");
  const [hasConsented, setHasConsented] = useState(false);

  return (
    <div className="flex flex-col">
      <h1 className="text-3xl font-black tracking-tight text-slate-950">
        {dict.onboarding.consentTitle.split("<br />")[0]} <br /> {dict.onboarding.consentTitle.split("<br />")[1]}
      </h1>
      <p className="mt-4 text-slate-600">
        {dict.onboarding.consentDesc}
      </p>

      {mode === "choose" && !data.consentVideo && (
        <div className="mt-10 grid gap-4 sm:grid-cols-2">
          <button
            onClick={() => setMode("record")}
            className="group flex flex-col items-center justify-center rounded-[2.5rem] border border-slate-200 bg-white p-10 transition-all hover:border-teal-600 hover:bg-teal-50"
          >
            <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-slate-50 text-slate-950 group-hover:bg-teal-600 group-hover:text-white transition-colors">
              <Camera size={32} />
            </div>
            <span className="text-lg font-bold text-slate-900">{dict.onboarding.recordCamera}</span>
            <p className="mt-2 text-center text-sm text-slate-500">{dict.onboarding.recordCameraDesc}</p>
          </button>
          
          <div className="relative flex flex-col items-center justify-center rounded-[2.5rem] border border-slate-200 bg-white p-10 transition-all hover:border-teal-600 hover:bg-teal-50">
            <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-slate-50 text-slate-950">
              <Upload size={32} />
            </div>
            <span className="text-lg font-bold text-slate-900">{dict.onboarding.uploadDevice}</span>
            <p className="mt-2 text-center text-sm text-slate-500">{dict.onboarding.uploadDeviceDesc}</p>
            <input
              type="file"
              accept="video/*"
              onChange={(e) => e.target.files?.[0] && onUpdate({ consentVideo: e.target.files[0] })}
              className="absolute inset-0 cursor-pointer opacity-0"
            />
          </div>
        </div>
      )}

      {(mode === "record" || data.consentVideo) && (
        <div className="mt-10">
          {!data.consentVideo ? (
            <ConsentRecorder onComplete={(file) => onUpdate({ consentVideo: file })} />
          ) : (
            <div className="flex flex-col gap-6">
              <div className="relative aspect-video w-full overflow-hidden rounded-[2.5rem] bg-slate-900 shadow-2xl">
                <video 
                  src={URL.createObjectURL(data.consentVideo)} 
                  controls 
                  className="h-full w-full object-cover"
                />
                <button 
                  onClick={() => onUpdate({ consentVideo: null })}
                  className="absolute top-4 right-4 flex h-10 w-10 items-center justify-center rounded-full bg-white/20 text-white backdrop-blur-md hover:bg-white/40 transition-colors"
                >
                  <X size={20} />
                </button>
              </div>

              <div className="rounded-3xl bg-slate-950 p-8 text-white">
                <p className="text-xs font-black uppercase tracking-[0.2em] text-teal-400">{dict.onboarding.consentScriptTitle}</p>
                <p className="mt-4 text-xl font-bold leading-relaxed">
                  &quot;{dict.onboarding.consentScriptText}&quot;
                </p>
              </div>

              <label className="flex items-center gap-4 cursor-pointer select-none">
                <div className="relative flex items-center justify-center">
                  <input
                    type="checkbox"
                    checked={hasConsented}
                    onChange={(e) => setHasConsented(e.target.checked)}
                    className="peer h-6 w-6 cursor-pointer appearance-none rounded-lg border-2 border-slate-200 transition-all checked:border-teal-600 checked:bg-teal-600"
                  />
                  <Check size={14} className="absolute text-white opacity-0 peer-checked:opacity-100 transition-opacity" strokeWidth={4} />
                </div>
                <span className="text-sm font-bold text-slate-700">
                  {dict.onboarding.confirmConsentCheckbox}
                </span>
              </label>
            </div>
          )}
        </div>
      )}

      <div className="mt-12 flex items-center justify-between">
        <button 
          onClick={() => { if (mode === "choose") onBack(); else setMode("choose"); }} 
          className="font-bold text-slate-400 hover:text-slate-600"
        >
          Back
        </button>
        <button
          onClick={onNext}
          disabled={!data.consentVideo || !hasConsented}
          className="flex items-center gap-2 rounded-full bg-slate-950 px-8 py-3 text-sm font-bold text-white shadow-lg transition-transform hover:scale-105 disabled:opacity-50"
        >
          {dict.onboarding.confirmConsentBtn} <ArrowRight size={18} />
        </button>
      </div>
    </div>
  );
}

// --- Step 6: Review ---
export function Step6Review({ 
  data, 
  onNext, 
  onBack 
}: { 
  data: OnboardingData; 
  onNext: () => void;
  onBack: () => void;
}) {
  const dict = useDictionary();
  return (
    <div className="flex flex-col">
      <h1 className="text-3xl font-black tracking-tight text-slate-950">
        {dict.onboarding.reviewTitle}
      </h1>
      <p className="mt-4 text-slate-600">
        {dict.onboarding.reviewDesc}
      </p>

      <div className="mt-10 space-y-4">
        {[
          { label: dict.dashboard.trainingVideoLabel, file: data.trainingVideo, icon: Video },
          { label: dict.onboarding.uploadVoice, file: data.voiceAudio, icon: Mic },
          { label: dict.onboarding.recordCamera, file: data.consentVideo, icon: ShieldCheck },
        ].map((item, idx) => (
          <div key={idx} className="flex items-center gap-4 rounded-2xl border border-slate-200 bg-white p-4">
            <div className="flex h-12 w-12 items-center justify-center rounded-xl bg-slate-50 text-slate-900">
              <item.icon size={24} />
            </div>
            <div className="flex-1 overflow-hidden">
              <p className="text-xs font-black uppercase tracking-wider text-slate-400">{item.label}</p>
              <p className="truncate font-bold text-slate-900">{item.file?.name}</p>
            </div>
            <div className="flex items-center gap-2 rounded-full bg-teal-50 px-3 py-1 text-xs font-bold text-teal-700">
              <Check size={12} strokeWidth={3} /> {dict.onboarding.ready}
            </div>
          </div>
        ))}
      </div>

      <div className="mt-8 rounded-3xl bg-amber-50 p-6 border border-amber-100">
        <p className="text-sm font-bold text-amber-900 leading-relaxed">
          <span className="mr-2">💡</span>
          {dict.onboarding.creationNote}
        </p>
      </div>

      <div className="mt-12 flex items-center justify-between">
        <button onClick={onBack} className="font-bold text-slate-400 hover:text-slate-600">{dict.common.back}</button>
        <button
          onClick={onNext}
          className="flex items-center gap-2 rounded-full bg-slate-950 px-10 py-4 text-base font-bold text-white shadow-xl transition-transform hover:scale-105"
        >
          {dict.onboarding.createMyAvatar} <ArrowRight size={20} />
        </button>
      </div>
    </div>
  );
}

// --- Step 7: Avatar Creation Progress ---
export function Step7AvatarProgress({
  data,
  onUpdate,
  onNext,
}: {
  data: OnboardingData;
  onUpdate: (u: Partial<OnboardingData>) => void;
  onNext: () => void;
}) {
  const dict = useDictionary();
  const [status, setStatus] = useState<"uploading" | "validating" | "creating" | "ready" | "failed">("uploading");
  const [uploadProgress, setUploadProgress] = useState(0);
  const [error, setError] = useState<string | null>(null);
  const startedRef = useRef(false);

  const startCreation = useCallback(async () => {
    const token = getStoredToken();
    if (!token || !data.trainingVideo || !data.voiceAudio || !data.consentVideo) {
      setStatus("failed");
      setError(dict.errors.missingFiles);
      return;
    }

    try {
      const dataset = await apiFetch<DatasetRead>("/api/v1/datasets", {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify({
          video_filename: data.trainingVideo.name,
          audio_filename: data.voiceAudio.name,
        }),
      });

      const [videoUpload, audioUpload, consentUpload] = await Promise.all([
        apiFetch<DatasetUploadUrlResponse>(`/api/v1/datasets/${dataset.id}/upload-url`, {
          method: "POST",
          headers: authHeaders(token),
          body: JSON.stringify({
            file_type: "video",
            content_type: data.trainingVideo.type,
            size_bytes: data.trainingVideo.size,
          }),
        }),
        apiFetch<DatasetUploadUrlResponse>(`/api/v1/datasets/${dataset.id}/upload-url`, {
          method: "POST",
          headers: authHeaders(token),
          body: JSON.stringify({
            file_type: "audio",
            content_type: data.voiceAudio.type,
            size_bytes: data.voiceAudio.size,
          }),
        }),
        apiFetch<DatasetUploadUrlResponse>("/api/v1/avatars/consent-upload-url", {
          method: "POST",
          headers: authHeaders(token),
          body: JSON.stringify({
            filename: data.consentVideo.name,
            content_type: data.consentVideo.type,
            size_bytes: data.consentVideo.size,
          }),
        }),
      ]);

      await uploadFilesWithCombinedProgress(
        [
          { upload: videoUpload, file: data.trainingVideo },
          { upload: audioUpload, file: data.voiceAudio },
          { upload: consentUpload, file: data.consentVideo },
        ],
        setUploadProgress,
      );

      setStatus("validating");
      const queued = await apiFetch<DatasetValidationQueuedResponse>(`/api/v1/datasets/${dataset.id}/complete-upload`, {
        method: "POST",
        headers: authHeaders(token),
      });
      if (!queued.queued) {
        throw new Error("Dataset validation could not be queued.");
      }

      const validatedDataset = await waitForDatasetValidation(token, dataset.id);
      if (validatedDataset.validation_status !== "valid") {
        const message =
          typeof validatedDataset.validation_report?.message === "string"
            ? validatedDataset.validation_report.message
            : "Dataset validation failed. Replace the files and try again.";
        throw new Error(message);
      }

      setStatus("creating");
      const avatarJob = await apiFetch<AvatarQueuedResponse>("/api/v1/avatars", {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify({
          dataset_id: dataset.id,
          name: data.cloneName,
          consent_video_storage_key: consentUpload.storage_key,
        }),
      });
      onUpdate({ avatarId: avatarJob.avatar.id });
      if (!avatarJob.queued) {
        throw new Error("Avatar creation could not be queued.");
      }

      const readyAvatar = await waitForAvatarReady(token, avatarJob.avatar.id);
      onUpdate({ avatarId: readyAvatar.id });
      setStatus("ready");
      onNext();
    } catch (err) {
      setStatus("failed");
      setError(err instanceof Error ? err.message : "Avatar creation failed.");
    }
  }, [data.cloneName, data.consentVideo, data.trainingVideo, data.voiceAudio, onNext, onUpdate]);

  useEffect(() => {
    if (startedRef.current) {
      return;
    }
    startedRef.current = true;
    const timeout = window.setTimeout(() => void startCreation(), 0);
    return () => window.clearTimeout(timeout);
  }, [startCreation]);

  const steps = [
    { label: dict.onboarding.filesUploaded, state: status === "uploading" ? "active" : "done" },
    { label: dict.onboarding.datasetCheck, state: status === "validating" ? "active" : ["creating", "ready"].includes(status) ? "done" : "pending" },
    { label: dict.onboarding.voiceCreation, state: status === "creating" ? "active" : status === "ready" ? "done" : "pending" },
    { label: dict.onboarding.avatarCreation, state: status === "ready" ? "done" : status === "creating" ? "active" : "pending" },
  ] as const;

  return (
    <div className="flex flex-col items-center text-center">
      <div className="mb-8 flex h-20 w-20 items-center justify-center rounded-[2rem] bg-teal-50 text-teal-600">
        {status === "failed" ? <X size={40} /> : <Loader2 size={40} className="animate-spin" />}
      </div>
      <h1 className="text-3xl font-black tracking-tight text-slate-950">{dict.onboarding.creatingTitle}</h1>
      <p className="mt-4 max-w-md text-slate-600">
        {dict.onboarding.creatingDesc}
      </p>

      <div className="mt-12 w-full max-w-md space-y-8">
        <div className="space-y-2">
          <div className="flex justify-between text-xs font-black uppercase tracking-widest text-slate-400">
            <span>{status === "uploading" ? dict.onboarding.uploadingFiles : dict.onboarding.uploadComplete}</span>
            <span>{uploadProgress}%</span>
          </div>
          <div className="h-3 overflow-hidden rounded-full bg-slate-100">
            <motion.div animate={{ width: `${uploadProgress}%` }} className="h-full bg-teal-600" />
          </div>
        </div>

        <div className="space-y-4">
          {steps.map((step) => (
            <ProgressRow key={step.label} label={step.label} state={step.state} />
          ))}
        </div>
      </div>

      {status === "failed" ? (
        <div className="mt-8 rounded-2xl bg-red-50 p-4 text-sm font-bold text-red-700">{error}</div>
      ) : null}
    </div>
  );
}

// --- Step 8: Avatar Ready ---
export function Step8AvatarReady({ data, onNext }: { data: OnboardingData; onNext: () => void }) {
  const dict = useDictionary();
  return (
    <div className="flex flex-col items-center text-center">
      <div className="mb-8 flex h-20 w-20 items-center justify-center rounded-[2rem] bg-teal-600 text-white shadow-xl shadow-teal-100">
        <CheckCircle2 size={40} />
      </div>
      <h1 className="text-4xl font-black tracking-tight text-slate-950">{dict.onboarding.avatarReadyTitle}</h1>
      <p className="mt-4 max-w-md text-slate-600">
        {dict.onboarding.avatarReadyDesc}
      </p>

      <div className="mt-12 flex w-full max-w-sm flex-col gap-6 rounded-[3rem] border border-slate-200 bg-white p-8 shadow-sm">
        <div className="relative aspect-square overflow-hidden rounded-2xl bg-slate-900">
          <div className="absolute inset-0 flex flex-col items-center justify-center gap-4 text-white/50">
            <Users size={64} />
            <p className="text-xs font-bold uppercase tracking-widest">{dict.onboarding.avatarPreview}</p>
          </div>
        </div>
        <div className="text-left">
          <p className="text-xs font-black uppercase tracking-[0.2em] text-slate-400">{dict.onboarding.avatarName}</p>
          <p className="mt-1 text-xl font-black text-slate-950">{data.cloneName}</p>
        </div>
      </div>

      <button
        onClick={onNext}
        className="mt-12 flex items-center gap-2 rounded-full bg-slate-950 px-10 py-4 text-lg font-bold text-white shadow-xl shadow-slate-200 transition-transform hover:scale-105 active:scale-95"
      >
        {dict.onboarding.generateFirstVideo} <ArrowRight size={20} />
      </button>
    </div>
  );
}

// --- Step 9: Video Setup ---
export function Step9VideoSetup({
  data,
  onUpdate,
  onNext,
  onBack,
}: {
  data: OnboardingData;
  onUpdate: (u: Partial<OnboardingData>) => void;
  onNext: () => void;
  onBack: () => void;
}) {
  const dict = useDictionary();
  const [inputType, setInputType] = useState<"topic" | "script">(data.videoInputType);
  const [text, setText] = useState(data.videoPrompt);
  const [tone, setTone] = useState(data.videoTone);
  const [isPreparing, setIsPreparing] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function prepareScript() {
    const token = getStoredToken();
    if (!token) {
      setError(dict.errors.unauthorized);
      return;
    }

    try {
      setError(null);
      setIsPreparing(true);
      const prompt = text.trim();
      if (inputType === "script") {
        onUpdate({ videoInputType: inputType, videoPrompt: prompt, videoTone: tone, script: prompt });
        onNext();
        return;
      }

      const response = await apiFetch<ScriptGenerateResponse>("/api/v1/scripts/generate", {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify({
          topic: `${prompt}\nTone: ${tone}`,
          language: "English",
        }),
      });
      onUpdate({ videoInputType: inputType, videoPrompt: prompt, videoTone: tone, script: response.script });
      onNext();
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Script preparation failed.");
    } finally {
      setIsPreparing(false);
    }
  }

  return (
    <div className="flex flex-col">
      <h1 className="text-3xl font-black tracking-tight text-slate-950">{dict.onboarding.step9Title}</h1>
      <p className="mt-4 text-slate-600">{dict.onboarding.step9Desc}</p>

      <div className="mt-10 space-y-8">
        <div className="grid gap-3 sm:grid-cols-2">
          {(["topic", "script"] as const).map((mode) => (
            <button
              key={mode}
              type="button"
              onClick={() => setInputType(mode)}
              className={`rounded-2xl border px-6 py-4 text-sm font-black uppercase tracking-[0.2em] transition-all ${
                inputType === mode
                  ? "border-slate-950 bg-slate-950 text-white shadow-lg"
                  : "border-slate-200 bg-white text-slate-600 hover:border-slate-300"
              }`}
            >
              {mode === "topic" ? dict.onboarding.generateFromTopic : dict.onboarding.pasteMyScript}
            </button>
          ))}
        </div>

        <label className="block">
          <span className="text-sm font-bold text-slate-700">{inputType === "topic" ? dict.dashboard.topicLabel : dict.dashboard.scriptLabel}</span>
          <textarea
            value={text}
            onChange={(event) => setText(event.target.value)}
            rows={6}
            placeholder={inputType === "topic" ? dict.dashboard.topicPlaceholder : dict.dashboard.scriptPlaceholder}
            className="mt-2 w-full rounded-[2rem] border border-slate-200 bg-white px-6 py-5 outline-none ring-teal-600 transition focus:ring-2"
          />
        </label>

        <label className="block">
          <span className="text-sm font-bold text-slate-700">{dict.onboarding.videoTone}</span>
          <div className="mt-2 flex flex-wrap gap-2">
            {[dict.onboarding.toneProfessional, dict.onboarding.toneFriendly, dict.onboarding.toneSales, dict.onboarding.toneEducational, dict.onboarding.toneSocial].map((toneOption) => (
              <button
                key={toneOption}
                type="button"
                onClick={() => setTone(toneOption)}
                className={`rounded-full px-4 py-2 text-xs font-bold transition-all ${
                  tone === toneOption ? "bg-teal-600 text-white" : "bg-slate-100 text-slate-600 hover:bg-slate-200"
                }`}
              >
                {toneOption}
              </button>
            ))}
          </div>
        </label>
      </div>

      {error ? <p className="mt-6 rounded-2xl bg-red-50 p-4 text-sm font-bold text-red-700">{error}</p> : null}

      <div className="mt-12 flex items-center justify-between">
        <button onClick={onBack} className="font-bold text-slate-400 hover:text-slate-600">{dict.common.back}</button>
        <button
          onClick={() => void prepareScript()}
          disabled={text.trim().length < 5 || isPreparing}
          className="flex items-center gap-2 rounded-full bg-slate-950 px-8 py-3 text-sm font-bold text-white shadow-lg transition-transform hover:scale-105 disabled:opacity-50"
        >
          {isPreparing ? dict.dashboard.queueing : dict.onboarding.scriptPreview} <ArrowRight size={18} />
        </button>
      </div>
    </div>
  );
}

// --- Step 10: Video Preview ---
export function Step10VideoPreview({
  data,
  onUpdate,
  onNext,
  onBack,
}: {
  data: OnboardingData;
  onUpdate: (u: Partial<OnboardingData>) => void;
  onNext: () => void;
  onBack: () => void;
}) {
  const dict = useDictionary();
  const [script, setScript] = useState(data.script);
  const [estimatedCredits, setEstimatedCredits] = useState<number | null>(null);

  useEffect(() => {
    const timeout = window.setTimeout(async () => {
      try {
        const estimate = await apiFetch<VideoEstimateResponse>("/api/v1/videos/estimate-credits", {
          method: "POST",
          body: JSON.stringify({ input_type: "script", script, topic: null }),
        });
        setEstimatedCredits(estimate.estimated_credits);
      } catch {
        setEstimatedCredits(null);
      }
    }, 350);
    return () => window.clearTimeout(timeout);
  }, [script]);

  return (
    <div className="flex flex-col">
      <h1 className="text-3xl font-black tracking-tight text-slate-950">{dict.onboarding.step10Title}</h1>
      <p className="mt-4 text-slate-600">{dict.onboarding.step10Desc}</p>

      <div className="mt-10 grid gap-8 lg:grid-cols-[1fr_300px]">
        <label className="block rounded-[2.5rem] border border-slate-200 bg-white p-8 shadow-sm">
          <span className="text-xs font-black uppercase tracking-[0.2em] text-teal-600">{dict.onboarding.scriptPreview}</span>
          <textarea
            value={script}
            onChange={(event) => setScript(event.target.value)}
            rows={12}
            className="mt-6 w-full resize-none bg-transparent text-lg leading-8 text-slate-700 outline-none"
          />
        </label>

        <div className="rounded-3xl bg-slate-950 p-6 text-white">
          <p className="text-xs font-black uppercase tracking-wider text-slate-500">{dict.onboarding.selectedAvatar}</p>
          <p className="mt-2 font-bold">{data.cloneName}</p>
          <div className="mt-6 space-y-3">
            <div className="flex justify-between text-xs">
              <span className="text-slate-400">{"Source"}</span>
              <span className="font-bold">{data.videoInputType === "topic" ? dict.onboarding.generatedFromTopic : dict.onboarding.pastedScript}</span>
            </div>
            <div className="flex justify-between text-xs">
              <span className="text-slate-400">{"Tone"}</span>
              <span className="font-bold">{data.videoTone}</span>
            </div>
            <div className="flex justify-between text-xs">
              <span className="text-slate-400">{dict.dashboard.estimatedCredits}</span>
              <span className="font-bold text-teal-400">{estimatedCredits ?? "Calculating..."}</span>
            </div>
          </div>
        </div>
      </div>

      <div className="mt-12 flex items-center justify-between">
        <button onClick={onBack} className="font-bold text-slate-400 hover:text-slate-600">{dict.onboarding.editPrompt}</button>
        <button
          onClick={() => {
            onUpdate({ script });
            onNext();
          }}
          disabled={script.trim().length < 10}
          className="flex items-center gap-2 rounded-full bg-slate-950 px-10 py-4 text-base font-bold text-white shadow-xl transition-transform hover:scale-105 disabled:opacity-50"
        >
          {dict.dashboard.generateVideo} <ArrowRight size={20} />
        </button>
      </div>
    </div>
  );
}

// --- Step 11: Video Progress ---
export function Step11VideoProgress({
  data,
  onUpdate,
  onNext,
}: {
  data: OnboardingData;
  onUpdate: (u: Partial<OnboardingData>) => void;
  onNext: () => void;
}) {
  const dict = useDictionary();
  const [status, setStatus] = useState<"queueing" | "processing" | "done" | "failed">("queueing");
  const [error, setError] = useState<string | null>(null);
  const startedRef = useRef(false);

  const startVideo = useCallback(async () => {
    const token = getStoredToken();
    if (!token || !data.avatarId || !data.script.trim()) {
      setStatus("failed");
      setError(dict.errors.missingFiles);
      return;
    }

    try {
      const queued = await apiFetch<VideoQueuedResponse>("/api/v1/videos", {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify({
          avatar_id: data.avatarId,
          input_type: "script",
          topic: null,
          script: data.script,
        }),
      });
      onUpdate({ videoId: queued.video.id });
      if (!queued.queued) {
        throw new Error("Video generation could not be queued.");
      }

      setStatus("processing");
      const video = await waitForVideoDone(token, queued.video.id);
      const download = await apiFetch<DownloadUrlResponse>(`/api/v1/videos/${video.id}/download-url`, {
        headers: authHeaders(token),
      });
      onUpdate({ videoId: video.id, videoUrl: download.download_url });
      setStatus("done");
      onNext();
    } catch (caughtError) {
      setStatus("failed");
      setError(caughtError instanceof Error ? caughtError.message : "Video generation failed.");
    }
  }, [data.avatarId, data.script, onNext, onUpdate]);

  useEffect(() => {
    if (startedRef.current) {
      return;
    }
    startedRef.current = true;
    const timeout = window.setTimeout(() => void startVideo(), 0);
    return () => window.clearTimeout(timeout);
  }, [startVideo]);

  const steps = [
    { label: dict.onboarding.scriptReady, state: "done" },
    { label: dict.onboarding.voiceGenerated, state: status === "processing" ? "active" : status === "done" ? "done" : "pending" },
    { label: dict.onboarding.avatarVideoRendering, state: status === "processing" ? "active" : status === "done" ? "done" : "pending" },
    { label: dict.onboarding.finalProcessing, state: status === "done" ? "done" : status === "failed" ? "pending" : "active" },
  ] as const;

  return (
    <div className="flex flex-col items-center text-center">
      <div className="mb-8 flex h-20 w-20 items-center justify-center rounded-[2rem] bg-teal-50 text-teal-600">
        {status === "failed" ? <X size={40} /> : <Sparkles size={40} className="animate-pulse" />}
      </div>
      <h1 className="text-3xl font-black tracking-tight text-slate-950">{dict.onboarding.step11Title}</h1>
      <p className="mt-4 max-w-md text-slate-600">
        {dict.onboarding.step11Desc}
      </p>

      <div className="mt-12 w-full max-w-md space-y-4">
        {steps.map((step) => (
          <ProgressRow key={step.label} label={step.label} state={step.state} />
        ))}
      </div>

      {status === "failed" ? (
        <div className="mt-8 rounded-2xl bg-red-50 p-4 text-sm font-bold text-red-700">{error}</div>
      ) : null}
    </div>
  );
}

// --- Step 12: Result Page ---
export function Step12Result({ data }: { data: OnboardingData }) {
  const dict = useDictionary();
  const router = useRouter();
  const pathname = usePathname();
  const locale = localeFromPathname(pathname);

  return (
    <div className="flex flex-col items-center">
      <div className="flex flex-col items-center text-center">
        <div className="mb-6 flex h-16 w-16 items-center justify-center rounded-2xl bg-teal-600 text-white shadow-xl shadow-teal-100">
          <Sparkles size={32} />
        </div>
        <h1 className="text-4xl font-black tracking-tight text-slate-950">{dict.onboarding.avatarReadyTitle}</h1>
        <p className="mt-4 max-w-md text-slate-600">{dict.onboarding.avatarReadyDesc}</p>
      </div>

      <div className="mt-12 w-full max-w-3xl overflow-hidden rounded-[3rem] border border-slate-200 bg-white shadow-2xl">
        <div className="aspect-video bg-slate-900">
          {data.videoUrl ? (
            <video controls src={data.videoUrl} className="h-full w-full object-contain" />
          ) : (
            <div className="flex h-full flex-col items-center justify-center gap-4 text-white/50">
              <PlayCircle size={80} />
              <p className="text-sm font-bold uppercase tracking-widest">{dict.common.waiting}</p>
            </div>
          )}
        </div>

        <div className="flex flex-wrap items-center justify-between gap-6 p-8">
          <div className="flex gap-3">
            <a
              href={data.videoUrl ?? "#"}
              target="_blank"
              rel="noreferrer"
              className="flex items-center gap-2 rounded-full bg-slate-950 px-6 py-3 text-sm font-bold text-white transition-transform hover:scale-105 active:scale-95"
            >
              <Download size={18} /> {dict.common.download}
            </a>
            <button
              type="button"
              onClick={() => data.videoUrl && navigator.clipboard?.writeText(data.videoUrl)}
              className="flex items-center gap-2 rounded-full border border-slate-200 bg-white px-6 py-3 text-sm font-bold text-slate-700 hover:bg-slate-50"
            >
              <Share2 size={18} /> {dict.avatar.mobileLink}
            </button>
          </div>

          <button
            type="button"
            onClick={() => router.push(withLocale("/dashboard/generate", locale))}
            className="flex items-center gap-2 text-sm font-bold text-teal-600 hover:text-teal-700"
          >
            <RefreshCw size={18} /> {dict.dashboard.generateVideo}
          </button>
        </div>
      </div>

      <div className="mt-16 flex flex-col items-center gap-6">
        <p className="text-lg font-bold text-slate-900">{dict.checkout.nextTitle}</p>
        <div className="flex flex-wrap justify-center gap-4">
          {[
            { label: dict.auth.goDashboard, href: "/dashboard" },
            { label: dict.dashboard.createClone, href: "/dashboard/create-clone" },
            { label: dict.dashboard.viewHistory, href: "/dashboard/history" },
          ].map((action) => (
            <button
              key={action.href}
              onClick={() => router.push(withLocale(action.href, locale))}
              className="rounded-full border border-slate-200 bg-white px-8 py-3 text-sm font-bold text-slate-700 transition-all hover:border-slate-300 hover:bg-slate-50"
            >
              {action.label}
            </button>
          ))}
        </div>
      </div>
    </div>
  );
}

function ProgressRow({ label, state }: { label: string; state: "done" | "active" | "pending" }) {
  return (
    <div className="flex items-center gap-4 text-left">
      <div
        className={`flex h-6 w-6 items-center justify-center rounded-full border-2 ${
          state === "done"
            ? "border-teal-600 bg-teal-600 text-white"
            : state === "active"
              ? "border-teal-600 text-teal-600"
              : "border-slate-200 text-slate-300"
        }`}
      >
        {state === "done" ? <Check size={12} strokeWidth={4} /> : <div className="h-1.5 w-1.5 rounded-full bg-current" />}
      </div>
      <span className={`text-sm font-bold ${state === "pending" ? "text-slate-400" : "text-slate-700"}`}>{label}</span>
    </div>
  );
}
