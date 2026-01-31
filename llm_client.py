"""
Ollama LLM Client - Handles communication with Ollama API
"""
import httpx
from typing import AsyncGenerator


class OllamaClient:
    """Client for interacting with Ollama API."""
    
    def __init__(self, base_url: str = "http://localhost:11434", model: str = "llama3.2"):
        self.base_url = base_url
        self.model = model
        self.conversation_history: list[dict] = []
        self.system_prompt = """You are an expert AI coding assistant. You help users with:
- Writing, debugging, and explaining code
- Answering programming questions
- Suggesting best practices and improvements

When providing code, wrap it in markdown code blocks with the language specified.
Be concise but thorough. If you're unsure, say so."""

    async def chat(self, message: str, stream: bool = True) -> AsyncGenerator[str, None]:
        """Send a message and stream the response."""
        
        # Add user message to history
        self.conversation_history.append({
            "role": "user",
            "content": message
        })
        
        # Build messages with system prompt
        messages = [
            {"role": "system", "content": self.system_prompt},
            *self.conversation_history
        ]
        
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": stream
        }
        
        full_response = ""
        
        async with httpx.AsyncClient(timeout=120.0) as client:
            async with client.stream(
                "POST",
                f"{self.base_url}/api/chat",
                json=payload
            ) as response:
                response.raise_for_status()
                
                async for line in response.aiter_lines():
                    if line:
                        import json
                        data = json.loads(line)
                        if "message" in data and "content" in data["message"]:
                            chunk = data["message"]["content"]
                            full_response += chunk
                            yield chunk
                        
                        if data.get("done", False):
                            break
        
        # Add assistant response to history
        self.conversation_history.append({
            "role": "assistant", 
            "content": full_response
        })
    
    async def check_connection(self) -> bool:
        """Check if Ollama is running and accessible."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                return response.status_code == 200
        except Exception:
            return False
    
    async def list_models(self) -> list[str]:
        """List available models."""
        try:
            async with httpx.AsyncClient(timeout=5.0) as client:
                response = await client.get(f"{self.base_url}/api/tags")
                data = response.json()
                return [model["name"] for model in data.get("models", [])]
        except Exception:
            return []
    
    def clear_history(self):
        """Clear conversation history."""
        self.conversation_history = []
    
    def set_model(self, model: str):
        """Change the active model."""
        self.model = model
