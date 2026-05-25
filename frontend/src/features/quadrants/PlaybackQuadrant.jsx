import { PLAYBACK_SPEED_OPTIONS } from "../../config/constants";

function PlaybackQuadrant({
  className,
  emptyText,
  video,
  videoKey,
  videoRef,
  videoUrl,
  playbackRate,
  onSelectSpeed,
  onPlay,
  onPause,
  onSeeked,
  onRateChange,
  onTimeUpdate,
  onLoadedMetadata,
  onError,
  speedKeyPrefix = "",
}) {
  return (
    <div className={className}>
      {video ? (
        <div className="recording-playback">
          <div className="playback-video-shell">
            <video
              key={videoKey}
              ref={videoRef}
              src={videoUrl}
              controls
              playsInline
              className="video playback-video"
              onPlay={onPlay}
              onPause={onPause}
              onSeeked={onSeeked}
              onRateChange={onRateChange}
              onTimeUpdate={onTimeUpdate}
              onLoadedMetadata={onLoadedMetadata}
              onError={onError}
            />
            <div className="playback-speed-controls">
              {PLAYBACK_SPEED_OPTIONS.map((option) => (
                <button
                  key={`${speedKeyPrefix}${option.label}`}
                  type="button"
                  className={`playback-speed-button ${
                    Math.abs(playbackRate - option.rate) < 0.0001 ? "active" : ""
                  }`}
                  onClick={() => onSelectSpeed(option.rate)}
                  title={option.title}
                >
                  {option.label}
                </button>
              ))}
            </div>
          </div>
        </div>
      ) : (
        <p className="quadrant-placeholder">{emptyText}</p>
      )}
    </div>
  );
}

export default PlaybackQuadrant;
