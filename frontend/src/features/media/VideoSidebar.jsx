function VideoSidebar({
  selectedUserPossessive,
  selectedUserUid,
  uploadingVideoFile,
  uploadVideoInputRef,
  onUploadUserVideoFile,
  dragOverTemplateField,
  setDragOverTemplateField,
  onTemplateDrop,
  goldenTemplateName,
  currentUserVideos,
  selectedListVideoName,
  onVideoDragStart,
  setSelectedListVideoName,
  formatPoseStatus,
  onStartPoseProcessing,
  onDeleteVideo,
  deletingVideoName,
}) {
  return (
    <aside className="video-sidebar">
      <div className="video-sidebar-header">
        <h2>{`${selectedUserPossessive} Videos`}</h2>
        <button
          type="button"
          className="video-upload-button"
          onClick={() => uploadVideoInputRef.current?.click()}
          disabled={!selectedUserUid || uploadingVideoFile}
          title="upload video"
          aria-label="upload video"
        >
          <span className="video-upload-icon" aria-hidden="true">
            &#8679;
          </span>
        </button>
        <input
          ref={uploadVideoInputRef}
          type="file"
          className="video-upload-input"
          accept="video/*,.mp4,.webm,.mov,.avi,.mkv"
          onChange={onUploadUserVideoFile}
        />
      </div>
      <div
        className={`template-dropzone ${dragOverTemplateField ? "drag-over" : ""}`}
        onDragOver={(event) => {
          event.preventDefault();
          setDragOverTemplateField(true);
        }}
        onDragLeave={() => setDragOverTemplateField(false)}
        onDrop={onTemplateDrop}
      >
        <span className="golden-volleyball" aria-hidden="true" />
        <input
          type="text"
          value={goldenTemplateName}
          placeholder="Drop video here for golden template"
          readOnly
        />
      </div>

      <div className="video-list">
        {currentUserVideos.length === 0 ? (
          <p className="video-list-empty">No videos for this user yet.</p>
        ) : (
          currentUserVideos.map((video, index) => (
            <div
              key={video.name}
              className={`video-item ${
                video.name === goldenTemplateName ? "video-item-golden" : ""
              } ${video.name === selectedListVideoName ? "video-item-selected" : ""}`}
            >
              <div
                className="video-item-name"
                draggable
                onDragStart={(event) => onVideoDragStart(event, video.name)}
                onClick={() => setSelectedListVideoName(video.name)}
                title="Drag to golden template field"
              >
                <div className="video-item-title">
                  <span className="video-item-index">{index + 1}.</span> {video.name}
                </div>
                <div
                  className={`video-item-pose-status ${
                    video.pose_status === "failed" ? "video-item-pose-failed" : ""
                  } ${
                    video.pose_status === "running" || video.pose_status === "queued"
                      ? "video-item-pose-running"
                      : ""
                  }`}
                  title={video.pose_error || formatPoseStatus(video)}
                >
                  {formatPoseStatus(video)}
                </div>
              </div>
              <div className="video-item-actions">
                <button
                  type="button"
                  className="video-regenerate-button"
                  draggable={false}
                  onClick={() => void onStartPoseProcessing(video.name)}
                  disabled={video.pose_status === "queued" || video.pose_status === "running"}
                  title="regenerate overlay"
                  aria-label={`regenerate overlay for ${video.name}`}
                >
                  <span aria-hidden="true">&#8635;</span>
                </button>
                <button
                  type="button"
                  className="video-delete-button"
                  draggable={false}
                  onClick={() => void onDeleteVideo(video.name)}
                  disabled={deletingVideoName === video.name}
                  title="Delete video"
                  aria-label={`Delete ${video.name}`}
                >
                  <span aria-hidden="true">&#128465;</span>
                </button>
              </div>
            </div>
          ))
        )}
      </div>
    </aside>
  );
}

export default VideoSidebar;
