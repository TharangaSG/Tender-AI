import asyncio
import logging
from urllib.parse import urljoin
from bs4 import BeautifulSoup
from tender_ai.scrapers.base import BaseScraper
from tender_ai.db.models import TenderMetadata
import uuid

logger = logging.getLogger(__name__)

class UdaScraper(BaseScraper):
    def __init__(self):
        super().__init__(source_site="uda")

    async def scrape(self):
        logger.info("Scraping UDA...")
        urls = self.settings.uda_start_urls
        tasks = [self.process_uda_page(url) for url in urls]
        await asyncio.gather(*tasks)

    async def process_uda_page(self, page_url: str):
        async with self.semaphore:
            try:
                resp = await self.client.get(page_url)
                resp.raise_for_status()
            except Exception as e:
                logger.error(f"Failed to load UDA page {page_url}: {e}")
                return
                
        soup = BeautifulSoup(resp.text, "lxml")
        
        # Create a generic tender metadata entry for the page if it doesn't exist
        # UDA page structure is simpler, so we might just treat the whole page as a single source for now
        page_id = str(uuid.uuid5(uuid.NAMESPACE_URL, page_url))
        
        existing_tender = await TenderMetadata.find_one(
            TenderMetadata.source_site == self.source_site,
            TenderMetadata.tender_id == page_id
        )
        
        if not existing_tender:
            existing_tender = TenderMetadata(
                source_site=self.source_site,
                tender_id=page_id,
                ref_no="UDA-GENERAL",
                title=f"UDA Procurements - {page_url}",
            )
            await existing_tender.insert()
            
        download_tasks = []
        for anchor in soup.find_all("a", href=True):
            href = urljoin(page_url, anchor["href"])
            if href.lower().endswith((".pdf", ".doc", ".docx")):
                download_tasks.append(
                    self.download_file(
                        url=href, 
                        tender_ref_no=existing_tender.ref_no, 
                        tender_title="UDA Document", 
                        file_type="uda_doc", 
                        is_post=False
                    )
                )
                
        if download_tasks:
            await asyncio.gather(*download_tasks)
