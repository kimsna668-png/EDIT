from fastapi import APIRouter, WebSocket, WebSocketDisconnect

from workers.task_manager import task_manager

ws_router = APIRouter()


@ws_router.websocket("/ws/tasks/{task_id}")
async def task_progress_ws(websocket: WebSocket, task_id: str) -> None:
    await task_manager.subscribe(task_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        task_manager.unsubscribe(task_id, websocket)
