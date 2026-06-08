import logging
from pathlib import Path
from weasyprint import HTML, CSS
from tender_ai.db.models import TenderMetadata

logger = logging.getLogger(__name__)

class PDFBuilder:
    def __init__(self, output_dir: Path):
        self.output_dir = output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)
        
        # Define a professional, modern CSS style for the generated PDF
        self.css_styles = """
        @page {
            size: A4;
            margin: 2cm;
            @top-right {
                content: "Tender AI Business Intelligence";
                font-family: Arial, sans-serif;
                font-size: 9pt;
                color: #666;
            }
            @bottom-center {
                content: "Page " counter(page) " of " counter(pages);
                font-family: Arial, sans-serif;
                font-size: 9pt;
                color: #666;
            }
        }
        body {
            font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
            color: #333;
            line-height: 1.6;
        }
        h1 {
            color: #1a5276;
            border-bottom: 2px solid #1a5276;
            padding-bottom: 10px;
        }
        h2 {
            color: #2980b9;
            margin-top: 30px;
        }
        .meta-table {
            width: 100%;
            border-collapse: collapse;
            margin-bottom: 30px;
        }
        .meta-table th, .meta-table td {
            text-align: left;
            padding: 12px;
            border-bottom: 1px solid #ddd;
        }
        .meta-table th {
            background-color: #f8f9fa;
            width: 30%;
        }
        .tag {
            display: inline-block;
            background: #e1f5fe;
            color: #0277bd;
            padding: 4px 8px;
            border-radius: 4px;
            font-size: 12px;
            margin-right: 5px;
            margin-bottom: 5px;
        }
        .summary-box {
            background-color: #f1f8e9;
            border-left: 5px solid #7cb342;
            padding: 15px;
            margin-bottom: 30px;
        }
        """

    def generate_summary(self, tender: TenderMetadata) -> str | None:
        if not tender.is_analyzed or not tender.is_relevant:
            logger.warning(f"Will not generate PDF for non-relevant or un-analyzed tender: {tender.ref_no}")
            return None
            
        file_name = f"{tender.ref_no}_summary.pdf"
        output_path = self.output_dir / file_name
        
        items_html = ""
        items = tender.extracted_entities.get("key_items", [])
        for item in items:
            items_html += f"<span class='tag'>{item}</span>"
            
        eligibility = tender.extracted_entities.get("eligibility", "Not specified")
            
        html_content = f"""
        <!DOCTYPE html>
        <html>
        <head>
            <title>Tender Summary: {tender.ref_no}</title>
        </head>
        <body>
            <h1>Business Opportunity: {tender.ref_no}</h1>
            
            <div class="summary-box">
                <strong>AI Executive Summary:</strong><br/>
                {tender.ai_summary}
            </div>
            
            <h2>Tender Metadata</h2>
            <table class="meta-table">
                <tr><th>Source Site</th><td>{tender.source_site.upper()}</td></tr>
                <tr><th>Original Title</th><td>{tender.title}</td></tr>
                <tr><th>Closing Date</th><td>{tender.closing_date or 'Unknown'}</td></tr>
                <tr><th>Scraped At</th><td>{tender.scraped_at.strftime('%Y-%m-%d %H:%M')}</td></tr>
            </table>

            <h2>Key Items / Scope of Work</h2>
            <div>{items_html if items_html else 'None identified'}</div>

            <h2>Eligibility & Strict Criteria</h2>
            <p>{eligibility}</p>
        </body>
        </html>
        """
        
        try:
            HTML(string=html_content).write_pdf(
                target=str(output_path),
                stylesheets=[CSS(string=self.css_styles)]
            )
            logger.info(f"Generated summary PDF: {output_path}")
            return str(output_path)
        except Exception as e:
            logger.error(f"Failed to generate PDF for {tender.ref_no}: {e}")
            return None
