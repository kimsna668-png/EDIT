# KIKSMA AI Video Studio — Production Deployment Guide

## 1. Docker Compose Deployment (FastAPI + PostgreSQL + FFmpeg)

```bash
cd deployment
export POSTGRES_PASSWORD="your_strong_pg_password"
export JWT_SECRET_KEY="$(openssl rand -hex 32)"
export AUTH_ENABLED="true"
docker compose up -d --build
```

Verify health:
```bash
curl http://localhost:8000/health
```

## 2. Reverse Proxy (Nginx / Caddy) for HTTPS & WebSockets

Ensure `Upgrade` and `Connection` headers are forwarded for `/ws/tasks/{task_id}` and `client_max_body_size` is at least `50M` (for chunked uploads):

```nginx
location / {
    proxy_pass http://127.0.0.1:8000;
    proxy_http_version 1.1;
    proxy_set_header Upgrade $http_upgrade;
    proxy_set_header Connection "upgrade";
    proxy_set_header Host $host;
    client_max_body_size 50M;
}
```

## 3. GPU Acceleration (Optional)
- For CUDA-accelerated Faster-Whisper and Demucs, use an NVIDIA CUDA base image (`nvidia/cuda:12.4.1-runtime-ubuntu22.04`) and pass `--gpus all` in Docker Compose.
- Set `HF_TOKEN` to enable `pyannote/speaker-diarization-3.1`.

## 4. Mobile App Configuration
- In the Android app **Settings** screen, set **FastAPI Backend URL** to your HTTPS domain (e.g. `https://api.kiksma.example.com`) and store your API/AI keys in Android Keystore.
