# SPORTSFORMAI

SPORTSFORMAI is a local video analysis app for volleyball form review. The React frontend records or uploads videos, organizes them by athlete, and plays current and golden-template videos side by side. The FastAPI backend stores videos, generates pose overlays, tracks the volleyball, and writes frame-by-frame metrics for charting in the UI.

## What The App Does

- Records webcam video in the browser and uploads it to the backend.
- Accepts uploaded video files in common formats and normalizes them to MP4.
- Stores each athlete's videos under `backend/recordings/<user-folder>/`.
- Lets you choose a golden-template video for comparison.
- Generates pose overlay videos with YOLO person keypoints and volleyball detection.
- Calculates joint-angle time series for elbows, shoulders, knees, hips, and waist.
- Calculates volleyball position, confidence, and ball-to-head metrics.
- Plots current video metrics against the golden-template video in the frontend.
- Persists volleyball detector settings in `backend/ball_detector_settings.json`.

## Project Layout

```text
SPORTSFORMAI/
  backend/        FastAPI API, PostgreSQL user logic, video processing, ML inference
  frontend/       React + Vite UI
  test/           Local detector test images and generated reports
  start-dev.ps1   Starts backend and frontend together
  stop-dev.ps1    Stops backend and frontend process trees
```

## Runtime URLs

- Frontend: `http://127.0.0.1:5173`
- Backend: `http://127.0.0.1:8000`
- Backend API docs: `http://127.0.0.1:8000/docs`

## First-Time Setup

Install prerequisites on Windows:

```powershell
winget install --id Python.Python.3.12 -e --accept-package-agreements --accept-source-agreements
winget install --id astral-sh.uv -e --source winget --accept-package-agreements --accept-source-agreements
winget install --id OpenJS.NodeJS.LTS -e --accept-package-agreements --accept-source-agreements
```

Close and reopen PowerShell after installing so PATH is refreshed.

Set up the backend:

```powershell
cd c:\SPORTSFORMAI\backend
python -m uv python install 3.12
python -m uv venv --python 3.12 .venv312
python -m uv pip install --python .venv312\Scripts\python.exe -r requirements.txt
python -m uv pip install --python .venv312\Scripts\python.exe --pre torch torchvision --index-url https://download.pytorch.org/whl/nightly/cu128
```

Set up the frontend:

```powershell
cd c:\SPORTSFORMAI\frontend
npm install
```

## Start The App

From the project root:

```powershell
cd c:\SPORTSFORMAI
powershell -ExecutionPolicy Bypass -File .\start-dev.ps1
```

The script starts:

- FastAPI backend on `http://127.0.0.1:8000`
- Vite frontend on `http://127.0.0.1:5173`

It also writes `.dev-pids.json` so the stop script knows which process trees to terminate.

Stop both servers:

```powershell
cd c:\SPORTSFORMAI
powershell -ExecutionPolicy Bypass -File .\stop-dev.ps1
```

## Deployment Script

For a local deployment-style run, use the existing startup script with explicit hosts and ports:

```powershell
cd c:\SPORTSFORMAI
powershell -ExecutionPolicy Bypass -File .\start-dev.ps1 `
  -BackendHost 0.0.0.0 `
  -BackendPort 8000 `
  -FrontendHost 0.0.0.0 `
  -FrontendPort 5173
```

This exposes the services on all network interfaces. Use your machine's LAN IP to access the frontend from another device on the same network.

Stop the deployment run:

```powershell
cd c:\SPORTSFORMAI
powershell -ExecutionPolicy Bypass -File .\stop-dev.ps1
```

## Detector Settings

The app supports volleyball detection with:

- `grounding_dino`
- `owlv2`

Use the gear icon in the frontend to open Settings and choose the detector backend and confidence cutoff. Settings are saved to:

```text
backend/ball_detector_settings.json
```

Current defaults:

- Grounding DINO confidence: `0.32`
- OWL-V2 confidence: `0.30`

After changing detector settings, regenerate pose processing for a video so the new detector is applied to the overlay and metrics JSON.

## Useful Commands

Run backend only:

```powershell
cd c:\SPORTSFORMAI\backend
.venv312\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Run frontend only:

```powershell
cd c:\SPORTSFORMAI\frontend
npm run dev
```

Build frontend:

```powershell
cd c:\SPORTSFORMAI\frontend
npm run build
```

Run the OWL-V2 detector unit test:

```powershell
cd c:\SPORTSFORMAI
backend\.venv312\Scripts\python.exe -m unittest backend/tests/test_owlv2_volleyball_detection.py -v
```

## Local Data

- Raw videos: `backend/recordings/<user-folder>/*.mp4`
- Pose overlays: `backend/recordings/<user-folder>/*_pose_overlay.mp4`
- Pose metrics JSON: `backend/recordings/<user-folder>/*_pose_angles.json`
- Detector settings: `backend/ball_detector_settings.json`
- Dev server PID file: `.dev-pids.json`

