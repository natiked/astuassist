
import os
from urllib.parse import quote

import httpx
from dotenv import load_dotenv

load_dotenv()

SUPABASE_URL = os.getenv("SUPABASE_URL")
SUPABASE_SERVICE_ROLE_KEY = os.getenv("SUPABASE_SERVICE_ROLE_KEY")

BUCKET_NAME = "study-documents"


def get_storage_headers(content_type=None):
    if not SUPABASE_URL or not SUPABASE_SERVICE_ROLE_KEY:
        raise ValueError("Supabase Storage credentials are missing.")

    headers = {
        "apikey": SUPABASE_SERVICE_ROLE_KEY,
        "Authorization": f"Bearer {SUPABASE_SERVICE_ROLE_KEY}",
    }

    if content_type:
        headers["Content-Type"] = content_type

    return headers


def get_storage_url(storage_path):
    return (
        f"{SUPABASE_URL.rstrip('/')}"
        f"/storage/v1/object/{BUCKET_NAME}/"
        f"{quote(storage_path, safe='/')}"
    )


async def upload_pdf(file_bytes, storage_path):
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.post(
            get_storage_url(storage_path),
            content=file_bytes,
            headers=get_storage_headers("application/pdf"),
        )
        response.raise_for_status()

    return storage_path


async def delete_pdf(storage_path):
    async with httpx.AsyncClient(timeout=60) as client:
        response = await client.delete(
            get_storage_url(storage_path),
            headers=get_storage_headers(),
        )
        response.raise_for_status()
