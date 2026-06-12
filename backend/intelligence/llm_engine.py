from openai import AsyncOpenAI
from ..config import settings
import json
import logging
import asyncio
import hashlib

logger = logging.getLogger(__name__)

if settings.GROQ_API_KEY:
    # Initialize the Groq client via OpenAI's SDK
    client = AsyncOpenAI(
        api_key=settings.GROQ_API_KEY,
        base_url="https://api.groq.com/openai/v1"
    )
else:
    logger.warning("GROQ_API_KEY is not set in environment variables.")
    client = None

class LLMEngine:
    def __init__(self, model_name="llama-3.1-8b-instant"):
        self.model_name = model_name
        self.fallback_models = ["llama-3.1-8b-instant"]
        self.total_input_tokens = 0
        self.total_output_tokens = 0

    def _update_tokens(self, response):
        try:
            if hasattr(response, 'usage'):
                self.total_input_tokens += response.usage.prompt_tokens
                self.total_output_tokens += response.usage.completion_tokens
        except Exception:
            pass

    async def generate_response(self, prompt: str, system_instruction: str = None, retries=3) -> str:
        for attempt in range(retries):
            try:
                if not client:
                    raise Exception("Groq client not initialized. Check API key.")
                
                messages = []
                if system_instruction:
                    messages.append({"role": "system", "content": system_instruction})
                messages.append({"role": "user", "content": prompt})

                response = await client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=0.7
                )
                
                self._update_tokens(response)
                return response.choices[0].message.content
            except Exception as e:
                error_msg = str(e)
                if "429" in error_msg or "rate" in error_msg.lower():
                    if self.model_name in self.fallback_models:
                        idx = self.fallback_models.index(self.model_name)
                        if idx < len(self.fallback_models) - 1:
                            self.model_name = self.fallback_models[idx + 1]
                            logger.warning(f"Rate limit hit! Auto-rotating to model: {self.model_name}")
                            return await self.generate_response(prompt, system_instruction, retries)
                    
                    if attempt < retries - 1:
                        wait_time = (2 ** attempt) * 2
                        logger.warning(f"Rate limit hit and no fallbacks left. Retrying in {wait_time}s...")
                        await asyncio.sleep(wait_time)
                elif attempt < retries - 1:
                    wait_time = (2 ** attempt) * 2
                    logger.warning(f"Transient error: {error_msg}. Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"Error communicating with LLM: {error_msg}")
                    return f"Error generating response: {error_msg}"
            
    async def extract_json(self, prompt: str, system_instruction: str = None, retries=3) -> dict:
        """Forces JSON output."""
        for attempt in range(retries):
            try:
                if not client:
                    raise Exception("Groq client not initialized. Check API key.")

                instruction = "You must respond with valid JSON only."
                sys_inst = f"{instruction}\n{system_instruction}" if system_instruction else instruction
                
                messages = [
                    {"role": "system", "content": sys_inst},
                    {"role": "user", "content": prompt}
                ]
                
                response = await client.chat.completions.create(
                    model=self.model_name,
                    messages=messages,
                    temperature=0.1,
                    response_format={"type": "json_object"}
                )
                
                self._update_tokens(response)
                text = response.choices[0].message.content
                if text.startswith('```json'):
                    text = text.replace('```json\n', '').replace('```', '')
                return json.loads(text)
            except Exception as e:
                error_msg = str(e)
                if "429" in error_msg or "rate" in error_msg.lower():
                    if self.model_name in self.fallback_models:
                        idx = self.fallback_models.index(self.model_name)
                        if idx < len(self.fallback_models) - 1:
                            self.model_name = self.fallback_models[idx + 1]
                            logger.warning(f"Rate limit hit! Auto-rotating to model: {self.model_name}")
                            return await self.extract_json(prompt, system_instruction, retries)
                    
                    if attempt < retries - 1:
                        wait_time = (2 ** attempt) * 2
                        logger.warning(f"Rate limit hit and no fallbacks left. Retrying in {wait_time}s...")
                        await asyncio.sleep(wait_time)
                elif attempt < retries - 1:
                    wait_time = (2 ** attempt) * 2
                    logger.warning(f"Transient error: {error_msg}. Retrying in {wait_time}s...")
                    await asyncio.sleep(wait_time)
                else:
                    logger.error(f"Failed to extract JSON: {error_msg}")
                    return {}

llm = LLMEngine()
