.PHONY: install run db-up db-down clean

# Install dependencies using uv
install:
	uv sync

# Run the main scraper (both scraping and analyzing)
run:
	uv run python main.py

# Run ONLY the web scraping process
scrape:
	uv run python main.py --scrape-only

# Run ONLY the AI analysis on downloaded PDFs
analyze:
	uv run python main.py --analyze-only

# Run the FastAPI server
serve:
	uv run uvicorn tender_ai.api.main:app --reload --port 8000

# Start a local MongoDB instance using Docker
db-up:
	docker compose up -d

# Stop the local MongoDB instance
db-down:
	docker compose down

# Clean downloaded data (Be careful!)
clean:
	rm -rf data/raw/promise/* data/raw/uda/* data/processed/* data/generated_pdfs/*
