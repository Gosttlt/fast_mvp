from fastapi import APIRouter, File, Form, UploadFile, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse
from starlette import status
import uuid
from datetime import datetime
import asyncio  # Добавлен asyncio

from src.schemas import AlertItem, FileItem, FileUpdate
import redis.asyncio as aioredis
from src.services.file_service import (
    create_file, delete_file, get_file, 
    list_alerts, list_files, update_file
)
from src.config import STORAGE_DIR, REDIS_URL
from src.tasks import scan_file_for_threats

router = APIRouter()

@router.get("/files", response_model=list[FileItem])
async def list_files_view():
    return await list_files()


@router.get("/alerts", response_model=list[AlertItem])
async def list_alerts_view():
    return await list_alerts()


@router.post("/files", response_model=FileItem, status_code=201)
async def create_file_view( title: str = Form(...), file: UploadFile = File(...) ):
    file_item = await create_file(title=title, upload_file=file)
    scan_file_for_threats.delay(file_item.id)
    return file_item


@router.get("/files/{file_id}", response_model=FileItem)
async def get_file_view(file_id: str):
    return await get_file(file_id)


@router.patch("/files/{file_id}", response_model=FileItem)
async def update_file_view(
    file_id: str,
    payload: FileUpdate,
):
    return await update_file(file_id=file_id, title=payload.title)


@router.get("/files/{file_id}/download")
async def download_file(file_id: str):
    file_item = await get_file(file_id)
    stored_path = STORAGE_DIR / file_item.stored_name
    if not stored_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found")
    return FileResponse(
        path=stored_path,
        media_type=file_item.mime_type,
        filename=file_item.original_name,
    )


@router.delete("/files/{file_id}", status_code=204)
async def delete_file_view(file_id: str):
    await delete_file(file_id)


@router.websocket("/ws")
async def websocket_endpoint(websocket: WebSocket):
    await websocket.accept()
    r = aioredis.from_url(REDIS_URL)
    
    # Уникальный ID для этого клиента
    import uuid
    client_id = str(uuid.uuid4())
    stream_key = "file_updates_stream"
    
    try:
        last_id = "0"
        while True:
            # Читаем новые сообщения из стрима
            messages = await r.xread(
                {stream_key: last_id}, 
                count=1, 
                block=100
            )
            
            if messages:
                for stream_name, stream_messages in messages:
                    for message_id, fields in stream_messages:
                        if b'refresh' in fields:
                            data = fields[b'refresh'].decode('utf-8')
                            await websocket.send_text(data)
                            last_id = message_id
            
            await asyncio.sleep(0.05)
    except WebSocketDisconnect:
        pass