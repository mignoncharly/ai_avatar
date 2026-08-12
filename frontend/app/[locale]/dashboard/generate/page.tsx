"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { useDictionary } from "@/lib/i18n-client";
import { ApiError, apiFetch, authHeaders } from "@/lib/api";
import { clearAuthSession, getStoredToken } from "@/lib/auth";
import type { AvatarRead, VideoEstimateResponse, VideoQueuedResponse, VideoRead } from "@/types/api";

export default function GenerateVideoPage() {
  const router = useRouter();
  const dict = useDictionary();
  const [avatars, setAvatars] = useState<AvatarRead[]>([]);
  const [avatarId, setAvatarId] = useState("");
  const [inputType, setInputType] = useState<"topic" | "script">("topic");
  const [text, setText] = useState("");
  const [estimatedCredits, setEstimatedCredits] = useState<number | null>(null);
  const [video, setVideo] = useState<VideoRead | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [isSubmitting, setIsSubmitting] = useState(false);

  const loadAvatars = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }

    try {
      const allAvatars = await apiFetch<AvatarRead[]>("/api/v1/avatars", {
        headers: authHeaders(token),
      });
      const readyAvatars = allAvatars.filter((avatar) => avatar.status === "ready");
      setAvatars(readyAvatars);
      setAvatarId((current) => current || readyAvatars[0]?.id || "");
    } catch (caughtError) {
      if (caughtError instanceof ApiError && caughtError.status === 401) {
        clearAuthSession();
        router.push("/login");
        return;
      }
      setError(caughtError instanceof Error ? caughtError.message : "Unable to load avatars.");
    }
  }, [router]);

  useEffect(() => {
    const timeout = window.setTimeout(() => void loadAvatars(), 0);
    return () => window.clearTimeout(timeout);
  }, [loadAvatars]);

  useEffect(() => {
    const timeout = window.setTimeout(async () => {
      if (!text.trim()) {
        setEstimatedCredits(null);
        return;
      }

      try {
        const estimate = await apiFetch<VideoEstimateResponse>("/api/v1/videos/estimate-credits", {
          method: "POST",
          body: JSON.stringify({
            input_type: inputType,
            topic: inputType === "topic" ? text : null,
            script: inputType === "script" ? text : null,
          }),
        });
        setEstimatedCredits(estimate.estimated_credits);
      } catch {
        setEstimatedCredits(null);
      }
    }, 350);

    return () => window.clearTimeout(timeout);
  }, [inputType, text]);

  const refreshVideo = useCallback(async (videoId: string) => {
    const token = getStoredToken();
    if (!token) {
      return;
    }

    try {
      const nextVideo = await apiFetch<VideoRead>(`/api/v1/videos/${videoId}`, {
        headers: authHeaders(token),
      });
      setVideo(nextVideo);
    } catch {
      // Keep the current visible state; the next poll can recover.
    }
  }, []);

  useEffect(() => {
    if (!video || !["processing"].includes(video.status)) {
      return;
    }

    const interval = window.setInterval(() => void refreshVideo(video.id), 5000);
    return () => window.clearInterval(interval);
  }, [refreshVideo, video]);

  async function handleSubmit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setError(null);

    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }
    if (!avatarId) {
      setError(dict.dashboard.chooseAvatar);
      return;
    }

    setIsSubmitting(true);
    try {
      const result = await apiFetch<VideoQueuedResponse>("/api/v1/videos", {
        method: "POST",
        headers: authHeaders(token),
        body: JSON.stringify({
          avatar_id: avatarId,
          input_type: inputType,
          topic: inputType === "topic" ? text : null,
          script: inputType === "script" ? text : null,
        }),
      });
      setVideo(result.video);
      if (!result.queued) {
        setError("Video was created, but generation could not be queued.");
      }
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Video generation failed.");
    } finally {
      setIsSubmitting(false);
    }
  }

  return (
    <main className="grid gap-6 lg:grid-cols-[1.1fr_0.9fr]">
      <section className="rounded-3xl border border-slate-200 bg-white/85 p-8 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">
          {dict.common.generate}
        </p>
        <h1 className="mt-3 text-4xl font-black text-slate-950">
          {dict.dashboard.generateDesc}
        </h1>

        <form onSubmit={handleSubmit} className="mt-8 space-y-6">
          <label className="block">
            <span className="text-sm font-bold text-slate-700">Avatar</span>
            <select
              value={avatarId}
              onChange={(event) => setAvatarId(event.target.value)}
              className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 outline-none ring-teal-600 transition focus:ring-2"
            >
              <option value="">{dict.dashboard.chooseAvatar}</option>
              {avatars.map((avatar) => (
                <option key={avatar.id} value={avatar.id}>
                  {avatar.name}
                </option>
              ))}
            </select>
          </label>

          <div className="grid gap-3 sm:grid-cols-2">
            {(["topic", "script"] as const).map((mode) => (
              <button
                key={mode}
                type="button"
                onClick={() => setInputType(mode)}
                className={`rounded-2xl border px-4 py-3 text-sm font-black uppercase tracking-[0.2em] ${
                  inputType === mode
                    ? "border-slate-950 bg-slate-950 text-white"
                    : "border-slate-200 bg-white text-slate-600"
                }`}
              >
                {mode === "topic" ? dict.dashboard.topicMode : dict.dashboard.scriptMode}
              </button>
            ))}
          </div>

          <label className="block">
            <span className="text-sm font-bold text-slate-700">
              {inputType === "topic" ? dict.dashboard.topicLabel : dict.dashboard.scriptLabel}
            </span>
            <textarea
              value={text}
              onChange={(event) => setText(event.target.value)}
              required
              minLength={inputType === "topic" ? 3 : 10}
              maxLength={inputType === "topic" ? 500 : 5000}
              rows={10}
              placeholder={
                inputType === "topic"
                  ? dict.dashboard.topicPlaceholder
                  : dict.dashboard.scriptPlaceholder
              }
              className="mt-2 w-full rounded-2xl border border-slate-200 bg-white px-4 py-3 outline-none ring-teal-600 transition focus:ring-2"
            />
          </label>

          <div className="rounded-2xl bg-teal-50 px-4 py-3 text-sm font-bold text-teal-800">
            {dict.dashboard.estimatedCredits} {estimatedCredits ?? dict.dashboard.enterText}
          </div>

          {error ? (
            <p className="rounded-2xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">
              {error}
            </p>
          ) : null}

          <button
            type="submit"
            disabled={isSubmitting}
            className="w-full rounded-full bg-slate-950 px-6 py-3 text-sm font-bold text-white transition hover:bg-teal-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            {isSubmitting ? dict.dashboard.queueing : dict.dashboard.generateVideo}
          </button>
        </form>
      </section>

      <aside className="space-y-5">
        <section className="rounded-3xl border border-slate-200 bg-white/85 p-6 shadow-sm">
          <h2 className="text-xl font-black text-slate-950">{dict.dashboard.progress}</h2>
          {video ? (
            <div className="mt-4 space-y-3 text-sm text-slate-600">
              <p className="rounded-2xl bg-amber-50 px-4 py-3 font-bold text-amber-800">
                {video.status}
              </p>
              <p>
                Video ID: <span className="font-mono text-xs">{video.id}</span>
              </p>
              <p>Credits: {video.credits_used}</p>
              {video.heygen_video_id ? <p>HeyGen: {video.heygen_video_id}</p> : null}
              {video.failure_reason ? (
                <p className="rounded-2xl bg-red-50 px-4 py-3 font-semibold text-red-700">
                  {video.failure_reason}
                </p>
              ) : null}
            </div>
          ) : (
            <p className="mt-3 text-slate-600">{dict.dashboard.queuedVideoProgress}</p>
          )}
        </section>

        <section className="rounded-3xl border border-slate-200 bg-white/85 p-6 shadow-sm">
          <h2 className="text-xl font-black text-slate-950">{dict.dashboard.phase4Notes}</h2>
          <p className="mt-3 text-sm leading-6 text-slate-600">
            {dict.dashboard.phase4Desc}
          </p>
        </section>
      </aside>
    </main>
  );
}
