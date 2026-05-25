function CameraQuadrant({
  videoRef,
  cameraEnabled,
  recordingEnabled,
  uploadingRecording,
  hasSelectedUser,
  onStartRecording,
  onStopRecording,
}) {
  return (
    <div className="quadrant camera-quadrant">
      <video ref={videoRef} autoPlay playsInline muted className="video" />
      <div className="camera-overlay-controls">
        <button
          type="button"
          className="camera-icon-button"
          onClick={onStartRecording}
          disabled={!cameraEnabled || recordingEnabled || uploadingRecording || !hasSelectedUser}
          title="start recording"
          aria-label="start recording"
        >
          <span className="record-icon" aria-hidden="true">
            &#9679;
          </span>
        </button>
        <button
          type="button"
          className="camera-icon-button"
          onClick={onStopRecording}
          disabled={!recordingEnabled}
          title="stop recording"
          aria-label="stop recording"
        >
          <span className="stop-icon" aria-hidden="true">
            &#9632;
          </span>
        </button>
      </div>
    </div>
  );
}

export default CameraQuadrant;
