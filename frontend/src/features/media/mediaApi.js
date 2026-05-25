import { API_BASE_URL } from "../../config/constants";
import { getErrorMessage } from "../../lib/http";
import { sortVideosOldestFirst } from "./videoSort";

export function buildVideoUrl(userUid, video, useOverlay) {
  if (!userUid || !video) {
    return "";
  }

  const version = encodeURIComponent(
    useOverlay
      ? video.pose_updated_at || video.modified_at || video.name
      : video.modified_at || video.name
  );

  return useOverlay
    ? `${API_BASE_URL}/api/users/${userUid}/videos/${encodeURIComponent(
        video.name
      )}/pose-overlay?v=${version}`
    : `${API_BASE_URL}/api/users/${userUid}/videos/${encodeURIComponent(
        video.name
      )}/raw?v=${version}`;
}

export async function listUserVideosApi(userUid) {
  const response = await fetch(`${API_BASE_URL}/api/users/${userUid}/videos`);
  if (!response.ok) {
    const errorMessage = await getErrorMessage(
      response,
      `Failed to load videos (${response.status})`
    );
    throw new Error(errorMessage);
  }

  const payload = await response.json();
  return {
    ...payload,
    videos: sortVideosOldestFirst(payload.videos || []),
  };
}

export async function loadPoseSeriesApi(userUid, video) {
  if (!userUid || !video?.name || !video?.has_pose_angles) {
    return null;
  }

  const response = await fetch(
    `${API_BASE_URL}/api/users/${userUid}/videos/${encodeURIComponent(
      video.name
    )}/pose-angles`
  );

  if (!response.ok) {
    return null;
  }

  return response.json();
}

export async function startPoseProcessingApi(userUid, videoName) {
  const response = await fetch(
    `${API_BASE_URL}/api/users/${userUid}/videos/${encodeURIComponent(
      videoName
    )}/pose/process`,
    {
      method: "POST",
    }
  );

  if (!response.ok) {
    const errorMessage = await getErrorMessage(
      response,
      `Failed to start pose processing (${response.status})`
    );
    throw new Error(errorMessage);
  }

  return response.json();
}

export async function deleteVideoApi(userUid, videoName) {
  const response = await fetch(
    `${API_BASE_URL}/api/users/${userUid}/videos?video_name=${encodeURIComponent(
      videoName
    )}`,
    {
      method: "DELETE",
    }
  );

  if (!response.ok) {
    const errorMessage = await getErrorMessage(
      response,
      `Failed to delete video (${response.status})`
    );
    throw new Error(errorMessage);
  }

  return response.json();
}

export async function uploadRecordedBlobApi(userUid, blob) {
  const mimeType = blob.type || "";
  const extension = mimeType.includes("mp4") ? "mp4" : "webm";
  const formData = new FormData();
  formData.append("file", blob, `recording.${extension}`);

  const response = await fetch(
    `${API_BASE_URL}/api/users/${userUid}/recordings/upload`,
    {
      method: "POST",
      body: formData,
    }
  );

  if (!response.ok) {
    const errorMessage = await getErrorMessage(
      response,
      `Upload failed (${response.status})`
    );
    throw new Error(errorMessage);
  }

  return response.json();
}

export async function uploadVideoFileApi(userUid, file) {
  const formData = new FormData();
  formData.append("file", file, file.name);

  const response = await fetch(
    `${API_BASE_URL}/api/users/${userUid}/recordings/upload`,
    {
      method: "POST",
      body: formData,
    }
  );

  if (!response.ok) {
    const errorMessage = await getErrorMessage(
      response,
      `Upload failed (${response.status})`
    );
    throw new Error(errorMessage);
  }

  return response.json();
}
