import os
from pathlib import Path
from dotenv import load_dotenv
load_dotenv()
class Config:
    LLM_PROVIDER: str = os.getenv("LLM_PROVIDER", "groq")
    OPENAI_API_KEY: str = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL: str | None = os.getenv("OPENAI_BASE_URL") or None
    OPENAI_MODEL: str = os.getenv("OPENAI_MODEL", "gpt-4o")
    GROQ_API_KEY: str = os.getenv("GROQ_API_KEY", "")
    GROQ_MODEL: str = os.getenv("GROQ_MODEL", "llama-3.1-8b-instant")
    OLLAMA_HOST: str = os.getenv("OLLAMA_HOST", "http://localhost:11434")
    OLLAMA_MODEL: str = os.getenv("OLLAMA_MODEL", "llama3.2")
    DATA_DIR: Path = Path.home() / ".live-ai-assistant"
    MEMORY_DB_PATH: str = str(DATA_DIR / "memory.db")
    SYSTEM_PROMPT_FILE: str | None = os.getenv("SYSTEM_PROMPT_FILE") or None
config = Config()
os.makedirs(config.DATA_DIR, exist_ok=True)
