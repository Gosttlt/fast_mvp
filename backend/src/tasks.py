import asyncio
from pathlib import Path
import aiofiles
import redis
from celery import Celery
import traceback  

from src.config import STORAGE_DIR, REDIS_URL
from src.database import async_session_maker
from src.models import Alert, StoredFile

celery_app = Celery("file_tasks", broker=REDIS_URL, backend=REDIS_URL)

def run_async(coro):
    try:
        loop = asyncio.get_event_loop()
    except RuntimeError:
        loop = asyncio.new_event_loop()
        asyncio.set_event_loop(loop)
    return loop.run_until_complete(coro)

def notify_frontend():
    stack = traceback.extract_stack()
    caller = stack[-2] if len(stack) >= 2 else None
    
    if caller:
        print(f"    File: {caller.filename}, Line: {caller.lineno}, Function: {caller.name}")
    
    r = redis.from_url(REDIS_URL)
    r.publish("file_updates", "refresh")
    r.xadd("file_updates_stream", {"refresh": "refresh"})

async def _scan_file_for_threats(file_id: str) -> None:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            return

        file_item.processing_status = "processing"
        reasons: list[str] = []
        extension = Path(file_item.original_name).suffix.lower()

        if extension in {".exe", ".bat", ".cmd", ".sh", ".js"}:
            reasons.append(f"suspicious extension {extension}")

        if file_item.size > 10 * 1024 * 1024:
            reasons.append("file is larger than 10 MB")

        if extension == ".pdf" and file_item.mime_type not in {"application/pdf", "application/octet-stream"}:
            reasons.append("pdf extension does not match mime type")

        file_item.scan_status = "suspicious" if reasons else "clean"
        file_item.scan_details = ", ".join(reasons) if reasons else "Угрозы не обнаружены"
        file_item.requires_attention = bool(reasons)
        await session.commit()
    
    extract_file_metadata.delay(file_id)

async def _extract_file_metadata(file_id: str) -> None:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            return

        stored_path = STORAGE_DIR / file_item.stored_name
        if not stored_path.exists():
            file_item.processing_status = "failed"
            file_item.scan_status = "failed"
            file_item.scan_details = "stored file not found during metadata extraction"
            await session.commit()
            send_file_alert.delay(file_id)
            return

        metadata = {
            "extension": Path(file_item.original_name).suffix.lower(),
            "size_bytes": file_item.size,
            "mime_type": file_item.mime_type,
        }

        if file_item.mime_type.startswith("text/"):
            async with aiofiles.open(stored_path, mode='r', encoding='utf-8', errors='ignore') as f:
                lines = 0
                chars = 0
                async for line in f:
                    lines += 1
                    chars += len(line)
                metadata["line_count"] = lines
                metadata["char_count"] = chars
        elif file_item.mime_type == "application/pdf":
            pages = 0
            async with aiofiles.open(stored_path, mode='rb') as f:
                while chunk := await f.read(64 * 1024):
                    pages += chunk.count(b"/Type /Page")
            metadata["approx_page_count"] = max(pages, 1)

        file_item.metadata_json = metadata
        file_item.processing_status = "processed"
        await session.commit()
    
    send_file_alert.delay(file_id)

async def _send_file_alert(file_id: str) -> None:
    async with async_session_maker() as session:
        file_item = await session.get(StoredFile, file_id)
        if not file_item:
            return

        if file_item.processing_status == "failed":
            alert = Alert(file_id=file_id, level="critical", message="File processing failed")
        elif file_item.requires_attention:
            alert = Alert(
                file_id=file_id,
                level="warning",
                message=f"File requires attention: {file_item.scan_details}",
            )
        else:
            alert = Alert(file_id=file_id, level="info", message="File processed successfully")

        session.add(alert)
        await session.commit()
    
    notify_frontend()

@celery_app.task
def scan_file_for_threats(file_id: str) -> None:
    print(f"=== Celery task: scan_file_for_threats({file_id}) ===")
    run_async(_scan_file_for_threats(file_id))

@celery_app.task
def extract_file_metadata(file_id: str) -> None:
    print(f"=== Celery task: extract_file_metadata({file_id}) ===")
    run_async(_extract_file_metadata(file_id))

@celery_app.task
def send_file_alert(file_id: str) -> None:
    print(f"=== Celery task: send_file_alert({file_id}) ===")
    run_async(_send_file_alert(file_id))