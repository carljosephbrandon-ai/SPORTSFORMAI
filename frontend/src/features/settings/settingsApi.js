import { API_BASE_URL } from "../../config/constants";
import { getErrorMessage } from "../../lib/http";

export async function getBallDetectorSettingsApi() {
  const response = await fetch(`${API_BASE_URL}/api/settings/ball-detector`);
  if (!response.ok) {
    const errorMessage = await getErrorMessage(
      response,
      `Failed to load detector settings (${response.status})`
    );
    throw new Error(errorMessage);
  }
  return response.json();
}

export async function updateBallDetectorSettingsApi(payload) {
  const response = await fetch(`${API_BASE_URL}/api/settings/ball-detector`, {
    method: "PUT",
    headers: {
      "Content-Type": "application/json",
    },
    body: JSON.stringify(payload),
  });

  if (!response.ok) {
    const errorMessage = await getErrorMessage(
      response,
      `Failed to save detector settings (${response.status})`
    );
    throw new Error(errorMessage);
  }
  return response.json();
}
