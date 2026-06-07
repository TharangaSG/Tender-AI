import asyncio
import logging
import re
from pathlib import Path
from urllib.parse import urlparse
import aiofiles
import httpx
from tender_ai.config import get_settings
from tender_ai.db.models import DownloadedFile

logger = logging.getLogger(__name__)

class BaseScraper:
    def __init__(self, source_site: str, max_concurrent: int = 10):
        self.settings = get_settings()
        self.source_site = source_site
        
        # Site specific download dir
        self.site_download_dir = self.settings.absolute_download_dir / self.source_site
        self.site_download_dir.mkdir(parents=True, exist_ok=True)
        
        self.client = httpx.AsyncClient(
            timeout=30.0,
            headers={
                "User-Agent": "TenderAI/0.2 (+https://example.com; procurement bot)",
                "Accept": "text/html,application/pdf,application/json,*/*;q=0.8",
            },
            follow_redirects=True
        )
        self.semaphore = asyncio.Semaphore(max_concurrent)
        self._downloaded_urls = set()

    async def close(self):
        await self.client.aclose()

    def guess_filename(self, url: str, content_type: str | None, suggested_name: str | None = None) -> str:
        path = urlparse(url).path
        name = Path(path).name
        if not name or name in ("index.html", "php"):
            name = suggested_name or "download"
        else:
            if suggested_name:
                name = f"{suggested_name}_{name}"
                
        # Add extension if missing
        if "." not in name:
            if content_type == "application/pdf" or "pdf" in url.lower():
                name += ".pdf"
            elif "json" in (content_type or ""):
                name += ".json"
            else:
                name += ".bin"
                
        # Sanitize filename
        name = re.sub(r'[^\w\-_\. ]', '_', name)
        if len(name) > 100:
            ext = Path(name).suffix
            name = name[:90] + ext
        return name

    async def download_file(self, url: str, tender_ref_no: str, tender_title: str, file_type: str, is_post: bool = False) -> DownloadedFile | None:
        async with self.semaphore:
            # Check DB if already downloaded
            existing = await DownloadedFile.find_one(
                DownloadedFile.original_url == url,
                DownloadedFile.tender_ref_no == tender_ref_no
            )
            if existing:
                return existing
                
            if url in self._downloaded_urls:
                return None
            self._downloaded_urls.add(url)
            
            try:
                if is_post:
                    resp = await self.client.post(url, data={"public": "1", "download_form": "Download"})
                else:
                    resp = await self.client.get(url)
                resp.raise_for_status()
            except Exception as e:
                logger.error(f"[{self.source_site}] Failed to download {url}: {e}")
                return None

            body = resp.content
            content_type = resp.headers.get("content-type", "").split(";")[0].strip()
            
            if body.startswith(b"%PDF"):
                content_type = "application/pdf"

            filename = self.guess_filename(url, content_type, f"{tender_ref_no}_{file_type}")
            local_path = self.site_download_dir / filename
            
            async with aiofiles.open(local_path, "wb") as f:
                await f.write(body)
                
            logger.info(f"[{self.source_site}] Saved {url} -> {local_path}")
            
            # Save to MongoDB via Beanie
            db_file = DownloadedFile(
                source_site=self.source_site,
                tender_ref_no=tender_ref_no,
                title=tender_title,
                file_path=str(local_path),
                file_type=file_type,
                original_url=url
            )
            await db_file.insert()
            return db_file

    async def scrape(self):
        raise NotImplementedError("Subclasses must implement scrape()")
