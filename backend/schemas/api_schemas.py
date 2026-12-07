from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class ProjectCreate(BaseModel):
    title: str = Field(..., min_length=1, max_length=200)
    project_type: str = Field(default="translation")  # translation | recap | tts
    source_language: str = Field(default="auto")
    target_language: str = Field(default="km")


class ProjectResponse(BaseModel):
    id: str
    title: str
    project_type: str
    status: str
    source_language: str
    target_language: str
    video_id: Optional[str] = None
    created_at: str
    updated_at: str


class VideoMetadataResponse(BaseModel):
    video_id: str
    filename: str
    size_bytes: int
    duration_seconds: float = 0.0
    width: int = 0
    height: int = 0
    codec: str = ""
    thumbnail_url: Optional[str] = None


class TranscriptionStartRequest(BaseModel):
    project_id: str
    video_id: str
    language: str = "auto"
    model_size: str = "base"
    diarize: bool = True


class TranslationStartRequest(BaseModel):
    project_id: str
    source_language: str = "auto"
    target_language: str = "km"
    api_key: Optional[str] = None
    segments: List[Dict[str, Any]] = Field(default_factory=list)


class DubbingStartRequest(BaseModel):
    project_id: str
    tts_provider: str = "edge_tts"
    target_language: str = "km"
    speaker_voices: Dict[str, Dict[str, Any]] = Field(default_factory=dict)
    segments: List[Dict[str, Any]] = Field(default_factory=list)


class RecapStartRequest(BaseModel):
    project_id: str
    video_id: str
    style: str = "YouTube Movie Recap"
    target_language: str = "km"
    preserve_chronology: bool = True
    api_key: Optional[str] = None
    voice: str = "km-KH-SreymomNeural"
    segments: List[Dict[str, Any]] = Field(default_factory=list)


class RenderStartRequest(BaseModel):
    project_id: str
    video_id: str
    audio_mode: str = "mode_b"  # mode_a | mode_b | mode_c
    quality: str = "1080p"  # 480p | 720p | 1080p | 4k
    codec: str = "h264"  # h264 | h265
    original_volume: float = 0.0
    bgm_volume: float = 0.85
    dub_volume: float = 1.0


class TaskStatusResponse(BaseModel):
    task_id: str
    task_type: str
    project_id: str
    status: str
    progress: float
    stage: str
    result: Optional[Dict[str, Any]] = None
    error: Optional[str] = None
    retries: int = 0
    created_at: str
    updated_at: str
