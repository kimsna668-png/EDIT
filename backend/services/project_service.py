from datetime import datetime, timezone
from typing import List, Optional
from uuid import uuid4

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from models.db_models import ProjectModel, TaskHistoryModel, VideoAssetModel
from schemas.api_schemas import ProjectCreate, ProjectResponse


def _to_response(model: ProjectModel) -> ProjectResponse:
    return ProjectResponse(
        id=model.id,
        title=model.title,
        project_type=model.project_type,
        status=model.status,
        source_language=model.source_language,
        target_language=model.target_language,
        video_id=model.video_id,
        created_at=model.created_at.isoformat(),
        updated_at=model.updated_at.isoformat(),
    )


class ProjectService:
    @staticmethod
    async def create(db: AsyncSession, payload: ProjectCreate) -> ProjectResponse:
        now = datetime.now(timezone.utc)
        row = ProjectModel(
            id=str(uuid4()),
            title=payload.title,
            project_type=payload.project_type,
            status="draft",
            source_language=payload.source_language,
            target_language=payload.target_language,
            created_at=now,
            updated_at=now,
        )
        db.add(row)
        await db.commit()
        await db.refresh(row)
        return _to_response(row)

    @staticmethod
    async def list_all(
        db: AsyncSession, limit: int = 50, offset: int = 0
    ) -> List[ProjectResponse]:
        stmt = (
            select(ProjectModel)
            .order_by(ProjectModel.updated_at.desc())
            .limit(limit)
            .offset(offset)
        )
        rows = (await db.execute(stmt)).scalars().all()
        return [_to_response(r) for r in rows]

    @staticmethod
    async def get(db: AsyncSession, project_id: str) -> Optional[ProjectResponse]:
        row = await db.get(ProjectModel, project_id)
        return _to_response(row) if row else None

    @staticmethod
    async def update_title(
        db: AsyncSession, project_id: str, title: str
    ) -> Optional[ProjectResponse]:
        row = await db.get(ProjectModel, project_id)
        if not row:
            return None
        row.title = title
        row.updated_at = datetime.now(timezone.utc)
        await db.commit()
        await db.refresh(row)
        return _to_response(row)

    @staticmethod
    async def delete(db: AsyncSession, project_id: str) -> bool:
        row = await db.get(ProjectModel, project_id)
        if not row:
            return False
        await db.delete(row)
        await db.commit()
        return True

    @staticmethod
    async def save_video_asset(
        db: AsyncSession,
        *,
        video_id: str,
        filename: str,
        storage_path: str,
        size_bytes: int,
        duration_seconds: float = 0.0,
        width: int = 0,
        height: int = 0,
        codec: str = "",
        thumbnail_path: Optional[str] = None,
    ) -> VideoAssetModel:
        asset = VideoAssetModel(
            id=video_id,
            filename=filename,
            storage_path=storage_path,
            size_bytes=size_bytes,
            duration_seconds=duration_seconds,
            width=width,
            height=height,
            codec=codec,
            thumbnail_path=thumbnail_path,
        )
        db.add(asset)
        await db.commit()
        await db.refresh(asset)
        return asset

    @staticmethod
    async def get_video_asset(
        db: AsyncSession, video_id: str
    ) -> Optional[VideoAssetModel]:
        return await db.get(VideoAssetModel, video_id)

    @staticmethod
    async def record_task(
        db: AsyncSession,
        *,
        task_id: str,
        project_id: str,
        task_type: str,
        status: str = "queued",
        stage: str = "Queued",
        payload_json: Optional[str] = None,
    ) -> None:
        project = await db.get(ProjectModel, project_id)
        if not project:
            return
        entry = TaskHistoryModel(
            task_id=task_id,
            project_id=project_id,
            task_type=task_type,
            status=status,
            stage=stage,
            payload_json=payload_json,
        )
        db.add(entry)
        await db.commit()

    @staticmethod
    async def list_history(
        db: AsyncSession, project_id: str
    ) -> List[TaskHistoryModel]:
        stmt = (
            select(TaskHistoryModel)
            .where(TaskHistoryModel.project_id == project_id)
            .order_by(TaskHistoryModel.created_at.desc())
        )
        return list((await db.execute(stmt)).scalars().all())
