import { beforeEach, describe, expect, it, vi } from "vitest";

import {
  uploadFilesWithCombinedProgress,
  waitForAvatarReady,
  waitForDatasetValidation,
  waitForVideoDone,
} from "./onboardingFlow";
import { apiFetch } from "./api";
import type { DatasetUploadUrlResponse } from "../types/api";

vi.mock("./api", () => ({
  apiFetch: vi.fn(),
  authHeaders: (token: string) => ({ Authorization: `Bearer ${token}` }),
}));

const apiFetchMock = vi.mocked(apiFetch);

class MockXMLHttpRequest {
  static instances: MockXMLHttpRequest[] = [];

  method = "";
  url = "";
  status = 200;
  body: BodyInit | null = null;
  headers: Record<string, string> = {};
  upload: { onprogress: ((event: ProgressEvent) => void) | null } = { onprogress: null };
  onload: (() => void) | null = null;
  onerror: (() => void) | null = null;

  constructor() {
    MockXMLHttpRequest.instances.push(this);
  }

  open(method: string, url: string) {
    this.method = method;
    this.url = url;
  }

  setRequestHeader(key: string, value: string) {
    this.headers[key] = value;
  }

  send(body: BodyInit) {
    this.body = body;
  }

  emitProgress(loaded: number) {
    this.upload.onprogress?.({ lengthComputable: true, loaded } as ProgressEvent);
  }

  emitLoad(status = 200) {
    this.status = status;
    this.onload?.();
  }

  emitError() {
    this.onerror?.();
  }
}

function upload(fileType: DatasetUploadUrlResponse["file_type"], uploadUrl: string): DatasetUploadUrlResponse {
  return {
    file_type: fileType,
    upload_url: uploadUrl,
    method: "PUT",
    headers: { "Content-Type": fileType === "audio" ? "audio/mpeg" : "video/mp4" },
    storage_key: `${fileType}/file`,
    expires_in_seconds: 900,
  };
}

function file(name: string, size: number, type = "video/mp4") {
  return new File(["x".repeat(size)], name, { type });
}

describe("onboarding upload flow", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    MockXMLHttpRequest.instances = [];
    vi.stubGlobal("XMLHttpRequest", MockXMLHttpRequest);
    vi.stubGlobal("window", {
      setTimeout: (callback: () => void) => {
        callback();
        return 1;
      },
    });
  });

  it("uploads video, audio, and consent files with the configured method, headers, and body", async () => {
    const progress: number[] = [];
    const promise = uploadFilesWithCombinedProgress(
      [
        { upload: upload("video", "https://upload.local/video"), file: file("video.mp4", 100) },
        { upload: upload("audio", "https://upload.local/audio"), file: file("voice.mp3", 100, "audio/mpeg") },
        { upload: upload("consent_video", "https://upload.local/consent"), file: file("consent.mp4", 100) },
      ],
      (value) => progress.push(value),
    );

    expect(MockXMLHttpRequest.instances).toHaveLength(3);
    expect(MockXMLHttpRequest.instances.map((xhr) => [xhr.method, xhr.url])).toEqual([
      ["PUT", "https://upload.local/video"],
      ["PUT", "https://upload.local/audio"],
      ["PUT", "https://upload.local/consent"],
    ]);
    expect(MockXMLHttpRequest.instances[1].headers["Content-Type"]).toBe("audio/mpeg");

    MockXMLHttpRequest.instances[0].emitProgress(50);
    MockXMLHttpRequest.instances[1].emitProgress(100);
    MockXMLHttpRequest.instances[2].emitLoad();
    MockXMLHttpRequest.instances[0].emitLoad();
    MockXMLHttpRequest.instances[1].emitLoad();

    await promise;
    expect(progress).toEqual([17, 50, 83, 100, 100]);
    expect(MockXMLHttpRequest.instances.every((xhr) => xhr.body instanceof File)).toBe(true);
  });

  it("rejects when any direct file upload fails", async () => {
    const promise = uploadFilesWithCombinedProgress(
      [{ upload: upload("video", "https://upload.local/video"), file: file("video.mp4", 100) }],
      vi.fn(),
    );

    MockXMLHttpRequest.instances[0].emitLoad(403);

    await expect(promise).rejects.toThrow("Upload failed with status 403.");
  });
});

describe("onboarding polling", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    vi.stubGlobal("window", {
      setTimeout: (callback: () => void) => {
        callback();
        return 1;
      },
    });
  });

  it("polls dataset validation until a terminal validation status is returned", async () => {
    apiFetchMock
      .mockResolvedValueOnce({ id: "dataset_1", validation_status: "pending" })
      .mockResolvedValueOnce({ id: "dataset_1", validation_status: "processing" })
      .mockResolvedValueOnce({ id: "dataset_1", validation_status: "valid" });

    const dataset = await waitForDatasetValidation("token_123", "dataset_1");

    expect(dataset.validation_status).toBe("valid");
    expect(apiFetchMock).toHaveBeenCalledTimes(3);
    expect(apiFetchMock).toHaveBeenLastCalledWith("/api/v1/datasets/dataset_1", {
      headers: { Authorization: "Bearer token_123" },
    });
  });

  it("polls avatar creation until the avatar is ready", async () => {
    apiFetchMock
      .mockResolvedValueOnce({ id: "avatar_1", status: "processing" })
      .mockResolvedValueOnce({ id: "avatar_1", status: "ready" });

    const avatar = await waitForAvatarReady("token_123", "avatar_1");

    expect(avatar.status).toBe("ready");
    expect(apiFetchMock).toHaveBeenCalledTimes(2);
    expect(apiFetchMock).toHaveBeenLastCalledWith("/api/v1/avatars/avatar_1", {
      headers: { Authorization: "Bearer token_123" },
    });
  });

  it("surfaces avatar creation failures instead of polling forever", async () => {
    apiFetchMock.mockResolvedValueOnce({ id: "avatar_1", status: "failed", failure_reason: "Provider rejected consent." });

    await expect(waitForAvatarReady("token_123", "avatar_1")).rejects.toThrow("Provider rejected consent.");
  });

  it("polls video generation until a finished video is returned", async () => {
    apiFetchMock
      .mockResolvedValueOnce({ id: "video_1", status: "processing" })
      .mockResolvedValueOnce({ id: "video_1", status: "done", video_url: "https://cdn.local/video.mp4" });

    const video = await waitForVideoDone("token_123", "video_1");

    expect(video.status).toBe("done");
    expect(apiFetchMock).toHaveBeenCalledTimes(2);
    expect(apiFetchMock).toHaveBeenLastCalledWith("/api/v1/videos/video_1", {
      headers: { Authorization: "Bearer token_123" },
    });
  });
});
