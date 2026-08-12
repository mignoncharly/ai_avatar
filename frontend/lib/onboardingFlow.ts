import { apiFetch, authHeaders } from "./api";
import type { AvatarRead, DatasetRead, DatasetUploadUrlResponse, VideoRead } from "../types/api";

export type UploadProgressItem = {
  upload: DatasetUploadUrlResponse;
  file: File;
};

export function uploadFilesWithCombinedProgress(
  items: UploadProgressItem[],
  onProgress: (progress: number) => void,
) {
  const loadedByIndex = new Map<number, number>();
  const totalSize = items.reduce((sum, item) => sum + item.file.size, 0);

  return Promise.all(
    items.map((item, index) =>
      new Promise<void>((resolve, reject) => {
        const xhr = new XMLHttpRequest();
        xhr.open(item.upload.method, item.upload.upload_url);
        Object.entries(item.upload.headers).forEach(([key, value]) => xhr.setRequestHeader(key, value));
        xhr.upload.onprogress = (event) => {
          if (event.lengthComputable && totalSize > 0) {
            loadedByIndex.set(index, event.loaded);
            const loaded = Array.from(loadedByIndex.values()).reduce((sum, value) => sum + value, 0);
            onProgress(Math.min(100, Math.round((loaded / totalSize) * 100)));
          }
        };
        xhr.onload = () => {
          if (xhr.status >= 200 && xhr.status < 300) {
            loadedByIndex.set(index, item.file.size);
            const loaded = Array.from(loadedByIndex.values()).reduce((sum, value) => sum + value, 0);
            onProgress(totalSize > 0 ? Math.min(100, Math.round((loaded / totalSize) * 100)) : 100);
            resolve();
          } else {
            reject(new Error(`Upload failed with status ${xhr.status}.`));
          }
        };
        xhr.onerror = () => reject(new Error("Upload failed before completion."));
        xhr.send(item.file);
      }),
    ),
  ).then(() => undefined);
}

export async function waitForDatasetValidation(token: string, datasetId: string): Promise<DatasetRead> {
  for (let attempt = 0; attempt < 120; attempt += 1) {
    const dataset = await apiFetch<DatasetRead>(`/api/v1/datasets/${datasetId}`, { headers: authHeaders(token) });
    if (["valid", "invalid", "failed"].includes(dataset.validation_status)) {
      return dataset;
    }
    await sleep(5000);
  }
  throw new Error("Dataset validation is still running. You can continue from History later.");
}

export async function waitForAvatarReady(token: string, avatarId: string): Promise<AvatarRead> {
  for (let attempt = 0; attempt < 240; attempt += 1) {
    const avatar = await apiFetch<AvatarRead>(`/api/v1/avatars/${avatarId}`, { headers: authHeaders(token) });
    if (avatar.status === "ready") {
      return avatar;
    }
    if (avatar.status === "failed") {
      throw new Error(avatar.failure_reason || "Avatar creation failed.");
    }
    await sleep(10000);
  }
  throw new Error("Avatar creation is still running. You can continue from My Clones later.");
}

export async function waitForVideoDone(token: string, videoId: string): Promise<VideoRead> {
  for (let attempt = 0; attempt < 180; attempt += 1) {
    const video = await apiFetch<VideoRead>(`/api/v1/videos/${videoId}`, { headers: authHeaders(token) });
    if (video.status === "done") {
      return video;
    }
    if (video.status === "failed") {
      throw new Error(video.failure_reason || "Video generation failed.");
    }
    await sleep(5000);
  }
  throw new Error("Video generation is still running. You can find it in History later.");
}

function sleep(ms: number) {
  return new Promise((resolve) => window.setTimeout(resolve, ms));
}
