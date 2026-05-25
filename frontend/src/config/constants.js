export const API_BASE_URL =
  import.meta.env.VITE_API_URL || "http://127.0.0.1:8000";

export const TARGET_RECORDING_FPS = 60;
export const MIN_RECORDING_FPS = 30;

export const PLAYBACK_SPEED_OPTIONS = [
  { label: "1x", rate: 1.0, title: "Realtime" },
  { label: "2x", rate: 0.5, title: "2x slower than realtime" },
  { label: "4x", rate: 0.25, title: "4x slower than realtime" },
  { label: "6x", rate: 1 / 6, title: "6x slower than realtime" },
  { label: "8x", rate: 0.125, title: "8x slower than realtime" },
];

export const ANGLE_OPTIONS = [
  { key: "left_elbow_deg", label: "Left Elbow" },
  { key: "right_elbow_deg", label: "Right Elbow" },
  { key: "left_shoulder_deg", label: "Left Shoulder" },
  { key: "right_shoulder_deg", label: "Right Shoulder" },
  { key: "left_knee_deg", label: "Left Knee" },
  { key: "right_knee_deg", label: "Right Knee" },
  { key: "left_hip_deg", label: "Left Hip" },
  { key: "right_hip_deg", label: "Right Hip" },
  { key: "waist_deg", label: "Waist" },
  { key: "volleyball_confidence", label: "Ball Confidence" },
];
