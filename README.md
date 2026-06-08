# Tender AI 🚀

A comprehensive platform for scraping, analyzing, and managing procurement documents. 

Tender AI automates the tedious process of discovering and evaluating procurement bids. It scrapes tenders from various sources, processes the associated documentation, and leverages Large Language Models (LLMs) to determine if a tender aligns with your specific business capabilities. It also extracts key requirements and generates concise summary PDFs.

## 🌟 Key Features

- **Automated Web Scraping:** Scrapes procurement portals to discover new tenders and download associated documents (e.g., PDFs).
- **AI-Powered Classification:** Uses LLMs (via LangChain & Groq) to analyze tender documents and determine relevance based on customizable business criteria.
- **Smart Entity Extraction:** Automatically extracts key requested items, strict eligibility criteria, and produces brief semantic summaries.
- **Advanced Document Processing:** Uses `docling` to accurately parse complex PDF tender documents into markdown for effective LLM analysis.
- **PDF Report Generation:** Automatically generates a beautifully formatted "AI Summary" PDF for relevant tenders using WeasyPrint.
- **RESTful API:** Provides a FastAPI-based backend to search analyzed tenders, access raw documents, and download generated summaries.
- **Robust Storage:** Stores metadata and extracted information in MongoDB using the Beanie ODM.

## 🛠️ Technology Stack

- **Language:** Python 3.12+
- **API Framework:** FastAPI
- **Database:** MongoDB (Motor, Beanie)
- **AI & LLMs:** LangChain, LangChain-Groq, PyTorch
- **Document Processing:** Docling, BeautifulSoup4, lxml
- **PDF Generation:** WeasyPrint

## 📁 Project Structure

```text
tender_ai/
├── src/tender_ai/
│   ├── agents/         # LLM logic and LangChain classifiers (e.g., Groq integration)
│   ├── api/            # FastAPI endpoints and route definitions
│   ├── db/             # MongoDB database configuration and Beanie models
│   ├── generators/     # AI Summary PDF generation (WeasyPrint)
│   ├── models/         # Shared Pydantic data models
│   ├── scrapers/       # Site-specific web scrapers
│   └── config.py       # Pydantic settings and environment management
├── pyproject.toml      # Project metadata and dependencies
└── README.md
```

## 🚀 Setup & Installation

### Prerequisites

- **Python:** Version 3.12 or higher
- **Database:** A running MongoDB instance
- **Package Manager:** `uv` is recommended (configured in `pyproject.toml`)

### Installation

1. **Clone the repository:**
   ```bash
   git clone <repository-url>
   cd "Tender AI new"
   ```

2. **Install dependencies:**
   ```bash
   uv pip install -e .
   ```

### Environment Variables

You will need to set up required environment variables. Create a `.env` file in the root directory:

```env
MONGODB_URI=mongodb://localhost:27017/tender_ai
GROQ_API_KEY=your_groq_api_key_here

# Optional: LangSmith Tracing
LANGCHAIN_TRACING_V2=true
LANGCHAIN_API_KEY=your_langsmith_api_key
LANGCHAIN_PROJECT=tender-ai

# Add other variables as defined in src/tender_ai/config.py
```

## 💻 Usage

To run the FastAPI server locally for development:

```bash
fastapi dev src/tender_ai/api/main.py
```

Or using `uvicorn` directly:

```bash
uvicorn tender_ai.api.main:app --reload
```

Once running, the interactive API documentation (Swagger UI) will be available at:  
👉 **http://localhost:8000/docs**

### Key Endpoints

- `GET /api/tenders`: Fetch analyzed tenders (supports filtering by `relevant_only`).
- `GET /api/tenders/{tender_id}/summary_pdf`: Download the generated AI summary PDF.
- `GET /api/tenders/{tender_id}/raw_documents`: Get metadata about the raw downloaded source documents.
