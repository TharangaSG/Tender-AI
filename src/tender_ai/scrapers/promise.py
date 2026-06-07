import asyncio
import json
import logging
import re
from urllib.parse import urljoin
from bs4 import BeautifulSoup
import aiofiles

from tender_ai.scrapers.base import BaseScraper
from tender_ai.db.models import TenderMetadata

logger = logging.getLogger(__name__)

class PromiseScraper(BaseScraper):
    def __init__(self):
        super().__init__(source_site="promise")

    async def scrape(self):
        logger.info("Scraping PROMISe...")
        api_url = "https://promise.lk/?p=JsonController&a=procurements&page=1&limit=50&q=&dt=0&dto=&dfrom=&state=2&type=e"
        
        async with self.semaphore:
            resp = await self.client.get(api_url)
            try:
                data = resp.json()
            except Exception as e:
                logger.error(f"Failed to parse PROMISe JSON: {e}")
                return

        items = data.get("items", [])
        tasks = []
        for item in items:
            item_id = item.get("id")
            if not item_id:
                continue
                
            closing_date_str = item.get("bid_closing_date_time")
            if self.settings.promise_max_closing_date and closing_date_str:
                if closing_date_str >= self.settings.promise_max_closing_date:
                    continue
                    
            tasks.append(self.process_promise_item(item))
            
        await asyncio.gather(*tasks)

    async def process_promise_item(self, item: dict):
        item_id = item.get("id")
        page_url = f"https://promise.lk/?p=public_cont&a=view_procurement_by_public&id={item_id}"
        ref_no = item.get("ref_no", "unknown_ref")
        title = item.get("proc_title", "")
        safe_prefix = re.sub(r'[^\w\-]', '_', f"{ref_no}_{title}")[:40]

        # Check DB to see if we already saved this tender
        existing_tender = await TenderMetadata.find_one(
            TenderMetadata.source_site == self.source_site,
            TenderMetadata.tender_id == str(item_id)
        )

        if not existing_tender:
            # Save raw json backup to disk just in case
            json_path = self.site_download_dir / f"{safe_prefix}_details.json"
            async with aiofiles.open(json_path, "w") as f:
                await f.write(json.dumps(item, indent=2))
            
            # Save to MongoDB
            existing_tender = TenderMetadata(
                source_site=self.source_site,
                tender_id=str(item_id),
                ref_no=ref_no,
                title=title,
                closing_date=item.get("bid_closing_date_time"),
                raw_json_data=item
            )
            await existing_tender.insert()
            logger.info(f"Saved PROMISe tender metadata -> DB for ID {item_id}")

        async with self.semaphore:
            try:
                resp = await self.client.get(page_url)
                resp.raise_for_status()
            except Exception as e:
                logger.error(f"Failed to load PROMISe page {page_url}: {e}")
                return

        if "text/html" not in resp.headers.get("Content-Type", ""):
            return

        soup = BeautifulSoup(resp.text, "lxml")
        
        download_tasks = []
        for form in soup.find_all("form", action=True):
            action = form.get("action", "")
            if "print_application" in action:
                full_url = urljoin(page_url, action)
                download_tasks.append(
                    self.download_file(full_url, tender_ref_no=ref_no, tender_title=title, file_type="bidding_doc", is_post=True)
                )

        for anchor in soup.find_all("a", href=True):
            href = urljoin(page_url, anchor["href"])
            href_lower = href.lower()
            if href_lower.endswith((".pdf", ".doc", ".docx")) or "download_doc" in href_lower:
                download_tasks.append(
                    self.download_file(href, tender_ref_no=ref_no, tender_title=title, file_type="attachment", is_post=False)
                )
                
        if download_tasks:
            await asyncio.gather(*download_tasks)
