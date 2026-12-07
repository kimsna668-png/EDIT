# KIKSMA AI Video Studio — Installation Guide

## 1. Backend Setup (Python 3.11+ & FFmpeg)

1. Install **Python 3.11+** and **FFmpeg** (`ffmpeg` & `ffprobe` on `PATH`).
2. Create a virtual environment and install dependencies:
   ```powershell
   cd c:\Users\MMO\Downloads\ROUTER\kiksma_ai_video_studio_mobile\backend
   python -m venv .venv
   .venv\Scripts\pip install -r requirements.txt
   ```
3. Run the FastAPI server:
   ```powershell
   .venv\Scripts\uvicorn main:app --host 0.0.0.0 --port 8000 --reload
   ```
4. Run the automated test suite:
   ```powershell
   .venv\Scripts\pytest -v
   ```

## 2. Mobile Setup (Flutter & Android 8.0+)

See [BUILD_APK.md](BUILD_APK.md) for Flutter SDK, Android SDK, release keystore signing, and APK/AAB build commands.
