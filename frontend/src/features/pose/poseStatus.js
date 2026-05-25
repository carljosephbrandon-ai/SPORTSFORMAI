export function formatPoseStatus(video) {
  const status = video?.pose_status || "not_started";
  const stepLabel = video?.pose_step_label || video?.pose_step || "";
  const stepDetail = video?.pose_step_detail || "";

  if (status === "completed") {
    return "pose ready";
  }

  if (status === "failed") {
    return stepLabel ? `pose failed (${stepLabel.toLowerCase()})` : "pose failed";
  }

  if (status === "running" || status === "queued") {
    const prefix = stepLabel || "processing pose";
    return stepDetail ? `${prefix}: ${stepDetail}` : prefix;
  }

  return "pose not started";
}
