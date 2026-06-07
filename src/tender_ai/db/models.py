from datetime import datetime
from typing import Optional, List
from beanie import Document
from pydantic import Field

class DownloadedFile(Document):
    source_site: str
    tender_ref_no: str
    title: str
    file_path: str
    file_type: str  # e.g., 'bidding_doc', 'attachment'
    original_url: str
    downloaded_at: datetime = Field(default_factory=datetime.utcnow)
    extracted_text: Optional[str] = None

    class Settings:
        name = "downloaded_files"
        indexes = [
            "source_site",
            "tender_ref_no",
        ]

class TenderMetadata(Document):
    source_site: str
    tender_id: str
    ref_no: Optional[str] = None
    title: str
    closing_date: Optional[str] = None
    raw_json_data: dict = Field(default_factory=dict)
    scraped_at: datetime = Field(default_factory=datetime.utcnow)
    
    # Flags for AI analysis
    is_analyzed: bool = False
    is_relevant: Optional[bool] = None
    ai_summary: Optional[str] = None
    extracted_entities: dict = Field(default_factory=dict)

    class Settings:
        name = "tenders"
        indexes = [
            "source_site",
            "tender_id",
            "ref_no",
            "is_analyzed"
        ]
