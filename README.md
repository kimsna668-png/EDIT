# KIKSMA AI VIDEO STUDIO MOBILE

Production-ready Android mobile application and FastAPI AI backend for **AI Video Translation**, **Movie Recap AI**, **Multi-Speaker AI Dubbing**, **Emotion-Aware Voice**, **Khmer Natural TTS**, and **Subtitle Editing & Export**.

## Monorepo Structure

```text
kiksma_ai_video_studio_mobile/
├── mobile/                 # Flutter Android app (Material 3, Riverpod, GoRouter, Dio, Media3)
│   ├── lib/
│   │   ├── core/           # Theme, constants, secure storage, error handling, localization
│   │   ├── models/         # Domain models (Project, SubtitleSegment, SpeakerVoice, TaskStatus)
│   │   ├── providers/      # Riverpod providers & state notifiers
│   │   ├── services/       # Dio API client, WebSocket client, chunked uploader, local cache
│   │   ├── repositories/   # Project, Video, AI Pipeline, and Settings repositories
│   │   ├── features/       # Home, Translator, Recap, Subtitles, Voice Studio, Projects, Settings
│   │   ├── widgets/        # Shared UI components (gradient cards, progress steppers, players)
│   │   └── routing/        # GoRouter navigation & bottom nav shell
│   └── android/            # Android 8.0+ (API 26+) Gradle, permissions, Keystore, Media3 config
├── backend/                # Python 3.11+ FastAPI backend & AI orchestration
│   ├── api/                # REST endpoints & WebSocket progress router
│   ├── core/               # Config, JWT auth, file validation, logging
│   ├── models/             # SQLAlchemy ORM models (SQLite dev / PostgreSQL prod)
│   ├── schemas/            # Pydantic v2 request/response schemas
│   ├── services/           # Project, storage, FFmpeg, and pipeline orchestration services
│   ├── ai/                 # Faster-Whisper, diarization, translation, Khmer TTS, separation, recap
│   ├── workers/            # Async background task queue & cancellation registry
│   ├── database/           # Engine, session management, migrations
│   ├── storage/            # Chunked upload staging, temporary files, rendered outputs
│   └── tests/              # Pytest unit & integration tests
├── deployment/             # Dockerfile, docker-compose.yml, deployment guide
├── docs/                   # Architecture, API, Install, and APK Build documentation
└── README.md
```

## Documentation

- [System Architecture](docs/ARCHITECTURE.md)
- API Reference (`docs/API.md` — generated in Phase 4)
- Installation Guide (`docs/INSTALL.md` — generated in Phase 4/18)
- APK Build Guide (`docs/BUILD_APK.md` — generated in Phase 17)

## Development Phases

This project is built incrementally across 18 phases:

1. **Requirements and Architecture** (Current)
2. **Flutter Project Setup**
3. **Professional Mobile UI**
4. **FastAPI Backend**
5. **Database and Project Management**
6. **Video Import and Upload**
7. **Speech-to-Text and SRT**
8. **Translation Engine**
9. **Speaker Diarization**
10. **Khmer TTS**
11. **Multi-Speaker Dubbing**
12. **Emotion-aware Voice**
13. **Audio Processing**
14. **Movie Recap AI**
15. **Video Rendering and Export**
16. **Integration Testing**
17. **Android APK Build**
18. **Release and Deployment**
