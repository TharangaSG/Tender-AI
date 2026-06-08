import logging
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from pydantic import BaseModel
from typing import List, Optional

from tender_ai.db.database import init_db
from tender_ai.db.models import TenderMetadata, DownloadedFile
from tender_ai.config import get_settings
from tender_ai.generators.pdf_builder import PDFBuilder
from pathlib import Path

logger = logging.getLogger(__name__)

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Setup MongoDB on startup
    await init_db()
    yield

app = FastAPI(
    title="Tender AI API", 
    description="API to serve scraped and analyzed procurement data",
    lifespan=lifespan
)

from fastapi.responses import RedirectResponse

@app.get("/", include_in_schema=False)
async def root():
    return RedirectResponse(url="/docs")

class TenderResponse(BaseModel):
    id: str
    source_site: str
    ref_no: Optional[str]
    title: str
    closing_date: Optional[str]
    is_analyzed: bool
    is_relevant: Optional[bool]
    ai_summary: Optional[str]
    extracted_entities: dict

@app.get("/api/tenders", response_model=List[TenderResponse])
async def get_tenders(relevant_only: bool = False, limit: int = 50):
    query = {}
    if relevant_only:
        query["is_relevant"] = True
        
    tenders = await TenderMetadata.find(query).limit(limit).to_list()
    
    # Map Beanie document to Pydantic Response model
    return [
        TenderResponse(
            id=str(t.id),
            source_site=t.source_site,
            ref_no=t.ref_no,
            title=t.title,
            closing_date=t.closing_date,
            is_analyzed=t.is_analyzed,
            is_relevant=t.is_relevant,
            ai_summary=t.ai_summary,
            extracted_entities=t.extracted_entities
        ) for t in tenders
    ]

@app.get("/api/tenders/{tender_id}/summary_pdf")
async def get_summary_pdf(tender_id: str):
    """Generates (if not exists) and returns the AI summary PDF for a tender."""
    tender = await TenderMetadata.get(tender_id)
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")
        
    if not tender.is_analyzed or not tender.is_relevant:
        raise HTTPException(status_code=400, detail="Cannot generate PDF: Tender is either unanalyzed or irrelevant")

    settings = get_settings()
    pdf_dir = settings.base_dir / "data" / "generated_pdfs"
    builder = PDFBuilder(output_dir=pdf_dir)
    
    # Check if we already generated it
    expected_path = pdf_dir / f"{tender.ref_no}_summary.pdf"
    if not expected_path.exists():
        generated_path = builder.generate_summary(tender)
        if not generated_path:
            raise HTTPException(status_code=500, detail="Failed to generate PDF")
            
    return FileResponse(
        path=expected_path, 
        media_type="application/pdf", 
        filename=f"AI_Summary_{tender.ref_no}.pdf"
    )

@app.get("/api/tenders/{tender_id}/raw_documents")
async def get_raw_documents(tender_id: str):
    """Returns metadata about the physical raw downloaded PDFs for a tender."""
    tender = await TenderMetadata.get(tender_id)
    if not tender:
        raise HTTPException(status_code=404, detail="Tender not found")
        
    files = await DownloadedFile.find(
        DownloadedFile.tender_ref_no == tender.ref_no,
        DownloadedFile.source_site == tender.source_site
    ).to_list()
    
    return [
        {
            "file_type": f.file_type,
            "original_url": f.original_url,
            "local_path": f.file_path,
            "downloaded_at": f.downloaded_at
        } for f in files
    ]
