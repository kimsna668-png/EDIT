# KIKSMA AI Video Studio — Backend API Reference

Base URL (Development): `http://127.0.0.1:8000` (Android Emulator: `http://10.0.2.2:8000`)

## Authentication
- When `AUTH_ENABLED=true`, all `/api/*` endpoints require `Authorization: Bearer <jwt_token>`.
- When `AUTH_ENABLED=false` (local studio default), requests are authorized automatically.

## Endpoints

### Health
- `GET /health` — Service health & version check.

### Projects
- `POST /api/projects` — Create a new project (`title`, `project_type`, `source_language`, `target_language`).
- `GET /api/projects` — List projects.
- `GET /api/projects/{id}` — Retrieve project details.
- `DELETE /api/projects/{id}` — Delete project.

### Video Upload & Metadata
- `POST /api/video/upload` — Streaming multipart upload (`mp4`, `mov`, `mkv`, `avi`, `webm`) with size & extension validation.
- `GET /api/video/{id}/metadata` — Retrieve video metadata (filename, size, resolution, duration, codec).

### AI Pipeline Tasks (Non-Blocking Background Workers)
- `POST /api/transcription/start` & `GET /api/transcription/{id}/status`
- `POST /api/translation/start` & `GET /api/translation/{id}/status`
- `POST /api/dubbing/start` & `GET /api/dubbing/{id}/status`
- `POST /api/recap/start` & `GET /api/recap/{id}/status`
- `POST /api/render/start` & `GET /api/render/{id}/status`
- `POST /api/tasks/{id}/cancel` — Cancel an active background task.

### Downloads & Real-Time Progress
- `GET /api/download/{id}` — Download rendered MP4, SRT, or TTS audio artifact.
- `WS /ws/tasks/{task_id}` — WebSocket stream emitting JSON task progress updates (`status`, `progress`, `stage`, `result`, `error`).
