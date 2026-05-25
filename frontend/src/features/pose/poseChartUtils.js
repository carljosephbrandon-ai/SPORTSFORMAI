export function buildAngleSeriesPath(samples, xScale, yScale) {
  let path = "";
  let hasOpenSegment = false;
  for (const sample of samples) {
    if (sample.value === null || !Number.isFinite(sample.timeSec)) {
      hasOpenSegment = false;
      continue;
    }

    const x = xScale(sample.timeSec);
    const y = yScale(sample.value);
    if (!hasOpenSegment) {
      path += `M ${x.toFixed(2)} ${y.toFixed(2)} `;
      hasOpenSegment = true;
    } else {
      path += `L ${x.toFixed(2)} ${y.toFixed(2)} `;
    }
  }
  return path.trim();
}
