"use client";

import { FormEvent, useState } from "react";
import { useRouter } from "next/navigation";
import { motion, AnimatePresence } from "framer-motion";
import { ChevronRight, ChevronLeft, CheckCircle2, Sparkles, Video, Mic, ShieldCheck, Rocket, Loader2 } from "lucide-react";

import { useDictionary } from "@/lib/i18n-client";
import { ApiError, apiFetch, authHeaders } from "@/lib/api";
import { getStoredToken } from "@/lib/auth";
import type {
  AvatarQueuedResponse,
  DatasetRead,
  DatasetUploadUrlResponse,
  DatasetValidationQueuedResponse,
} from "@/types/api";

import { SourceVideoCapture, PhoneCaptureSource } from "@/components/avatar/SourceVideoCapture";
import { DatasetQualityGuidance } from "@/components/avatar/DatasetQualityGuidance";
import { FileInput } from "@/components/avatar/FileInput";
import { UploadProgress } from "@/components/avatar/UploadProgress";
import { CloneStatusCard } from "@/components/avatar/CloneStatusCard";
import { ConsentRecorder } from "@/components/onboarding/ConsentRecorder";

type StatusMessage = "idle" | "uploading" | "analyzing dataset" | "ready" | "failed";

export default function CreateClonePage() {
  const router = useRouter();
  const dict = useDictionary();
  
  // Form State
  const [step, setStep] = useState(1);
  const [cloneName, setCloneName] = useState("");
  const [videoFile, setVideoFile] = useState<File | null>(null);
  const [phoneCaptureSource, setPhoneCaptureSource] = useState<PhoneCaptureSource | null>(null);
  const [consentVideoFile, setConsentVideoFile] = useState<File | null>(null);
  const [consentMode, setConsentMode] = useState<"record" | "upload">("upload");
  
  // Execution State
  const [uploadProgress, setUploadProgress] = useState({ video: 0, consent: 0 });
  const [status, setStatus] = useState<StatusMessage>("idle");
  const [error, setError] = useState<string | null>(null);
  const [createdDataset, setCreatedDataset] = useState<DatasetRead | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  async function handleSubmit(event?: FormEvent) {
    event?.preventDefault();
    setError(null);

    const token = getStoredToken();
    if (!token) { router.push("/login"); return; }

    const phoneVideoKey = phoneCaptureSource?.status === "uploaded" ? phoneCaptureSource.storageKey : null;
    if ((!videoFile && !phoneVideoKey) || !consentVideoFile) {
      setError(dict.errors.missingFiles);
      return;
    }

    setIsSubmitting(true);
    setStatus("uploading");
    setStep(4); // Move to the processing step

    try {
      const dataset = await apiFetch<DatasetRead>("/api/v1/datasets", {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify({
          video_filename: videoFile?.name ?? phoneCaptureSource?.filename ?? "phone-source.webm",
          video_storage_key: phoneVideoKey,
          audio_filename: videoFile?.name ?? phoneCaptureSource?.filename ?? "phone-source.webm", // Using video as audio source
        }),
      });
      setCreatedDataset(dataset);

      const [videoUpload, consentUpload] = await Promise.all([
        videoFile ? createUploadUrl(token, dataset.id, "video", videoFile) : Promise.resolve(null),
        createConsentUploadUrl(token, consentVideoFile),
      ]);

      await Promise.all([
        videoFile
          ? uploadFile(videoUpload as DatasetUploadUrlResponse, videoFile, (p) =>
              setUploadProgress((curr) => ({ ...curr, video: p })),
            )
          : Promise.resolve(setUploadProgress((curr) => ({ ...curr, video: 100 }))),
        uploadFile(consentUpload, consentVideoFile, (p) =>
          setUploadProgress((curr) => ({ ...curr, consent: p })),
        ),
      ]);

      setStatus("analyzing dataset");
      const queued = await apiFetch<DatasetValidationQueuedResponse>(
        `/api/v1/datasets/${dataset.id}/complete-upload`,
        { method: "POST", headers: authHeaders(token) },
      );
      
      setCreatedDataset(queued.dataset);
      if (!queued.queued) {
        setStatus("failed");
        setError(dict.errors.uploadQueueFailed);
        return;
      }

      const validatedDataset = await waitForValidation(token, dataset.id, dict);
      setCreatedDataset(validatedDataset);
      
      if (validatedDataset.validation_status !== "valid") {
        setStatus("failed");
        setError(String(validatedDataset.validation_report?.message || dict.errors.validationFailed));
        return;
      }

      const avatarJob = await apiFetch<AvatarQueuedResponse>("/api/v1/avatars", {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify({
          dataset_id: dataset.id,
          name: cloneName || "My Clone",
          consent_video_storage_key: consentUpload.storage_key,
        }),
      });

      setStatus(avatarJob.queued ? "ready" : "failed");
    } catch (err) {
      setStatus("failed");
      setError(err instanceof ApiError ? err.message : dict.errors.generic);
    } finally {
      setIsSubmitting(false);
    }
  }

  const nextStep = () => setStep(s => Math.min(s + 1, 4));
  const prevStep = () => setStep(s => Math.max(s - 1, 1));

  const STEPS = [
    { id: 1, label: dict.dashboard.basics, icon: Sparkles },
    { id: 2, label: dict.dashboard.training, icon: Video },
    { id: 3, label: dict.dashboard.consent, icon: ShieldCheck },
    { id: 4, label: dict.dashboard.finish, icon: Rocket },
  ];

  return (
    <main className="flex flex-col gap-8 max-w-6xl mx-auto pb-20">
      {/* Header & Stepper */}
      <section className="flex flex-col md:flex-row md:items-center justify-between gap-6">
        <div>
          <p className="text-xs font-black uppercase tracking-[0.3em] text-teal-700">{dict.dashboard.digitalTwinPipeline}</p>
          <h1 className="mt-2 text-4xl font-black tracking-tight text-slate-950">{dict.dashboard.createCloneTitle}</h1>
        </div>
        
        <div className="flex items-center gap-2 bg-slate-100 p-1 rounded-2xl">
          {STEPS.map((s) => {
            const Icon = s.icon;
            const isCompleted = step > s.id;
            const isActive = step === s.id;
            return (
              <div 
                key={s.id} 
                className={`flex items-center gap-2 px-4 py-2 rounded-xl transition-all ${
                  isActive ? "bg-white text-slate-950 shadow-sm" : isCompleted ? "text-teal-600" : "text-slate-400"
                }`}
              >
                <div className={`flex h-6 w-6 items-center justify-center rounded-full border-2 ${
                  isActive ? "border-slate-950 bg-slate-950 text-white" : isCompleted ? "border-teal-500 bg-teal-500 text-white" : "border-slate-300"
                }`}>
                  {isCompleted ? <span className="text-[10px] font-black">✓</span> : <Icon size={12} />}
                </div>
                <span className="text-xs font-bold hidden lg:block">{s.label}</span>
              </div>
            );
          })}
        </div>
      </section>

      <div className="grid gap-8 lg:grid-cols-[1fr_350px]">
        {/* Main Content Area */}
        <div className="min-h-[500px]">
          <AnimatePresence mode="wait">
            {step === 1 && (
              <motion.div
                key="step1"
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 20 }}
                className="space-y-8"
              >
                <div className="rounded-[2.5rem] border border-slate-200 bg-white p-10 shadow-sm">
                  <h2 className="text-2xl font-black text-slate-950">{dict.dashboard.identityPurpose}</h2>
                  <p className="mt-2 text-slate-500 font-medium">{dict.dashboard.identityDesc}</p>
                  
                  <div className="mt-10 space-y-6">
                    <div className="space-y-2">
                      <label className="text-sm font-black text-slate-700 uppercase tracking-widest">{dict.dashboard.cloneNameLabel}</label>
                      <input
                        value={cloneName}
                        onChange={(e) => setCloneName(e.target.value)}
                        placeholder={dict.dashboard.cloneNamePlaceholder}
                        className="w-full rounded-2xl border border-slate-200 bg-slate-50 px-6 py-4 text-lg font-bold outline-none focus:ring-2 ring-teal-600 transition-all"
                      />
                    </div>
                  </div>
                </div>
                
                <div className="flex justify-end">
                  <button 
                    onClick={nextStep}
                    disabled={!cloneName}
                    className="flex items-center gap-2 rounded-full bg-slate-950 px-8 py-4 text-sm font-black text-white shadow-lg hover:scale-105 transition-all disabled:opacity-50"
                  >
                    {dict.dashboard.nextTraining} <ChevronRight size={18} />
                  </button>
                </div>
              </motion.div>
            )}

            {step === 2 && (
              <motion.div
                key="step2"
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 20 }}
                className="space-y-8"
              >
                <div className="rounded-[2rem] border border-slate-200 bg-white p-8">
                  <h2 className="text-xl font-black text-slate-950">{dict.dashboard.trainingVideoLabel}</h2>
                  <p className="mt-1 text-sm font-medium text-slate-500 mb-6">{dict.dashboard.trainingVideoDesc}</p>
                  <SourceVideoCapture
                    file={videoFile}
                    phoneCaptureSource={phoneCaptureSource}
                    onChange={setVideoFile}
                    onPhoneCaptureChange={setPhoneCaptureSource}
                  />
                </div>
                
                <div className="flex justify-between">
                  <button onClick={prevStep} className="flex items-center gap-2 text-sm font-bold text-slate-500 hover:text-slate-950">
                    <ChevronLeft size={18} /> {dict.common.back}
                  </button>
                  <button 
                    onClick={nextStep}
                    disabled={!videoFile && phoneCaptureSource?.status !== "uploaded"}
                    className="flex items-center gap-2 rounded-full bg-slate-950 px-8 py-4 text-sm font-black text-white shadow-lg hover:scale-105 transition-all disabled:opacity-50"
                  >
                    {dict.dashboard.nextConsent} <ChevronRight size={18} />
                  </button>
                </div>
              </motion.div>
            )}

            {step === 3 && (
              <motion.div
                key="step3"
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                exit={{ opacity: 0, x: 20 }}
                className="space-y-8"
              >
                <div className="rounded-[2rem] border border-slate-200 bg-white p-8">
                  <div className="flex flex-col md:flex-row md:items-center justify-between gap-4 mb-8">
                    <div>
                      <h3 className="text-xl font-black text-slate-900">{dict.dashboard.finalStepConsent}</h3>
                      <p className="text-sm font-medium text-slate-500">{dict.dashboard.finalStepDesc}</p>
                    </div>
                    <div className="flex bg-slate-100 p-1 rounded-xl text-xs font-bold self-start">
                      <button 
                        onClick={() => { setConsentMode("upload"); setConsentVideoFile(null); }}
                        className={`px-4 py-2 rounded-lg transition-all ${consentMode === "upload" ? "bg-white text-slate-950 shadow-sm" : "text-slate-500"}`}
                      >
                        {dict.common.upload}
                      </button>
                      <button 
                        onClick={() => { setConsentMode("record"); setConsentVideoFile(null); }}
                        className={`px-4 py-2 rounded-lg transition-all ${consentMode === "record" ? "bg-white text-slate-950 shadow-sm" : "text-slate-500"}`}
                      >
                        {dict.common.record}
                      </button>
                    </div>
                  </div>

                  <AnimatePresence mode="wait">
                    {consentMode === "upload" ? (
                      <motion.div
                        key="upload-consent"
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -10 }}
                      >
                        <FileInput
                          id="consent-input"
                          label={dict.onboarding.reviewConsent}
                          help="Record or upload a short clip (under 35s) stating your permission."
                          accept="video/*"
                          file={consentVideoFile}
                          onChange={setConsentVideoFile}
                        />
                      </motion.div>
                    ) : (
                      <motion.div
                        key="record-consent"
                        initial={{ opacity: 0, y: 10 }}
                        animate={{ opacity: 1, y: 0 }}
                        exit={{ opacity: 0, y: -10 }}
                        className="space-y-6"
                      >
                        <div className="rounded-2xl border border-teal-100 bg-teal-50/50 p-6 text-center">
                          <p className="text-xs font-black uppercase tracking-widest text-teal-600 mb-2">{dict.dashboard.requiredScript}</p>
                          <p className="text-lg font-bold text-slate-900 leading-relaxed italic">
                            {dict.dashboard.requiredScriptText}
                          </p>
                        </div>
                        {!consentVideoFile ? (
                          <ConsentRecorder onComplete={setConsentVideoFile} />
                        ) : (
                          <div className="flex flex-col items-center gap-4 py-6">
                            <div className="flex h-16 w-16 items-center justify-center rounded-full bg-teal-50 text-teal-600">
                              <CheckCircle2 size={32} />
                            </div>
                            <p className="font-bold text-slate-900 text-center">{dict.dashboard.consentCaptured}</p>
                            <button 
                              onClick={() => setConsentVideoFile(null)}
                              className="text-xs font-bold text-slate-400 underline"
                            >
                              {dict.dashboard.resetRecord}
                            </button>
                          </div>
                        )}
                      </motion.div>
                    )}
                  </AnimatePresence>
                </div>
                
                {error && (
                  <div className="rounded-2xl bg-red-50 p-4 border border-red-100 text-sm font-bold text-red-700">
                    {error}
                  </div>
                )}

                <div className="flex justify-between">
                  <button onClick={prevStep} className="flex items-center gap-2 text-sm font-bold text-slate-500 hover:text-slate-950">
                    <ChevronLeft size={18} /> {dict.common.back}
                  </button>
                  <button 
                    onClick={() => handleSubmit()}
                    disabled={!consentVideoFile || isSubmitting}
                    className="flex items-center gap-2 rounded-full bg-teal-600 px-10 py-4 text-sm font-black text-white shadow-lg hover:scale-105 transition-all disabled:opacity-50"
                  >
                    {isSubmitting ? <Loader2 className="animate-spin" size={18} /> : <Rocket size={18} />}
                    {dict.common.create}
                  </button>
                </div>
              </motion.div>
            )}

            {step === 4 && (
              <motion.div
                key="step4"
                initial={{ opacity: 0, scale: 0.95 }}
                animate={{ opacity: 1, scale: 1 }}
                className="space-y-8 flex flex-col items-center"
              >
                <CloneStatusCard 
                  status={status} 
                  error={error} 
                  dataset={createdDataset} 
                />
                
                {status === "uploading" && (
                  <div className="w-full max-w-md space-y-4">
                    <UploadProgress label={dict.dashboard.trainingVideoLabel} value={uploadProgress.video} />
                    <UploadProgress label={dict.onboarding.reviewConsent} value={uploadProgress.consent} />
                  </div>
                )}

                {status === "failed" && (
                  <button 
                    onClick={() => setStep(3)}
                    className="mt-4 text-sm font-bold text-slate-500 underline"
                  >
                    {dict.dashboard.tryUploadingAgain}
                  </button>
                )}
              </motion.div>
            )}
          </AnimatePresence>
        </div>

        {/* Sidebar Guidance */}
        <aside className="space-y-6">
          <DatasetQualityGuidance />
          
          <section className="rounded-3xl border border-slate-200 bg-slate-950 p-8 text-white">
            <h3 className="text-lg font-black">{dict.dashboard.securityPrivacy}</h3>
            <p className="mt-4 text-sm text-slate-400 font-medium leading-relaxed">
              {dict.dashboard.securityDesc}
            </p>
            <div className="mt-6 flex items-center gap-2 text-teal-400 text-xs font-black uppercase tracking-widest">
              <ShieldCheck size={16} /> {dict.dashboard.dataEncrypted}
            </div>
          </section>
        </aside>
      </div>
    </main>
  );
}

// --- Helper Functions (unchanged logic, just cleaned up) ---

async function createUploadUrl(token: string, datasetId: string, type: "video" | "audio", file: File) {
  return apiFetch<DatasetUploadUrlResponse>(`/api/v1/datasets/${datasetId}/upload-url`, {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify({ file_type: type, content_type: file.type, size_bytes: file.size }),
  });
}

async function createConsentUploadUrl(token: string, file: File) {
  return apiFetch<DatasetUploadUrlResponse>("/api/v1/avatars/consent-upload-url", {
    method: "POST",
    headers: authHeaders(token),
    body: JSON.stringify({ 
      filename: file.name, 
      content_type: file.type, 
      size_bytes: file.size 
    }),
  });
}

async function uploadFile(upload: DatasetUploadUrlResponse, file: File, onProgress: (p: number) => void) {
  return new Promise((resolve, reject) => {
    const xhr = new XMLHttpRequest();
    xhr.open(upload.method, upload.upload_url);
    Object.entries(upload.headers).forEach(([k, v]) => xhr.setRequestHeader(k, v));
    xhr.upload.onprogress = (e) => {
      if (e.lengthComputable) onProgress((e.loaded / e.total) * 100);
    };
    xhr.onload = () => {
      if (xhr.status >= 200 && xhr.status < 300) resolve(xhr.response);
      else reject(new Error(`Upload failed with status ${xhr.status}`));
    };
    xhr.onerror = () => reject(new Error("Network error during upload."));
    xhr.send(file);
  });
}

async function waitForValidation(token: string, datasetId: string, dict: any): Promise<DatasetRead> {
  for (let attempt = 0; attempt < 30; attempt += 1) {
    const dataset = await apiFetch<DatasetRead>(`/api/v1/datasets/${datasetId}`, {
      headers: authHeaders(token),
    });
    if (["valid", "invalid", "failed"].includes(dataset.validation_status)) return dataset;
    await new Promise((resolve) => setTimeout(resolve, 3000));
  }
  throw new Error(dict.errors.cloneCreationTimeout);
}
