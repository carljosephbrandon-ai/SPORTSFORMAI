export async function getErrorMessage(response, fallbackMessage) {
  try {
    const payload = await response.json();
    if (payload?.detail) {
      return payload.detail;
    }
  } catch {
    // Ignore JSON parse errors and use fallback below.
  }
  return fallbackMessage;
}
