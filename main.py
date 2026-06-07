import asyncio
import logging
import sys
from dotenv import load_dotenv
from tender_ai.db.database import init_db
from tender_ai.scrapers.promise import PromiseScraper
from tender_ai.scrapers.uda import UdaScraper

from tender_ai.db.models import DownloadedFile, TenderMetadata
from tender_ai.agents.extractor import PDFExtractor
from tender_ai.agents.classifier import TenderClassifier

# Load environment variables
load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s"
)
logger = logging.getLogger(__name__)

async def run_scrapers():
    promise_scraper = PromiseScraper()
    uda_scraper = UdaScraper()
    try:
        await asyncio.gather(
            promise_scraper.scrape(),
            uda_scraper.scrape()
        )
    finally:
        await promise_scraper.close()
        await uda_scraper.close()
        logger.info("Scraping complete.")

async def analyze_tenders():
    logger.info("Starting AI Analysis pipeline...")
    extractor = PDFExtractor()
    classifier = TenderClassifier()
    
    # Find all downloaded PDF files that haven't been extracted yet
    # We will just process the first 5 for testing
    unprocessed_files = await DownloadedFile.find(
        DownloadedFile.extracted_text == None,
        DownloadedFile.file_type == "bidding_doc"
    ).limit(5).to_list()
    
    if not unprocessed_files:
        logger.info("No new bidding documents to analyze.")
        return

    for file_doc in unprocessed_files:
        logger.info(f"Processing {file_doc.file_path}")
        
        # 1. Extract Markdown using Docling
        markdown_text = extractor.extract_to_markdown(file_doc.file_path)
        if not markdown_text:
            continue
            
        file_doc.extracted_text = markdown_text
        await file_doc.save()

        # Save markdown to a physical file for easy viewing
        import os
        from pathlib import Path
        import json
        
        base_name = Path(file_doc.file_path).stem
        processed_dir = Path("data/processed")
        processed_dir.mkdir(parents=True, exist_ok=True)
        
        md_path = processed_dir / f"{base_name}.md"
        with open(md_path, "w", encoding="utf-8") as f:
            f.write(markdown_text)
        logger.info(f"Saved extracted Markdown -> {md_path}")
        
        # 2. Get the related TenderMetadata
        tender = await TenderMetadata.find_one(
            TenderMetadata.source_site == file_doc.source_site,
            TenderMetadata.ref_no == file_doc.tender_ref_no
        )
        
        if tender and not tender.is_analyzed:
            # 3. Analyze with Langchain + Groq Llama3.3
            analysis_result = await classifier.analyze(markdown_text)
            if analysis_result:
                tender.is_analyzed = True
                tender.is_relevant = analysis_result.is_relevant
                tender.ai_summary = analysis_result.summary
                tender.extracted_entities = {
                    "key_items": analysis_result.key_items_required,
                    "eligibility": analysis_result.eligibility_criteria
                }
                await tender.save()
                
                # Save analysis JSON to physical file
                analysis_path = processed_dir / f"{base_name}_analysis.json"
                with open(analysis_path, "w", encoding="utf-8") as f:
                    json.dump(tender.extracted_entities | {"is_relevant": tender.is_relevant, "summary": tender.ai_summary}, f, indent=2)
                
                logger.info(f"Analysis saved for tender {tender.ref_no}: Relevant? {tender.is_relevant} -> {analysis_path}")

import argparse

async def main():
    parser = argparse.ArgumentParser(description="Tender AI Pipeline")
    parser.add_argument("--scrape-only", action="store_true", help="Only run the web scrapers")
    parser.add_argument("--analyze-only", action="store_true", help="Only run the AI analysis on downloaded PDFs")
    args = parser.parse_args()

    await init_db()
    
    if not args.analyze_only:
        # Step 1: Scrape
        await run_scrapers()
        
    if not args.scrape_only:
        # Step 2: Analyze using AI
        await analyze_tenders()
        
    logger.info("Pipeline finished.")

if __name__ == "__main__":
    if sys.platform == 'win32':
        asyncio.set_event_loop_policy(asyncio.WindowsSelectorEventLoopPolicy())
    asyncio.run(main())
