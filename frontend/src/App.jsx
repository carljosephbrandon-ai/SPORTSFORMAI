import { useEffect, useRef, useState } from "react";

import {
  ANGLE_OPTIONS,
  MIN_RECORDING_FPS,
  TARGET_RECORDING_FPS,
} from "./config/constants";
import VideoSidebar from "./features/media/VideoSidebar";
import {
  buildVideoUrl,
  deleteVideoApi,
  listUserVideosApi,
  loadPoseSeriesApi,
  startPoseProcessingApi,
  uploadRecordedBlobApi,
  uploadVideoFileApi,
} from "./features/media/mediaApi";
import { buildAngleSeriesPath } from "./features/pose/poseChartUtils";
import { formatPoseStatus } from "./features/pose/poseStatus";
import MainQuadrants from "./features/quadrants/MainQuadrants";
import SettingsModal from "./features/settings/SettingsModal";
import {
  getBallDetectorSettingsApi,
  updateBallDetectorSettingsApi,
} from "./features/settings/settingsApi";
import UserPanel from "./features/users/UserPanel";
import {
  createUserApi,
  listUsersApi,
  setGoldenTemplateApi,
} from "./features/users/usersApi";

function App() {
  const videoRef = useRef(null);
  const selectedPlaybackVideoRef = useRef(null);
  const goldenPlaybackVideoRef = useRef(null);
  const uploadVideoInputRef = useRef(null);
  const playbackSyncGuardRef = useRef(false);
  const mediaStreamRef = useRef(null);
  const mediaRecorderRef = useRef(null);
  const recordedChunksRef = useRef([]);
  const recordingUserUidRef = useRef("");

  const [cameraEnabled, setCameraEnabled] = useState(false);
  const [recordingEnabled, setRecordingEnabled] = useState(false);
  const [uploadingRecording, setUploadingRecording] = useState(false);
  const [uploadingVideoFile, setUploadingVideoFile] = useState(false);
  const [, setStatusText] = useState("Idle");
  const [, setLastBackendInfo] = useState(null);
  const [users, setUsers] = useState([]);
  const [selectedUserUid, setSelectedUserUid] = useState("");
  const [showAddUserForm, setShowAddUserForm] = useState(false);
  const [showSettingsModal, setShowSettingsModal] = useState(false);
  const [detectorSettings, setDetectorSettings] = useState(null);
  const [settingsLoading, setSettingsLoading] = useState(false);
  const [settingsSaving, setSettingsSaving] = useState(false);
  const [newUserDisplayName, setNewUserDisplayName] = useState("");
  const [newUserSport, setNewUserSport] = useState("");
  const [currentUserVideos, setCurrentUserVideos] = useState([]);
  const [goldenTemplateName, setGoldenTemplateName] = useState("");
  const [dragOverTemplateField, setDragOverTemplateField] = useState(false);
  const [deletingVideoName, setDeletingVideoName] = useState("");
  const [selectedListVideoName, setSelectedListVideoName] = useState("");
  const [overlayPlaybackFallbacks, setOverlayPlaybackFallbacks] = useState({});
  const [selectedPoseSeries, setSelectedPoseSeries] = useState(null);
  const [goldenPoseSeries, setGoldenPoseSeries] = useState(null);
  const [activeAngleKey, setActiveAngleKey] = useState("left_elbow_deg");
  const [playbackCursorSec, setPlaybackCursorSec] = useState(0);
  const [playbackRate, setPlaybackRate] = useState(1);

  const selectedUser = users.find((user) => user.uid === selectedUserUid) || null;
  const selectedListVideo =
    currentUserVideos.find((video) => video.name === selectedListVideoName) || null;
  const goldenTemplateVideo =
    currentUserVideos.find((video) => video.name === goldenTemplateName) || null;
  const selectedPoseSeriesVersion = selectedListVideo
    ? `${selectedListVideo.name}:${selectedListVideo.pose_updated_at || ""}:${
        selectedListVideo.has_pose_angles ? "1" : "0"
      }`
    : "";
  const goldenPoseSeriesVersion = goldenTemplateVideo
    ? `${goldenTemplateVideo.name}:${goldenTemplateVideo.pose_updated_at || ""}:${
        goldenTemplateVideo.has_pose_angles ? "1" : "0"
      }`
    : "";
  const selectedUserPossessive = selectedUser
    ? `${selectedUser.display_name}${
        selectedUser.display_name.endsWith("s") ? "'" : "'s"
      }`
    : "Current User";
  const selectedListVideoPoseReady =
    selectedListVideo?.pose_status === "completed" && selectedListVideo?.has_pose_overlay;
  const goldenTemplatePoseReady =
    goldenTemplateVideo?.pose_status === "completed" &&
    goldenTemplateVideo?.has_pose_overlay;
  const usePoseOverlay =
    selectedListVideoPoseReady &&
    !overlayPlaybackFallbacks[selectedListVideo?.name || ""];
  const useGoldenPoseOverlay =
    goldenTemplatePoseReady &&
    !overlayPlaybackFallbacks[goldenTemplateVideo?.name || ""];

  const selectedListVideoUrl = buildVideoUrl(
    selectedUserUid,
    selectedListVideo,
    usePoseOverlay
  );
  const goldenTemplateVideoUrl = buildVideoUrl(
    selectedUserUid,
    goldenTemplateVideo,
    useGoldenPoseOverlay
  );

  const selectedAngleSamples = (selectedPoseSeries?.frames || []).map((frame) => ({
    timeSec: Number(frame?.time_sec ?? 0),
    value:
      typeof frame?.[activeAngleKey] === "number" ? Number(frame[activeAngleKey]) : null,
  }));
  const goldenAngleSamples = (goldenPoseSeries?.frames || []).map((frame) => ({
    timeSec: Number(frame?.time_sec ?? 0),
    value:
      typeof frame?.[activeAngleKey] === "number" ? Number(frame[activeAngleKey]) : null,
  }));
  const allAngleSamples = [...selectedAngleSamples, ...goldenAngleSamples].filter(
    (sample) => sample.value !== null && Number.isFinite(sample.timeSec)
  );
  const isConfidenceMetric = activeAngleKey === "volleyball_confidence";
  const chartHasData = allAngleSamples.length > 0;
  const chartWidth = 860;
  const chartHeight = 280;
  const chartPadding = { left: 44, right: 14, top: 14, bottom: 30 };
  const chartXMax = Math.max(
    1,
    ...selectedAngleSamples.map((sample) => sample.timeSec),
    ...goldenAngleSamples.map((sample) => sample.timeSec)
  );
  const chartXDenominator = chartXMax > 0 ? chartXMax : 1;
  const chartYValues = allAngleSamples.map((sample) => Number(sample.value));
  const rawYMin = chartHasData ? Math.min(...chartYValues) : 0;
  const rawYMax = chartHasData ? Math.max(...chartYValues) : isConfidenceMetric ? 1 : 180;
  const chartYMin = isConfidenceMetric
    ? Math.max(0, Math.min(rawYMin - 0.05, 0.9))
    : Math.max(0, rawYMin - 8);
  const chartYMax = isConfidenceMetric
    ? Math.min(1, Math.max(rawYMax + 0.05, chartYMin + 0.1))
    : Math.min(180, Math.max(rawYMax + 8, chartYMin + 20));
  const chartYDenominator = chartYMax - chartYMin || 1;
  const chartYTicks = Array.from({ length: 5 }, (_, index) => {
    const ratio = index / 4;
    return chartYMax - ratio * (chartYMax - chartYMin);
  });
  const chartXTicks = Array.from({ length: 5 }, (_, index) => {
    const ratio = index / 4;
    return ratio * chartXMax;
  });
  const xScale = (timeSec) => {
    const usableWidth = chartWidth - chartPadding.left - chartPadding.right;
    return (
      chartPadding.left +
      (Math.max(0, Math.min(timeSec, chartXMax)) / chartXDenominator) * usableWidth
    );
  };
  const yScale = (angle) => {
    const usableHeight = chartHeight - chartPadding.top - chartPadding.bottom;
    return chartPadding.top + ((chartYMax - angle) / chartYDenominator) * usableHeight;
  };
  const selectedSeriesPath = buildAngleSeriesPath(selectedAngleSamples, xScale, yScale);
  const goldenSeriesPath = buildAngleSeriesPath(goldenAngleSamples, xScale, yScale);
  const playbackCursorX = xScale(playbackCursorSec);

  const activeAngleLabel =
    ANGLE_OPTIONS.find((option) => option.key === activeAngleKey)?.label ||
    activeAngleKey;
  const formatChartYTick = (value) =>
    isConfidenceMetric ? value.toFixed(2) : String(Math.round(value));

  const loadUsers = async () => {
    try {
      const payload = await listUsersApi();
      setUsers(payload);
      if (payload.length > 0) {
        setSelectedUserUid((previousUid) => {
          if (payload.some((user) => user.uid === previousUid)) {
            return previousUid;
          }
          return payload[0].uid;
        });
      }
    } catch (error) {
      setStatusText(`User load error: ${error.message}`);
    }
  };

  const loadDetectorSettings = async () => {
    setSettingsLoading(true);
    try {
      const payload = await getBallDetectorSettingsApi();
      setDetectorSettings(payload);
    } catch (error) {
      setStatusText(`Settings load error: ${error.message}`);
    } finally {
      setSettingsLoading(false);
    }
  };

  const openSettingsModal = () => {
    setShowSettingsModal(true);
    void loadDetectorSettings();
  };

  const saveDetectorSettings = async (payload) => {
    setSettingsSaving(true);
    try {
      const response = await updateBallDetectorSettingsApi(payload);
      setDetectorSettings(response);
      setShowSettingsModal(false);
      setStatusText(
        `Saved detector settings (${response.backend}, ${
          response.backend === "owlv2"
            ? response.owlv2_confidence
            : response.grounding_dino_confidence
        })`
      );
    } catch (error) {
      setStatusText(`Settings save error: ${error.message}`);
    } finally {
      setSettingsSaving(false);
    }
  };

  const createUser = async (event) => {
    event.preventDefault();

    const displayName = newUserDisplayName.trim();
    const sport = newUserSport.trim();

    if (!displayName || !sport) {
      setStatusText("Display name and sport are required");
      return;
    }

    try {
      const payload = await createUserApi(displayName, sport);
      setUsers((previousUsers) =>
        [...previousUsers, payload].sort((a, b) =>
          a.display_name.localeCompare(b.display_name)
        )
      );
      setSelectedUserUid(payload.uid);
      setShowAddUserForm(false);
      setNewUserDisplayName("");
      setNewUserSport("");
      setStatusText(`User "${payload.display_name}" added`);
    } catch (error) {
      setStatusText(`Create user error: ${error.message}`);
    }
  };

  const loadUserVideos = async (userUid) => {
    if (!userUid) {
      setCurrentUserVideos([]);
      setGoldenTemplateName("");
      setSelectedListVideoName("");
      return;
    }

    try {
      const payload = await listUserVideosApi(userUid);
      const videos = payload.videos || [];
      setCurrentUserVideos(videos);
      setGoldenTemplateName(payload.golden_template || "");
      setSelectedListVideoName((previousSelectedName) => {
        if (videos.length === 0) {
          return "";
        }
        if (videos.some((video) => video.name === previousSelectedName)) {
          return previousSelectedName;
        }
        return videos[0].name;
      });
    } catch (error) {
      setStatusText(`Video list error: ${error.message}`);
    }
  };

  const setGoldenTemplate = async (videoName) => {
    if (!selectedUserUid) {
      return;
    }

    try {
      const payload = await setGoldenTemplateApi(selectedUserUid, videoName);
      setGoldenTemplateName(payload.golden_template || "");
      setUsers((previousUsers) =>
        previousUsers.map((user) =>
          user.uid === payload.uid ? { ...user, ...payload } : user
        )
      );
      setStatusText(`Golden template set: ${videoName}`);
    } catch (error) {
      setStatusText(`Golden template error: ${error.message}`);
    }
  };

  const startPoseProcessing = async (videoName) => {
    if (!selectedUserUid || !videoName) {
      return;
    }

    try {
      setOverlayPlaybackFallbacks((previous) => {
        const updated = { ...previous };
        delete updated[videoName];
        return updated;
      });
      await startPoseProcessingApi(selectedUserUid, videoName);
      setStatusText(`Started pose processing for ${videoName}`);
      void loadUserVideos(selectedUserUid);
    } catch (error) {
      setStatusText(`Pose processing error: ${error.message}`);
    }
  };

  const deleteVideo = async (videoName) => {
    if (!selectedUserUid) {
      return;
    }

    const confirmed = window.confirm(`Delete "${videoName}"?`);
    if (!confirmed) {
      return;
    }

    setDeletingVideoName(videoName);
    try {
      const payload = await deleteVideoApi(selectedUserUid, videoName);
      setCurrentUserVideos((previousVideos) => {
        const remainingVideos = previousVideos.filter(
          (video) => video.name !== videoName
        );
        setSelectedListVideoName((previousSelectedName) => {
          if (previousSelectedName !== videoName) {
            return previousSelectedName;
          }
          return remainingVideos.length > 0 ? remainingVideos[0].name : "";
        });
        return remainingVideos;
      });

      if (payload?.cleared_golden_template || goldenTemplateName === videoName) {
        setGoldenTemplateName("");
        setUsers((previousUsers) =>
          previousUsers.map((user) =>
            user.uid === selectedUserUid
              ? { ...user, golden_template: null }
              : user
          )
        );
      }

      setStatusText(`Deleted video: ${videoName}`);
    } catch (error) {
      setStatusText(`Delete video error: ${error.message}`);
    } finally {
      setDeletingVideoName("");
    }
  };

  const onVideoDragStart = (event, videoName) => {
    event.dataTransfer.setData("text/plain", videoName);
    event.dataTransfer.effectAllowed = "copy";
  };

  const onTemplateDrop = (event) => {
    event.preventDefault();
    setDragOverTemplateField(false);
    const droppedVideoName = event.dataTransfer.getData("text/plain");
    if (!droppedVideoName) {
      return;
    }
    setGoldenTemplateName(droppedVideoName);
    void setGoldenTemplate(droppedVideoName);
  };

  const startCamera = async () => {
    if (cameraEnabled) {
      return;
    }

    try {
      const attempts = [
        {
          width: { ideal: 1280 },
          height: { ideal: 720 },
          frameRate: { exact: TARGET_RECORDING_FPS },
        },
        {
          width: { ideal: 960, max: 960 },
          height: { ideal: 540, max: 540 },
          frameRate: { exact: TARGET_RECORDING_FPS },
        },
        {
          width: { ideal: 640, max: 640 },
          height: { ideal: 480, max: 480 },
          frameRate: { exact: TARGET_RECORDING_FPS },
        },
        {
          width: { ideal: 1280 },
          height: { ideal: 720 },
          frameRate: { exact: MIN_RECORDING_FPS },
        },
        {
          width: { ideal: 960, max: 960 },
          height: { ideal: 540, max: 540 },
          frameRate: { exact: MIN_RECORDING_FPS },
        },
        {
          width: { ideal: 640, max: 640 },
          height: { ideal: 480, max: 480 },
          frameRate: { exact: MIN_RECORDING_FPS },
        },
      ];

      let stream = null;
      let bestMeasuredFps = 0;
      let lastError = null;
      for (const videoConstraints of attempts) {
        try {
          const candidateStream = await navigator.mediaDevices.getUserMedia({
            video: videoConstraints,
            audio: false,
          });
          const candidateTrack = candidateStream.getVideoTracks()[0];
          const candidateSettings = candidateTrack?.getSettings?.() || {};
          const actualFps = Number(candidateSettings.frameRate || 0);
          if (actualFps >= TARGET_RECORDING_FPS - 0.5) {
            if (stream) {
              stream.getTracks().forEach((track) => track.stop());
            }
            stream = candidateStream;
            bestMeasuredFps = actualFps;
            break;
          }

          if (actualFps >= MIN_RECORDING_FPS - 0.5 && actualFps > bestMeasuredFps) {
            if (stream) {
              stream.getTracks().forEach((track) => track.stop());
            }
            stream = candidateStream;
            bestMeasuredFps = actualFps;
          } else {
            candidateStream.getTracks().forEach((track) => track.stop());
          }

          if (actualFps < MIN_RECORDING_FPS - 0.5) {
            lastError = new Error(
              `Camera returned ${actualFps.toFixed(2)} fps, below minimum ${MIN_RECORDING_FPS} fps`
            );
          }
        } catch (error) {
          lastError = error;
        }
      }

      if (!stream) {
        throw (
          lastError ||
          new Error(`Unable to open camera at minimum ${MIN_RECORDING_FPS} fps`)
        );
      }

      mediaStreamRef.current = stream;

      const [videoTrack] = stream.getVideoTracks();
      if (videoTrack) {
        videoTrack.contentHint = "detail";
      }

      if (videoRef.current) {
        videoRef.current.srcObject = stream;
      }

      setCameraEnabled(true);
      const settings = videoTrack?.getSettings?.();
      if (settings?.width && settings?.height) {
        const fpsLabel = settings?.frameRate
          ? `${Math.round(settings.frameRate)}fps`
          : "fps unknown";
        setStatusText(
          `Camera enabled (${settings.width}x${settings.height}, ${fpsLabel}, target ${TARGET_RECORDING_FPS})`
        );
      } else {
        setStatusText("Camera enabled");
      }
    } catch (error) {
      setStatusText(`Camera error: ${error.message}`);
    }
  };

  const getPreferredMediaRecorderMimeType = () => {
    const candidates = [
      "video/webm;codecs=vp9",
      "video/webm;codecs=vp8",
      "video/webm",
      "video/mp4",
    ];
    for (const candidate of candidates) {
      if (window.MediaRecorder?.isTypeSupported?.(candidate)) {
        return candidate;
      }
    }
    return "";
  };

  const uploadUserVideoFile = async (event) => {
    const file = event.target.files?.[0];
    event.target.value = "";
    if (!file) {
      return;
    }
    if (!selectedUserUid) {
      setStatusText("Select or add a user before uploading");
      return;
    }

    setUploadingVideoFile(true);
    try {
      const payload = await uploadVideoFileApi(selectedUserUid, file);
      const uploadedVideoName =
        payload?.file_name || payload?.recording_file?.split(/[\\/]/).pop();
      if (uploadedVideoName) {
        setSelectedListVideoName(uploadedVideoName);
      }
      await loadUserVideos(selectedUserUid);
      setStatusText(`Uploaded video: ${file.name}`);
    } catch (error) {
      setStatusText(`Video upload error: ${error.message}`);
    } finally {
      setUploadingVideoFile(false);
    }
  };

  const startRecordingSession = async () => {
    if (recordingEnabled || uploadingRecording) {
      return;
    }
    if (!cameraEnabled || !mediaStreamRef.current) {
      setStatusText("Camera is not ready");
      return;
    }
    if (!selectedUser) {
      setStatusText("Select or add a user before recording");
      return;
    }
    if (!window.MediaRecorder) {
      setStatusText("MediaRecorder is not supported in this browser");
      return;
    }

    try {
      const mimeType = getPreferredMediaRecorderMimeType();
      const recorderOptions = {
        videoBitsPerSecond: 20_000_000,
      };
      if (mimeType) {
        recorderOptions.mimeType = mimeType;
      }

      const recorder = new MediaRecorder(mediaStreamRef.current, recorderOptions);
      recordedChunksRef.current = [];
      recordingUserUidRef.current = selectedUser.uid;
      mediaRecorderRef.current = recorder;

      recorder.ondataavailable = (event) => {
        if (event.data && event.data.size > 0) {
          recordedChunksRef.current.push(event.data);
        }
      };

      recorder.onerror = () => {
        setStatusText("MediaRecorder error");
      };

      recorder.onstop = () => {
        void (async () => {
          const userUid = recordingUserUidRef.current;
          recordingUserUidRef.current = "";
          const chunks = recordedChunksRef.current;
          recordedChunksRef.current = [];

          if (!userUid || chunks.length === 0) {
            if (chunks.length === 0) {
              setStatusText("Recording produced no data");
            }
            mediaRecorderRef.current = null;
            return;
          }

          setUploadingRecording(true);
          try {
            const outputType = recorder.mimeType || "video/webm";
            const blob = new Blob(chunks, { type: outputType });
            const payload = await uploadRecordedBlobApi(userUid, blob);
            setLastBackendInfo(payload);
            const recordedVideoName =
              payload?.file_name || payload?.recording_file?.split(/[\\/]/).pop();
            if (recordedVideoName) {
              setSelectedListVideoName(recordedVideoName);
            }
            setStatusText("Recording uploaded");
            void loadUserVideos(userUid);
          } catch (error) {
            setStatusText(`Recording upload error: ${error.message}`);
          } finally {
            setUploadingRecording(false);
            mediaRecorderRef.current = null;
          }
        })();
      };

      recorder.start(250);
      setRecordingEnabled(true);
      setStatusText(`Recording started for ${selectedUser.display_name}`);
    } catch (error) {
      setRecordingEnabled(false);
      setStatusText(`Start recording error: ${error.message}`);
    }
  };

  const stopRecordingSession = async () => {
    const recorder = mediaRecorderRef.current;
    if (!recorder || recorder.state !== "recording") {
      return;
    }
    setRecordingEnabled(false);
    setStatusText("Finalizing recording...");
    recorder.stop();
  };

  const syncPlaybackTime = (sourceVideo, targetVideo) => {
    if (!sourceVideo || !targetVideo) {
      return;
    }
    if (!Number.isFinite(sourceVideo.currentTime)) {
      return;
    }
    if (Math.abs(sourceVideo.currentTime - targetVideo.currentTime) > 0.08) {
      targetVideo.currentTime = sourceVideo.currentTime;
    }
  };

  const handlePlaybackSyncPlay = async (sourceVideo, targetVideo) => {
    if (!sourceVideo || !targetVideo || playbackSyncGuardRef.current) {
      return;
    }
    playbackSyncGuardRef.current = true;
    try {
      syncPlaybackTime(sourceVideo, targetVideo);
      if (Math.abs(sourceVideo.playbackRate - targetVideo.playbackRate) > 0.01) {
        targetVideo.playbackRate = sourceVideo.playbackRate;
      }
      if (targetVideo.paused) {
        await targetVideo.play();
      }
    } catch {
      setStatusText("Unable to synchronize dual playback");
    } finally {
      playbackSyncGuardRef.current = false;
    }
  };

  const handlePlaybackSyncPause = (sourceVideo, targetVideo) => {
    if (!sourceVideo || !targetVideo || playbackSyncGuardRef.current) {
      return;
    }
    playbackSyncGuardRef.current = true;
    try {
      syncPlaybackTime(sourceVideo, targetVideo);
      if (!targetVideo.paused) {
        targetVideo.pause();
      }
    } finally {
      playbackSyncGuardRef.current = false;
    }
  };

  const handlePlaybackSyncSeek = (sourceVideo, targetVideo) => {
    if (!sourceVideo || !targetVideo || playbackSyncGuardRef.current) {
      return;
    }
    playbackSyncGuardRef.current = true;
    try {
      syncPlaybackTime(sourceVideo, targetVideo);
    } finally {
      playbackSyncGuardRef.current = false;
    }
  };

  const handlePlaybackSyncRateChange = (sourceVideo, targetVideo) => {
    if (!sourceVideo || !targetVideo || playbackSyncGuardRef.current) {
      return;
    }
    playbackSyncGuardRef.current = true;
    try {
      if (Math.abs(sourceVideo.playbackRate - targetVideo.playbackRate) > 0.01) {
        targetVideo.playbackRate = sourceVideo.playbackRate;
      }
    } finally {
      playbackSyncGuardRef.current = false;
    }
  };

  const applyPlaybackRate = (rate) => {
    setPlaybackRate(rate);
    const selectedVideo = selectedPlaybackVideoRef.current;
    const goldenVideo = goldenPlaybackVideoRef.current;
    if (selectedVideo) {
      selectedVideo.playbackRate = rate;
    }
    if (goldenVideo) {
      goldenVideo.playbackRate = rate;
    }
  };

  useEffect(() => {
    void loadUsers();
  }, []);

  useEffect(() => {
    void startCamera();
  }, []);

  useEffect(() => {
    void loadUserVideos(selectedUserUid);
  }, [selectedUserUid]);

  useEffect(() => {
    if (!selectedUserUid) {
      return;
    }
    const hasPoseWorkInProgress = currentUserVideos.some(
      (video) => video.pose_status === "queued" || video.pose_status === "running"
    );
    if (!hasPoseWorkInProgress) {
      return;
    }

    const intervalId = window.setInterval(() => {
      void loadUserVideos(selectedUserUid);
    }, 1000);

    return () => window.clearInterval(intervalId);
  }, [currentUserVideos, selectedUserUid]);

  useEffect(() => {
    setOverlayPlaybackFallbacks({});
  }, [selectedUserUid, selectedListVideoName, goldenTemplateName]);

  useEffect(() => {
    setPlaybackCursorSec(0);
  }, [selectedUserUid, selectedListVideoName]);

  useEffect(() => {
    let cancelled = false;

    const hydratePoseSeries = async () => {
      if (!selectedUserUid) {
        setSelectedPoseSeries(null);
        setGoldenPoseSeries(null);
        return;
      }

      setSelectedPoseSeries(null);
      setGoldenPoseSeries(null);

      const [selectedSeries, goldenSeries] = await Promise.all([
        loadPoseSeriesApi(selectedUserUid, selectedListVideo),
        loadPoseSeriesApi(selectedUserUid, goldenTemplateVideo),
      ]);

      if (cancelled) {
        return;
      }

      setSelectedPoseSeries(selectedSeries);
      setGoldenPoseSeries(goldenSeries);
    };

    void hydratePoseSeries();
    return () => {
      cancelled = true;
    };
  }, [selectedUserUid, selectedPoseSeriesVersion, goldenPoseSeriesVersion]);

  useEffect(() => {
    return () => {
      const recorder = mediaRecorderRef.current;
      if (recorder && recorder.state === "recording") {
        try {
          recorder.stop();
        } catch {
          // Ignore recorder stop errors during unmount.
        }
      }
      if (mediaStreamRef.current) {
        mediaStreamRef.current.getTracks().forEach((track) => track.stop());
      }
    };
  }, []);

  const selectedPlaybackProps = {
    video: selectedListVideo,
    videoKey: `${selectedUserUid}-${selectedListVideo?.name || "none"}-${
      selectedListVideo?.modified_at || ""
    }-${selectedListVideo?.pose_status || ""}-${usePoseOverlay ? "overlay" : "raw"}`,
    videoRef: selectedPlaybackVideoRef,
    videoUrl: selectedListVideoUrl,
    playbackRate,
    onSelectSpeed: applyPlaybackRate,
    onPlay: async () => {
      const sourceVideo = selectedPlaybackVideoRef.current;
      setPlaybackCursorSec(sourceVideo?.currentTime || 0);
      await handlePlaybackSyncPlay(sourceVideo, goldenPlaybackVideoRef.current);
    },
    onPause: () => {
      const sourceVideo = selectedPlaybackVideoRef.current;
      setPlaybackCursorSec(sourceVideo?.currentTime || 0);
      handlePlaybackSyncPause(sourceVideo, goldenPlaybackVideoRef.current);
    },
    onSeeked: () => {
      const sourceVideo = selectedPlaybackVideoRef.current;
      setPlaybackCursorSec(sourceVideo?.currentTime || 0);
      handlePlaybackSyncSeek(sourceVideo, goldenPlaybackVideoRef.current);
    },
    onRateChange: () => {
      const sourceVideo = selectedPlaybackVideoRef.current;
      if (sourceVideo) {
        setPlaybackRate(sourceVideo.playbackRate);
      }
      handlePlaybackSyncRateChange(
        selectedPlaybackVideoRef.current,
        goldenPlaybackVideoRef.current
      );
    },
    onTimeUpdate: (event) => setPlaybackCursorSec(event.currentTarget.currentTime || 0),
    onLoadedMetadata: (event) => {
      const video = event.currentTarget;
      video.playbackRate = playbackRate;
      setPlaybackCursorSec(video.currentTime || 0);
    },
    onError: () => {
      if (usePoseOverlay && selectedListVideo) {
        setOverlayPlaybackFallbacks((previous) => ({
          ...previous,
          [selectedListVideo.name]: true,
        }));
        setStatusText("Pose overlay playback failed, showing original video");
      }
    },
  };

  const goldenPlaybackProps = {
    video: goldenTemplateVideo,
    videoKey: `${selectedUserUid}-${goldenTemplateVideo?.name || "none"}-${
      goldenTemplateVideo?.modified_at || ""
    }-${goldenTemplateVideo?.pose_status || ""}-${
      useGoldenPoseOverlay ? "overlay" : "raw"
    }`,
    videoRef: goldenPlaybackVideoRef,
    videoUrl: goldenTemplateVideoUrl,
    playbackRate,
    onSelectSpeed: applyPlaybackRate,
    onPlay: async () => {
      const sourceVideo = goldenPlaybackVideoRef.current;
      setPlaybackCursorSec(sourceVideo?.currentTime || 0);
      await handlePlaybackSyncPlay(sourceVideo, selectedPlaybackVideoRef.current);
    },
    onPause: () => {
      const sourceVideo = goldenPlaybackVideoRef.current;
      setPlaybackCursorSec(sourceVideo?.currentTime || 0);
      handlePlaybackSyncPause(sourceVideo, selectedPlaybackVideoRef.current);
    },
    onSeeked: () => {
      const sourceVideo = goldenPlaybackVideoRef.current;
      setPlaybackCursorSec(sourceVideo?.currentTime || 0);
      handlePlaybackSyncSeek(sourceVideo, selectedPlaybackVideoRef.current);
    },
    onRateChange: () => {
      const sourceVideo = goldenPlaybackVideoRef.current;
      if (sourceVideo) {
        setPlaybackRate(sourceVideo.playbackRate);
      }
      handlePlaybackSyncRateChange(
        goldenPlaybackVideoRef.current,
        selectedPlaybackVideoRef.current
      );
    },
    onTimeUpdate: (event) => setPlaybackCursorSec(event.currentTarget.currentTime || 0),
    onLoadedMetadata: (event) => {
      event.currentTarget.playbackRate = playbackRate;
    },
    onError: () => {
      if (useGoldenPoseOverlay && goldenTemplateVideo) {
        setOverlayPlaybackFallbacks((previous) => ({
          ...previous,
          [goldenTemplateVideo.name]: true,
        }));
        setStatusText("Golden overlay playback failed, showing original video");
      }
    },
  };

  const angleChartProps = {
    activeAngleKey,
    setActiveAngleKey,
    chartHasData,
    chartWidth,
    chartHeight,
    chartPadding,
    chartYTicks,
    chartXTicks,
    yScale,
    xScale,
    selectedSeriesPath,
    goldenSeriesPath,
    playbackCursorX,
    activeAngleLabel,
    formatYTick: formatChartYTick,
  };

  const cameraProps = {
    videoRef,
    cameraEnabled,
    recordingEnabled,
    uploadingRecording,
    hasSelectedUser: Boolean(selectedUser),
    onStartRecording: () => void startRecordingSession(),
    onStopRecording: () => void stopRecordingSession(),
  };

  return (
    <main className="app">
      <div className="layout">
        <UserPanel
          users={users}
          selectedUserUid={selectedUserUid}
          setSelectedUserUid={setSelectedUserUid}
          showAddUserForm={showAddUserForm}
          setShowAddUserForm={setShowAddUserForm}
          newUserDisplayName={newUserDisplayName}
          setNewUserDisplayName={setNewUserDisplayName}
          newUserSport={newUserSport}
          setNewUserSport={setNewUserSport}
          onCreateUser={(event) => void createUser(event)}
          onOpenSettings={openSettingsModal}
        />

        <MainQuadrants
          camera={cameraProps}
          angleChart={angleChartProps}
          selectedPlayback={selectedPlaybackProps}
          goldenPlayback={goldenPlaybackProps}
        />

        <VideoSidebar
          selectedUserPossessive={selectedUserPossessive}
          selectedUserUid={selectedUserUid}
          uploadingVideoFile={uploadingVideoFile}
          uploadVideoInputRef={uploadVideoInputRef}
          onUploadUserVideoFile={(event) => void uploadUserVideoFile(event)}
          dragOverTemplateField={dragOverTemplateField}
          setDragOverTemplateField={setDragOverTemplateField}
          onTemplateDrop={onTemplateDrop}
          goldenTemplateName={goldenTemplateName}
          currentUserVideos={currentUserVideos}
          selectedListVideoName={selectedListVideoName}
          onVideoDragStart={onVideoDragStart}
          setSelectedListVideoName={setSelectedListVideoName}
          formatPoseStatus={formatPoseStatus}
          onStartPoseProcessing={startPoseProcessing}
          onDeleteVideo={deleteVideo}
          deletingVideoName={deletingVideoName}
        />
      </div>
      <SettingsModal
        open={showSettingsModal}
        loading={settingsLoading}
        saving={settingsSaving}
        settings={detectorSettings}
        onClose={() => setShowSettingsModal(false)}
        onSave={saveDetectorSettings}
      />
    </main>
  );
}

export default App;
