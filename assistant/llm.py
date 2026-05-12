from openai import OpenAI
from .config import config
class LLM:
    def __init__(self):
        self.provider = config.LLM_PROVIDER
        if self.provider == "openai":
            self.model = config.OPENAI_MODEL
            kwargs = {"api_key": config.OPENAI_API_KEY}
            if config.OPENAI_BASE_URL:
                kwargs["base_url"] = config.OPENAI_BASE_URL
            self.client = OpenAI(**kwargs)
        elif self.provider == "groq":
            self.model = config.GROQ_MODEL
            self.client = OpenAI(api_key=config.GROQ_API_KEY, base_url="https://api.groq.com/openai/v1")
        elif self.provider == "ollama":
            self.model = config.OLLAMA_MODEL
            self.client = OpenAI(api_key="ollama", base_url=f"{config.OLLAMA_HOST}/v1")
        else:
            raise ValueError(f"Unknown LLM_PROVIDER: {self.provider}")

    def chat(self, messages, tools=None, tool_choice=None):
        kwargs = {"model": self.model, "messages": messages}
        if self.provider != "ollama" and tools:
            kwargs["tools"] = tools
            if tool_choice:
                kwargs["tool_choice"] = tool_choice
        return self.client.chat.completions.create(**kwargs)
