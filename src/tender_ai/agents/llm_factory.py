from langchain_groq import ChatGroq
from langchain_core.language_models.chat_models import BaseChatModel
from tender_ai.config import get_settings

def get_llm() -> BaseChatModel:
    settings = get_settings()
    
    if settings.llm_provider.lower() == "groq":
        # We default to llama-3-70b-8192 for complex analysis, 
        # or llama-3-8b-8192 for faster/cheaper runs.
        return ChatGroq(
            api_key=settings.groq_api_key,
            model_name="llama-3.3-70b-versatile", 
            temperature=1
        )
    else:
        # Easy to extend to OpenAI, Anthropic, etc. later
        raise ValueError(f"Unsupported LLM provider: {settings.llm_provider}")
