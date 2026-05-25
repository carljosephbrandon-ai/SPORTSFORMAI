# Backend (FastAPI)

## Prerequisites
- Windows PowerShell
- Python 3.12 (`python --version`)
- `uv` (Python environment/package manager)

## First-time setup (this computer)
```powershell
cd c:\SPORTSFORMAI\backend
python -m uv python install 3.12
python -m uv venv --python 3.12 .venv312
python -m uv pip install --python .venv312\Scripts\python.exe -r requirements.txt
python -m uv pip install --python .venv312\Scripts\python.exe --pre torch torchvision --index-url https://download.pytorch.org/whl/nightly/cu128
```

## Run the backend server
```powershell
cd c:\SPORTSFORMAI\backend
.venv312\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Run both backend and frontend from project root
```powershell
cd c:\SPORTSFORMAI
.\start-dev.ps1
```

Stop both:
```powershell
cd c:\SPORTSFORMAI
.\stop-dev.ps1
```

Backend URL: `http://127.0.0.1:8000`  
API docs: `http://127.0.0.1:8000/docs`
Recordings folder: `c:\SPORTSFORMAI\backend\recordings` (`.mp4` files)
Pose overlays: generated as `*_pose_overlay.mp4` next to recordings

## Setup on a new Windows computer
1. Install Python 3.12:
```powershell
winget install --id Python.Python.3.12 -e --accept-package-agreements --accept-source-agreements
```
2. Install `uv`:
```powershell
winget install --id astral-sh.uv -e --source winget --accept-package-agreements --accept-source-agreements
```
3. Close/reopen PowerShell so new PATH entries are loaded.
4. Run the setup commands from "First-time setup".

## Notes
- If `uv` is still not on PATH, use `python -m uv ...` commands (as shown above).
- First pose-processing run downloads the YOLO pose weights (`yolov8m-pose.pt`) automatically.
- `.\start-dev.ps1` now prefers `backend\.venv312` automatically and falls back to `backend\.venv` if needed.
