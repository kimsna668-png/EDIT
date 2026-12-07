import shutil
from pathlib import Path
from typing import Dict, List
from uuid import uuid4

from fastapi import APIRouter, Depends, File, HTTPException, Query, Request, UploadFile, status
from fastapi.responses import FileResponse
from pydantic import BaseModel, Field
from sqlalchemy.ext.asyncio import AsyncSession

from core.config import settings
from core.security import get_current_user
from core.validation import safe_storage_path, validate_upload_size, validate_video_filename
from database.session import get_db
from schemas.api_schemas import (
    DubbingStartRequest,
    ProjectCreate,
    ProjectResponse,
    RecapStartRequest,
    RenderStartRequest,
    TaskStatusResponse,
    TranscriptionStartRequest,
    TranslationStartRequest,
    VideoMetadataResponse,
)
from ai.asr_whisper import extract_audio_wav, transcribe_audio
from ai.diarizer import diarize_segments
from ai.dubbing_engine import generate_multi_speaker_dubbing
from ai.emotion_engine import PROVIDER_CAPABILITIES, detect_segment_emotion
from ai.movie_recap import build_movie_recap
from ai.translator import translate_segments
from ai.tts_khmer import KHMER_VOICES, synthesize_tts
from services.audio_processor import mix_audio_tracks, separate_bgm_sfx
from services.media_probe import generate_thumbnail, probe_video_metadata
from services.project_service import ProjectService
from services.subtitle_service import export_subtitles
from services.video_renderer import render_translated_video
from workers.task_manager import task_manager

router = APIRouter(prefix="/api", tags=["studio"])

_ARTIFACTS: Dict[str, Path] = {}


class ProjectRenameRequest(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)


@router.post("/projects", response_model=ProjectResponse, status_code=status.HTTP_201_CREATED)
async def create_project(
    payload: ProjectCreate,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> ProjectResponse:
    return await ProjectService.create(db, payload)


@router.get("/projects", response_model=List[ProjectResponse])
async def list_projects(
    limit: int = Query(default=50, ge=1, le=200),
    offset: int = Query(default=0, ge=0),
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> List[ProjectResponse]:
    return await ProjectService.list_all(db, limit=limit, offset=offset)


@router.get("/projects/{project_id}", response_model=ProjectResponse)
async def get_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> ProjectResponse:
    project = await ProjectService.get(db, project_id)
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


@router.patch("/projects/{project_id}", response_model=ProjectResponse)
async def rename_project(
    project_id: str,
    payload: ProjectRenameRequest,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> ProjectResponse:
    updated = await ProjectService.update_title(db, project_id, payload.title)
    if not updated:
        raise HTTPException(status_code=404, detail="Project not found")
    return updated


@router.get("/projects/{project_id}/history")
async def get_project_history(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user),
):
    rows = await ProjectService.list_history(db, project_id)
    return [
        {
            "task_id": r.task_id,
            "task_type": r.task_type,
            "status": r.status,
            "progress": r.progress,
            "stage": r.stage,
            "error_message": r.error_message,
            "created_at": r.created_at.isoformat(),
        }
        for r in rows
    ]


@router.delete("/projects/{project_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_project(
    project_id: str,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> None:
    deleted = await ProjectService.delete(db, project_id)
    if not deleted:
        raise HTTPException(status_code=404, detail="Project not found")


class ChunkUploadInitRequest(BaseModel):
    filename: str
    total_size_bytes: int
    total_chunks: int = Field(..., ge=1)


_UPLOAD_SESSIONS: Dict[str, Dict[str, object]] = {}


@router.post("/video/upload/init")
async def init_chunked_upload(
    payload: ChunkUploadInitRequest,
    _user: str = Depends(get_current_user),
):
    clean_name = validate_video_filename(payload.filename)
    validate_upload_size(payload.total_size_bytes)
    upload_id = str(uuid4())
    chunk_dir = settings.STORAGE_ROOT / "chunks" / upload_id
    chunk_dir.mkdir(parents=True, exist_ok=True)
    _UPLOAD_SESSIONS[upload_id] = {
        "filename": clean_name,
        "total_size_bytes": payload.total_size_bytes,
        "total_chunks": payload.total_chunks,
        "chunk_dir": chunk_dir,
    }
    return {"upload_id": upload_id, "chunk_dir": str(chunk_dir)}


@router.put("/video/upload/{upload_id}/chunk/{chunk_index}")
async def upload_video_chunk(
    upload_id: str,
    chunk_index: int,
    request: Request,
    _user: str = Depends(get_current_user),
):
    session = _UPLOAD_SESSIONS.get(upload_id)
    if not session:
        raise HTTPException(status_code=404, detail="Upload session not found")
    chunk_dir: Path = session["chunk_dir"]  # type: ignore[assignment]
    part_path = chunk_dir / f"{chunk_index:06d}.part"
    body = await request.body()
    part_path.write_bytes(body)
    return {"upload_id": upload_id, "chunk_index": chunk_index, "bytes": len(body)}


@router.get("/video/upload/{upload_id}/status")
async def get_chunked_upload_status(
    upload_id: str,
    _user: str = Depends(get_current_user),
):
    session = _UPLOAD_SESSIONS.get(upload_id)
    if not session:
        raise HTTPException(status_code=404, detail="Upload session not found")
    chunk_dir: Path = session["chunk_dir"]  # type: ignore[assignment]
    uploaded = sorted(
        int(p.stem) for p in chunk_dir.glob("*.part") if p.stem.isdigit()
    )
    return {
        "upload_id": upload_id,
        "total_chunks": session["total_chunks"],
        "uploaded_chunks": uploaded,
    }


@router.post("/video/upload/{upload_id}/complete", response_model=VideoMetadataResponse)
async def complete_chunked_upload(
    upload_id: str,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> VideoMetadataResponse:
    session = _UPLOAD_SESSIONS.pop(upload_id, None)
    if not session:
        raise HTTPException(status_code=404, detail="Upload session not found")
    chunk_dir: Path = session["chunk_dir"]  # type: ignore[assignment]
    clean_name: str = session["filename"]  # type: ignore[assignment]
    total_chunks: int = session["total_chunks"]  # type: ignore[assignment]

    video_id = str(uuid4())
    dest = safe_storage_path("uploads", f"{video_id}_{clean_name}")
    total_bytes = 0
    with dest.open("wb") as out:
        for idx in range(total_chunks):
            part = chunk_dir / f"{idx:06d}.part"
            if not part.exists():
                raise HTTPException(
                    status_code=400, detail=f"Missing chunk {idx} of {total_chunks}"
                )
            with part.open("rb") as inp:
                while buf := inp.read(1024 * 1024):
                    total_bytes += len(buf)
                    out.write(buf)
    shutil.rmtree(chunk_dir, ignore_errors=True)

    probe = await probe_video_metadata(dest)
    thumb_path = safe_storage_path("thumbnails", f"{video_id}.jpg")
    thumb = await generate_thumbnail(dest, thumb_path, timestamp_seconds=0.5)

    await ProjectService.save_video_asset(
        db,
        video_id=video_id,
        filename=clean_name,
        storage_path=str(dest),
        size_bytes=total_bytes,
        duration_seconds=probe["duration_seconds"],
        width=probe["width"],
        height=probe["height"],
        codec=probe["codec"],
        thumbnail_path=str(thumb) if thumb else None,
    )
    _ARTIFACTS[video_id] = dest
    return VideoMetadataResponse(
        video_id=video_id,
        filename=clean_name,
        size_bytes=total_bytes,
        duration_seconds=probe["duration_seconds"],
        width=probe["width"],
        height=probe["height"],
        codec=probe["codec"],
        thumbnail_url=f"/api/video/{video_id}/thumbnail" if thumb else None,
    )


@router.post("/video/upload", response_model=VideoMetadataResponse)
async def upload_video(
    file: UploadFile = File(...),
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> VideoMetadataResponse:
    clean_name = validate_video_filename(file.filename or "")
    video_id = str(uuid4())
    dest = safe_storage_path("uploads", f"{video_id}_{clean_name}")

    total_bytes = 0
    with dest.open("wb") as out:
        while chunk := await file.read(1024 * 1024):
            total_bytes += len(chunk)
            validate_upload_size(total_bytes)
            out.write(chunk)

    probe = await probe_video_metadata(dest)
    thumb_path = safe_storage_path("thumbnails", f"{video_id}.jpg")
    thumb = await generate_thumbnail(dest, thumb_path, timestamp_seconds=0.5)

    await ProjectService.save_video_asset(
        db,
        video_id=video_id,
        filename=clean_name,
        storage_path=str(dest),
        size_bytes=total_bytes,
        duration_seconds=probe["duration_seconds"],
        width=probe["width"],
        height=probe["height"],
        codec=probe["codec"],
        thumbnail_path=str(thumb) if thumb else None,
    )
    _ARTIFACTS[video_id] = dest
    return VideoMetadataResponse(
        video_id=video_id,
        filename=clean_name,
        size_bytes=total_bytes,
        duration_seconds=probe["duration_seconds"],
        width=probe["width"],
        height=probe["height"],
        codec=probe["codec"],
        thumbnail_url=f"/api/video/{video_id}/thumbnail" if thumb else None,
    )


@router.get("/video/{video_id}/thumbnail")
async def get_video_thumbnail(
    video_id: str,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> FileResponse:
    asset = await ProjectService.get_video_asset(db, video_id)
    if not asset or not asset.thumbnail_path or not Path(asset.thumbnail_path).exists():
        raise HTTPException(status_code=404, detail="Thumbnail not found")
    return FileResponse(path=asset.thumbnail_path, media_type="image/jpeg")


@router.get("/video/{video_id}/metadata", response_model=VideoMetadataResponse)
async def get_video_metadata(
    video_id: str,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> VideoMetadataResponse:
    asset = await ProjectService.get_video_asset(db, video_id)
    if not asset:
        raise HTTPException(status_code=404, detail="Video not found")
    return VideoMetadataResponse(
        video_id=asset.id,
        filename=asset.filename,
        size_bytes=asset.size_bytes,
        duration_seconds=asset.duration_seconds,
        width=asset.width,
        height=asset.height,
        codec=asset.codec,
        thumbnail_url=f"/api/video/{asset.id}/thumbnail" if asset.thumbnail_path else None,
    )


def _require_task(task_id: str) -> TaskStatusResponse:
    rec = task_manager.get(task_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskStatusResponse(**rec.to_dict())


@router.post("/transcription/start", response_model=TaskStatusResponse)
async def start_transcription(
    payload: TranscriptionStartRequest,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> TaskStatusResponse:
    asset = await ProjectService.get_video_asset(db, payload.video_id)
    video_path = Path(asset.storage_path) if asset else None

    async def _worker(task_id: str):
        if not video_path or not video_path.exists():
            raise RuntimeError(f"Video asset '{payload.video_id}' not found on disk")

        await task_manager.update_progress(
            task_id, progress=0.2, stage="Step 4: Extracting 16kHz audio"
        )
        wav_path = safe_storage_path("audio", f"{payload.project_id}_{payload.video_id}.wav")
        await extract_audio_wav(video_path, wav_path)

        await task_manager.update_progress(
            task_id, progress=0.55, stage="Step 5: Running Faster-Whisper ASR"
        )
        asr_result = await transcribe_audio(
            wav_path,
            language=payload.language,
            model_size=payload.model_size,
        )

        segments = asr_result["segments"]
        speakers = ["Speaker 1"]
        if payload.diarize and segments:
            await task_manager.update_progress(
                task_id, progress=0.75, stage="Step 7: Detecting multiple speakers"
            )
            diar = await diarize_segments(wav_path, segments)
            segments = diar["segments"]
            speakers = diar["speakers"]

        await task_manager.update_progress(
            task_id, progress=0.9, stage="Step 6: Generating original SRT"
        )
        srt_text = export_subtitles(segments, fmt="srt")
        srt_id = f"{payload.project_id}_orig_srt"
        srt_path = safe_storage_path("subtitles", f"{srt_id}.srt")
        srt_path.write_text(srt_text, encoding="utf-8")
        _ARTIFACTS[srt_id] = srt_path

        return {
            "project_id": payload.project_id,
            "video_id": payload.video_id,
            "detected_language": asr_result["detected_language"],
            "segments": segments,
            "speakers": speakers,
            "srt_artifact_id": srt_id,
        }

    rec = task_manager.submit(
        task_type="transcription",
        project_id=payload.project_id,
        worker_fn=_worker,
    )
    return TaskStatusResponse(**rec.to_dict())


@router.get("/transcription/{task_id}/status", response_model=TaskStatusResponse)
async def transcription_status(task_id: str, _user: str = Depends(get_current_user)) -> TaskStatusResponse:
    return _require_task(task_id)


@router.post("/translation/start", response_model=TaskStatusResponse)
async def start_translation(
    payload: TranslationStartRequest,
    _user: str = Depends(get_current_user),
) -> TaskStatusResponse:
    async def _worker(task_id: str):
        async def _progress(pct: float, stage: str):
            await task_manager.update_progress(task_id, progress=pct, stage=stage)

        translated = await translate_segments(
            payload.segments,
            source_language=payload.source_language,
            target_language=payload.target_language,
            api_key=payload.api_key,
            on_progress=_progress,
        )

        target_srt_id = f"{payload.project_id}_{payload.target_language}_srt"
        target_srt_path = safe_storage_path("subtitles", f"{target_srt_id}.srt")
        target_srt_path.write_text(
            export_subtitles(translated, fmt="srt", bilingual=False),
            encoding="utf-8",
        )
        _ARTIFACTS[target_srt_id] = target_srt_path

        bilingual_srt_id = f"{payload.project_id}_bilingual_srt"
        bilingual_srt_path = safe_storage_path("subtitles", f"{bilingual_srt_id}.srt")
        bilingual_srt_path.write_text(
            export_subtitles(translated, fmt="srt", bilingual=True),
            encoding="utf-8",
        )
        _ARTIFACTS[bilingual_srt_id] = bilingual_srt_path

        return {
            "project_id": payload.project_id,
            "target_language": payload.target_language,
            "segments": translated,
            "target_srt_artifact_id": target_srt_id,
            "bilingual_srt_artifact_id": bilingual_srt_id,
        }

    rec = task_manager.submit(
        task_type="translation",
        project_id=payload.project_id,
        worker_fn=_worker,
    )
    return TaskStatusResponse(**rec.to_dict())


@router.get("/translation/{task_id}/status", response_model=TaskStatusResponse)
async def translation_status(task_id: str, _user: str = Depends(get_current_user)) -> TaskStatusResponse:
    return _require_task(task_id)


class TtsPreviewRequest(BaseModel):
    text: str = Field(..., min_length=1, max_length=5000)
    voice: str = "km-KH-SreymomNeural"
    speed: float = 1.0
    pitch: float = 0.0
    output_format: str = "mp3"  # mp3 | wav


@router.get("/tts/voices")
async def list_tts_voices(_user: str = Depends(get_current_user)):
    return {"voices": KHMER_VOICES}


@router.get("/tts/capabilities")
async def get_tts_capabilities(_user: str = Depends(get_current_user)):
    return {"providers": PROVIDER_CAPABILITIES}


class EmotionDetectRequest(BaseModel):
    segments: List[dict]


@router.post("/emotion/detect")
async def detect_emotions(
    payload: EmotionDetectRequest,
    _user: str = Depends(get_current_user),
):
    out = []
    for seg in payload.segments:
        text = str(seg.get("text") or seg.get("translated_text") or "")
        res = detect_segment_emotion(text)
        out.append({**seg, "emotion": res["emotion"], "emotion_confidence": res["confidence"]})
    return {"segments": out}


@router.post("/tts/preview")
async def preview_tts(
    payload: TtsPreviewRequest,
    _user: str = Depends(get_current_user),
):
    fmt = payload.output_format.lower().strip()
    if fmt not in ("mp3", "wav"):
        raise HTTPException(status_code=400, detail="output_format must be 'mp3' or 'wav'")
    artifact_id = f"tts_{uuid4()}"
    out_path = safe_storage_path("audio", f"{artifact_id}.{fmt}")
    await synthesize_tts(
        text=payload.text,
        voice=payload.voice,
        speed=payload.speed,
        pitch=payload.pitch,
        output_path=out_path,
        output_format=fmt,
    )
    _ARTIFACTS[artifact_id] = out_path
    return {
        "artifact_id": artifact_id,
        "download_url": f"/api/download/{artifact_id}",
        "voice": payload.voice,
        "format": fmt,
    }


@router.post("/dubbing/start", response_model=TaskStatusResponse)
async def start_dubbing(
    payload: DubbingStartRequest,
    _user: str = Depends(get_current_user),
) -> TaskStatusResponse:
    async def _worker(task_id: str):
        async def _progress(pct: float, stage: str):
            await task_manager.update_progress(task_id, progress=pct, stage=stage)

        work_dir = settings.STORAGE_ROOT / "audio" / f"dub_{payload.project_id}"
        dub_id = f"{payload.project_id}_dub_wav"
        dub_wav = safe_storage_path("audio", f"{dub_id}.wav")

        result = await generate_multi_speaker_dubbing(
            project_id=payload.project_id,
            segments=payload.segments,
            speaker_voices=payload.speaker_voices,
            work_dir=work_dir,
            output_wav=dub_wav,
            on_progress=_progress,
        )
        _ARTIFACTS[dub_id] = dub_wav
        result["dub_artifact_id"] = dub_id
        return result

    rec = task_manager.submit(
        task_type="dubbing",
        project_id=payload.project_id,
        worker_fn=_worker,
    )
    return TaskStatusResponse(**rec.to_dict())


@router.get("/dubbing/{task_id}/status", response_model=TaskStatusResponse)
async def dubbing_status(task_id: str, _user: str = Depends(get_current_user)) -> TaskStatusResponse:
    return _require_task(task_id)


@router.post("/recap/start", response_model=TaskStatusResponse)
async def start_recap(
    payload: RecapStartRequest,
    _user: str = Depends(get_current_user),
) -> TaskStatusResponse:
    async def _worker(task_id: str):
        async def _progress(pct: float, stage: str):
            await task_manager.update_progress(task_id, progress=pct, stage=stage)

        recap_audio_id = f"{payload.project_id}_recap_wav"
        recap_wav = safe_storage_path("audio", f"{recap_audio_id}.wav")
        res = await build_movie_recap(
            project_id=payload.project_id,
            segments=payload.segments,
            style=payload.style,
            target_language=payload.target_language,
            api_key=payload.api_key,
            voice=payload.voice,
            narration_wav_path=recap_wav if payload.segments else None,
            on_progress=_progress,
        )
        if res.get("narration_audio_path"):
            _ARTIFACTS[recap_audio_id] = recap_wav
            res["narration_artifact_id"] = recap_audio_id
        return res

    rec = task_manager.submit(
        task_type="recap",
        project_id=payload.project_id,
        worker_fn=_worker,
    )
    return TaskStatusResponse(**rec.to_dict())


@router.get("/recap/{task_id}/status", response_model=TaskStatusResponse)
async def recap_status(task_id: str, _user: str = Depends(get_current_user)) -> TaskStatusResponse:
    return _require_task(task_id)


@router.post("/render/start", response_model=TaskStatusResponse)
async def start_render(
    payload: RenderStartRequest,
    db: AsyncSession = Depends(get_db),
    _user: str = Depends(get_current_user),
) -> TaskStatusResponse:
    asset = await ProjectService.get_video_asset(db, payload.video_id)
    video_path = Path(asset.storage_path) if asset else None

    async def _worker(task_id: str):
        if not video_path or not video_path.exists():
            raise RuntimeError(f"Video asset '{payload.video_id}' not found on disk")

        dub_wav = _ARTIFACTS.get(f"{payload.project_id}_dub_wav")
        orig_wav = safe_storage_path("audio", f"{payload.project_id}_{payload.video_id}.wav")
        mixed_wav: Optional[Path] = None

        if dub_wav and dub_wav.exists():
            await task_manager.update_progress(
                task_id, progress=0.35, stage="Step 12: Mixing audio tracks"
            )
            if not orig_wav.exists():
                await extract_audio_wav(video_path, orig_wav)

            bgm_wav: Optional[Path] = None
            if payload.audio_mode == "mode_b":
                bgm_wav = safe_storage_path("audio", f"{payload.project_id}_bgm.wav")
                await separate_bgm_sfx(
                    orig_wav,
                    bgm_wav,
                    settings.STORAGE_ROOT / "audio" / f"sep_{payload.project_id}",
                )

            mixed_wav = safe_storage_path("audio", f"{payload.project_id}_mixed.wav")
            await mix_audio_tracks(
                mode=payload.audio_mode,
                original_audio=orig_wav,
                dub_audio=dub_wav,
                bgm_audio=bgm_wav,
                output_wav=mixed_wav,
                original_volume=payload.original_volume,
                bgm_volume=payload.bgm_volume,
                dub_volume=payload.dub_volume,
            )

        await task_manager.update_progress(
            task_id, progress=0.65, stage="Step 13: Rendering final MP4"
        )
        out_id = f"{payload.project_id}_final_mp4"
        out_mp4 = safe_storage_path("outputs", f"{out_id}.mp4")
        await render_translated_video(
            video_path=video_path,
            audio_path=mixed_wav,
            output_mp4=out_mp4,
            quality=payload.quality,
            codec=payload.codec,
            is_cancelled=lambda: task_manager.is_cancelled(task_id),
        )
        _ARTIFACTS[out_id] = out_mp4
        return {
            "project_id": payload.project_id,
            "quality": payload.quality,
            "codec": payload.codec,
            "video_artifact_id": out_id,
            "download_url": f"/api/download/{out_id}",
        }

    rec = task_manager.submit(
        task_type="render",
        project_id=payload.project_id,
        worker_fn=_worker,
    )
    return TaskStatusResponse(**rec.to_dict())


@router.get("/render/{task_id}/status", response_model=TaskStatusResponse)
async def render_status(task_id: str, _user: str = Depends(get_current_user)) -> TaskStatusResponse:
    return _require_task(task_id)


@router.post("/tasks/{task_id}/cancel", response_model=TaskStatusResponse)
async def cancel_task(task_id: str, _user: str = Depends(get_current_user)) -> TaskStatusResponse:
    rec = await task_manager.cancel(task_id)
    if not rec:
        raise HTTPException(status_code=404, detail="Task not found")
    return TaskStatusResponse(**rec.to_dict())


@router.get("/download/{artifact_id}")
async def download_artifact(
    artifact_id: str,
    _user: str = Depends(get_current_user),
) -> FileResponse:
    path = _ARTIFACTS.get(artifact_id)
    if not path or not path.exists():
        raise HTTPException(status_code=404, detail="Artifact not found")
    return FileResponse(path=str(path), filename=path.name)
