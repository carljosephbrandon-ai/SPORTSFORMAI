# Frontend (React + Vite)

## Prerequisites
- Windows PowerShell
- Node.js LTS (`node --version`, `npm --version`)

## First-time setup (this computer)
```powershell
cd c:\SPORTSFORMAI\frontend
npm install
```

## Run the frontend dev server
```powershell
cd c:\SPORTSFORMAI\frontend
npm run dev
```

## Run both frontend and backend from project root
```powershell
cd c:\SPORTSFORMAI
.\start-dev.ps1
```

Stop both:
```powershell
cd c:\SPORTSFORMAI
.\stop-dev.ps1
```

Default URL: `http://127.0.0.1:5173`

## Backend URL configuration
The app sends webcam frames to:
- `VITE_API_URL` if set, otherwise
- `http://127.0.0.1:8000`

The UI now uses WebRTC for transport and provides:
- `Start Backend Recording`
- `Stop Backend Recording`

To override, create `frontend/.env`:
```env
VITE_API_URL=http://127.0.0.1:8000
```

## Setup on a new Windows computer
1. Install Node.js LTS:
```powershell
winget install --id OpenJS.NodeJS.LTS -e --accept-package-agreements --accept-source-agreements
```
2. Close/reopen PowerShell so PATH is refreshed.
3. Run the setup commands from "First-time setup".

## Other useful commands
```powershell
npm run build
npm run preview
```
