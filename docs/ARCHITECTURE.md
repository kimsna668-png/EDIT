# Phase 1: Requirements & System Architecture

## 1. High-Level Architecture

KIKSMA AI VIDEO STUDIO MOBILE uses a **split client–server architecture** optimized for Android smartphones:

```text
+-----------------------------------------------------------------------+
|                     ANDROID MOBILE APP (Flutter)                      |
|  - Material 3 Dark Navy/Purple UI + Khmer Unicode                     |
|  - Riverpod State Management + GoRouter                               |
|  - Storage Access Framework / Photo Picker (streaming, no OOM)        |
|  - Chunked Resumable Uploader (Dio) + Android Keystore Secure Storage |
|  - Media3 / video_player Preview + Local Project Cache                |
+-----------------------------------+-----------------------------------+
                                    |
                    HTTPS REST (Dio) + WebSocket (/ws/tasks/{id})
                                    |
+-----------------------------------v-----------------------------------+
|                      FASTAPI BACKEND (Python 3.11+)                   |
|  - REST API (/api/projects, /api/video, /api/transcription, ...)      |
|  - Optional JWT Auth + File Validation + Upload Size Limits           |
|  - Background Task Workers (non-blocking async + process pool)        |
|  - SQLAlchemy ORM (SQLite dev / PostgreSQL prod)                      |
+-----------------------------------+-----------------------------------+
                                    |
+-----------------------------------v-----------------------------------+
|                         AI & MEDIA ENGINE                             |
|  - FFmpeg: Audio extraction, thumbnailing, mixing, H.264/H.265 render |
|  - Faster-Whisper: Language detection + timestamped ASR (SRT)         |
|  - Speaker Diarization: pyannote.audio / acoustic clustering          |
|  - Voice Separation: Demucs (vocals vs BGM/SFX for Mode B)            |
|  - Translation & Movie Recap: LLM / NMT chunked chronological engine  |
|  - Khmer & Multilingual TTS: Edge-TTS (km-KH-PisethNeural,            |
|    km-KH-SreymomNeural), Azure Speech (SSML styles), Google Cloud TTS |
+-----------------------------------------------------------------------+
```

### Why Remote Backend + Optional Lightweight Local Mode?
Android devices cannot simultaneously run large Faster-Whisper models, speaker diarization, Demucs source separation, and neural TTS without thermal throttling or out-of-memory kills. Heavy AI workloads execute on the FastAPI worker tier, while the mobile app handles streaming file selection, chunked uploads, real-time WebSocket progress, subtitle editing, and playback/export.

## 2. Core Functional Modules

| Module | Mobile Feature | Backend / AI Responsibility |
| :--- | :--- | :--- |
| **Video Import** | Photo Picker / SAF, thumbnail, metadata, chunked upload with cancel/resume | Chunk assembly, FFprobe metadata, size/MIME validation |
| **AI Video Translator** | 14-step progress tracker, language/audio mode selection | Audio extract -> ASR -> Diarize -> Translate -> Dub -> Mix -> Render |
| **Multi-Speaker Dubbing** | Speaker list (`Speaker 1..N`), gender/voice/speed/pitch assignment, preview | Consistent speaker-to-voice mapping across all segments |
| **Emotion-Aware Voice** | Emotion selector & intensity (only shown when provider supports it) | Provider capability matrix; SSML/style parameters for supported TTS |
| **Khmer Natural TTS** | Dedicated Khmer male/female TTS studio, sentence/paragraph, WAV/MP3 | `km-KH-PisethNeural` (Male), `km-KH-SreymomNeural` (Female) via Edge-TTS / Azure |
| **Movie Recap AI** | Style picker (Short, Detailed, Cinematic, YouTube, TikTok, Episode) | Chunk-based scene/dialogue analysis preserving strict chronology |
| **Subtitle Editor** | Bilingual SRT/VTT/ASS/TXT editor, timing, speaker, search/replace, Khmer font | SRT/VTT/ASS/TXT parsing, validation, and burn-in/export |
| **Audio Modes** | Mode A (Mute original), Mode B (Keep BGM/SFX), Mode C (Mix original + dub) | FFmpeg ducking/mixing + Demucs vocal/accompaniment separation |
| **Video Export** | 480p/720p/1080p/4K, H.264/H.265, AAC, save to device/share | FFmpeg transcoding with progress callbacks |
| **Project Management** | Create/rename/delete, recent projects, history, resume failed tasks | SQLite/PostgreSQL persistence + local metadata sync |

## 3. TTS & Emotion Provider Capability Matrix

To ensure we never invent unsupported capabilities (Requirements §6 & §7):

| Provider | Khmer Voices | Speed Control | Pitch Control | Emotion / Speaking Style |
| :--- | :--- | :--- | :--- | :--- |
| **Edge TTS** (`edge-tts`) | `km-KH-PisethNeural` (Male), `km-KH-SreymomNeural` (Female) | Yes (`rate`) | Yes (`pitch`) | Limited/None for `km-KH` (neutral only; English/Chinese neural voices support styles via Azure) |
| **Azure AI Speech** | `km-KH-PisethNeural`, `km-KH-SreymomNeural` | Yes (SSML) | Yes (SSML) | Supported only on locales/voices that declare `StyleList` in the Azure Voices API |
| **Google Cloud TTS** | Supported via WaveNet/Standard where listed | Yes (`speaking_rate`) | Yes (`pitch`) | No discrete emotion tags |
| **Meta MMS-TTS (`facebook/mms-tts-khm`)** | Khmer local/offline fallback | Post-process via FFmpeg `atempo` | Post-process via FFmpeg | Neutral only |

The UI dynamically reads the selected provider's capability flags from the backend and **only exposes emotion controls when supported by the active provider and voice**.

## 4. API Contract Overview (FastAPI)

- **Projects**: `POST /api/projects`, `GET /api/projects`, `GET /api/projects/{id}`, `DELETE /api/projects/{id}`
- **Video**: `POST /api/video/upload` (chunked + single-part), `GET /api/video/{id}/metadata`
- **AI Tasks**:
  - `POST /api/transcription/start` & `GET /api/transcription/{id}/status`
  - `POST /api/translation/start` & `GET /api/translation/{id}/status`
  - `POST /api/dubbing/start` & `GET /api/dubbing/{id}/status`
  - `POST /api/recap/start` & `GET /api/recap/{id}/status`
  - `POST /api/render/start` & `GET /api/render/{id}/status`
- **Downloads & Realtime**: `GET /api/download/{id}`, `WS /ws/tasks/{task_id}`

## 5. Non-Functional Requirements

- **Memory Safety**: Never load large video files into mobile RAM; stream via `Stream<List<int>>` / `MultipartFile.fromFile` in chunks.
- **Security**: API keys and JWT tokens stored in Android Keystore via `flutter_secure_storage`. Backend validates MIME types, extensions, and max upload size.
- **Non-blocking Backend**: All AI & FFmpeg jobs run in background workers with task IDs, cancellation tokens, and retry support.
- **Android Targets**: Android 8.0+ (API 26+), ARM64 (`arm64-v8a`), APK & AAB builds.
