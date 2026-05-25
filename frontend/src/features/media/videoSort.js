function parseVideoSortTimestamp(video) {
  if (video?.modified_at) {
    const parsedTime = Date.parse(video.modified_at);
    if (Number.isFinite(parsedTime)) {
      return parsedTime;
    }
  }

  const name = video?.name || "";
  const match = name.match(/^(\d{4})_(\d{2})_(\d{2})_(\d{2})_(\d{2})_(\d{2})/);
  if (match) {
    const [, year, month, day, hour, minute, second] = match;
    return Date.UTC(
      Number(year),
      Number(month) - 1,
      Number(day),
      Number(hour),
      Number(minute),
      Number(second)
    );
  }

  return 0;
}

export function sortVideosOldestFirst(videos) {
  return [...videos].sort((left, right) => {
    const leftTimestamp = parseVideoSortTimestamp(left);
    const rightTimestamp = parseVideoSortTimestamp(right);
    if (leftTimestamp !== rightTimestamp) {
      return leftTimestamp - rightTimestamp;
    }
    return left.name.localeCompare(right.name);
  });
}
