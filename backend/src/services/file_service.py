import mimetypes
from pathlib import Path
from uuid import uuid4
import aiofiles 

from src.database import async_session_maker
from src.config import STORAGE_DIR

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import select

from src.models import Alert, StoredFile

BASE_DIR = Path(__file__).resolve().parent.parent

STORAGE_DIR.mkdir(parents=True, exist_ok=True)




async def list_files() -> list[StoredFile]:
    async with async_session_maker() as session:
        result = await session.execute(select(StoredFile).order_by(StoredFile.created_at.desc()))
        return list(result.scalars().all())

async def list_alerts() -> list[Alert]:
    async with async_session_maker() as session:
        result = await session.execute(select(Alert).order_by(Alert.created_at.desc()))
        return list(result.scalars().all())

async def get_file(file_id: str) -> StoredFile:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
        return file_item

async def create_file(title: str, upload_file: UploadFile) -> StoredFile:
    file_id = str(uuid4())
    suffix = Path(upload_file.filename or "").suffix
    stored_name = f"{file_id}{suffix}"
    stored_path = STORAGE_DIR / stored_name

    size = 0
    try:
        async with aiofiles.open(stored_path, 'wb') as out_file:
            while chunk := await upload_file.read(1024 * 1024): 
                size += len(chunk)
                await out_file.write(chunk)
    except Exception as e:
        if stored_path.exists():
            stored_path.unlink()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR, 
            detail=f"Could not save file: {str(e)}"
        )

    if size == 0:
        if stored_path.exists():
            stored_path.unlink()
        raise HTTPException(status_code=400, detail="File is empty")

    async with async_session_maker() as session:
        try:
            file_item = StoredFile(
                id=file_id,
                title=title,
                original_name=upload_file.filename or stored_name,
                stored_name=stored_name,
                mime_type=upload_file.content_type or mimetypes.guess_type(stored_name)[0] or "application/octet-stream",
                size=size,
                processing_status="uploaded",
            )
            session.add(file_item)
            await session.commit()
            await session.refresh(file_item)
            return file_item
        except Exception as e:
            await session.rollback() 
            if stored_path.exists():
                stored_path.unlink() 
            raise HTTPException(status_code=500, detail=f"Database Error: {str(e)}")

async def update_file(file_id: str, title: str) -> StoredFile:
    async with async_session_maker() as session:
        try:
            file_item = await session.get(StoredFile, file_id)
            if not file_item:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
            file_item.title = title
            await session.commit()
            await session.refresh(file_item)
            return file_item
        except Exception as e:
            await session.rollback()
            if isinstance(e, HTTPException): raise
            raise HTTPException(status_code=500, detail=str(e))

async def delete_file(file_id: str) -> None:
    async with async_session_maker() as session:
        try:
            file_item = await session.get(StoredFile, file_id)
            if not file_item:
                raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="File not found")
            
            stored_path = STORAGE_DIR / file_item.stored_name
            if stored_path.exists():
                stored_path.unlink()
                
            await session.delete(file_item)
            await session.commit()
        except Exception as e:
            await session.rollback()
            if isinstance(e, HTTPException): raise
            raise HTTPException(status_code=500, detail=str(e))

async def get_file_path(file_id: str) -> tuple[StoredFile, Path]:
    file_item = await get_file(file_id)
    stored_path = STORAGE_DIR / file_item.stored_name
    if not stored_path.exists():
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Stored file not found")
    return file_item, stored_path

async def create_alert(file_id: str, level: str, message: str) -> Alert:
    async with async_session_maker() as session:
        try:
            alert = Alert(file_id=file_id, level=level, message=message)
            session.add(alert)
            await session.commit()
            await session.refresh(alert)
            return alert
        except Exception as e:
            await session.rollback() 
            print(f"Error creating alert for file {file_id}: {e}")
            raise
