import logging
from typing import Optional
from pydantic import BaseModel, Field
from langchain_core.prompts import ChatPromptTemplate
from tender_ai.agents.llm_factory import get_llm

logger = logging.getLogger(__name__)

# Output Schema for the LLM
class TenderAnalysis(BaseModel):
    is_relevant: bool = Field(description="True if the tender matches our business case capabilities, False otherwise.")
    summary: str = Field(description="A concise 2-sentence summary of what the tender is asking for.")
    key_items_required: list[str] = Field(description="List of the main goods or services requested.")
    eligibility_criteria: Optional[str] = Field(description="Any specific certifications, financial, or geographic requirements mentioned.")

class TenderClassifier:
    def __init__(self):
        self.llm = get_llm()
        # Bind the Pydantic schema to the LLM to force structured JSON output
        self.structured_llm = self.llm.with_structured_output(TenderAnalysis)
        
        self.prompt = ChatPromptTemplate.from_messages([
            ("system", """You are an expert procurement analyst. 
            Your job is to analyze procurement bidding documents and extract key information.
            
            Our Business Case: We provide electrical components, electrical engineering services, IT infrastructure, and AI solutions.
            
            Determine if the attached tender document is relevant to our business. 
            If it's about construction, civil engineering, agriculture, or irrelevant sectors, set is_relevant to false (raw boolean, NO quotes).
            If it's about electrical equipment, power systems, electrical engineering, IT, computers, software, network, or AI, set is_relevant to true (raw boolean, NO quotes).
            
            Extract the exact items requested and any strict eligibility criteria."""),
            ("human", "Here is the tender document text (converted to markdown):\n\n{document_text}")
        ])
        
        self.chain = self.prompt | self.structured_llm

    async def analyze(self, markdown_text: str) -> TenderAnalysis | None:
        logger.info("Analyzing document with LLM...")
        try:
            # Note: We might need to truncate markdown_text if it exceeds the context window of Llama3
            # Llama3 70B on Groq has an 8k context window.
            # We'll truncate roughly to the first 25000 characters to be safe.
            truncated_text = markdown_text[:25000] 
            
            result: TenderAnalysis = await self.chain.ainvoke({"document_text": truncated_text})
            return result
        except Exception as e:
            logger.error(f"LLM analysis failed: {e}")
            return None
