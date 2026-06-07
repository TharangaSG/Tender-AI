from motor.motor_asyncio import AsyncIOMotorClient
from beanie import init_beanie
from tender_ai.config import get_settings
from tender_ai.db.models import DownloadedFile, TenderMetadata
import logging

logger = logging.getLogger(__name__)

async def init_db():
    settings = get_settings()
    logger.info(f"Connecting to MongoDB at {settings.mongo_uri}...")
    
    client = AsyncIOMotorClient(settings.mongo_uri)
    db = client[settings.mongo_db_name]
    
    await init_beanie(
        database=db,
        document_models=[
            DownloadedFile,
            TenderMetadata
        ]
    )
    logger.info("MongoDB connection and Beanie initialization successful.")
