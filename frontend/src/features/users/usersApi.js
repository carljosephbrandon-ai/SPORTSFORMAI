import { API_BASE_URL } from "../../config/constants";
import { getErrorMessage } from "../../lib/http";

export async function listUsersApi() {
  const response = await fetch(`${API_BASE_URL}/api/users`);
  if (!response.ok) {
    const errorMessage = await getErrorMessage(
      response,
      `Failed to load users (${response.status})`
    );
    throw new Error(errorMessage);
  }
  return response.json();
}

export async function createUserApi(displayName, sport) {
  const response = await fetch(`${API_BASE_URL}/api/users`, {
    method: "POST",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify({
      display_name: displayName,
      sport,
    }),
  });

  if (!response.ok) {
    const errorMessage = await getErrorMessage(
      response,
      `Failed to create user (${response.status})`
    );
    throw new Error(errorMessage);
  }

  return response.json();
}

export async function setGoldenTemplateApi(userUid, videoName) {
  const response = await fetch(
    `${API_BASE_URL}/api/users/${userUid}/golden-template`,
    {
      method: "POST",
      headers: {
        "Content-Type": "application/json",
      },
      body: JSON.stringify({ video_name: videoName }),
    }
  );

  if (!response.ok) {
    const errorMessage = await getErrorMessage(
      response,
      `Failed to set golden template (${response.status})`
    );
    throw new Error(errorMessage);
  }

  return response.json();
}
