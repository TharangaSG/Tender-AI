import logging
from pathlib import Path
from docling.document_converter import DocumentConverter

logger = logging.getLogger(__name__)

class PDFExtractor:
    def __init__(self):
        # Docling converter initializes AI models for parsing layouts and tables
        self.converter = DocumentConverter()

    def extract_to_markdown(self, file_path: str) -> str | None:
        """
        Uses Docling to convert a PDF into a highly structured Markdown document.
        This preserves tables and headings which is crucial for LLMs.
        """
        path = Path(file_path)
        if not path.exists():
            logger.error(f"File not found: {file_path}")
            return None
            
        logger.info(f"Extracting text from {file_path} using docling...")
        try:
            # Docling handles everything, preserving layout and tables perfectly
            result = self.converter.convert(file_path)
            markdown_text = result.document.export_to_markdown()
            return markdown_text
        except Exception as e:
            logger.error(f"Failed to extract text from {file_path}: {e}")
            return None
