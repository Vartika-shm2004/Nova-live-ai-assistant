import json
import re
from .config import config
from .llm import LLM
from .memory import Memory
from .tools import TOOL_DEFINITIONS, Tools

DEFAULT_SYSTEM_PROMPT = """You are a helpful AI assistant. You can use tools to search the web, fetch URLs, check the time, and remember facts.

To use a tool, output JSON like this inline with your response:
{"tool": "tool_name", "args": {"arg1": "val1"}}

AVAILABLE TOOLS:
- web_search(query, max_results=5) - search the web
- web_fetch(url) - read content from a URL
- get_current_datetime() - get the current date and time
- remember_fact(key, value) - save something to memory
- recall_fact(key) - retrieve something from memory
- get_all_facts() - list everything in memory

RULES:
1. Always write naturally like ChatGPT. No JSON, no raw data, no code blocks in your final answer.
2. When you get tool results, summarize them in your own words.
3. Use bullet points or short paragraphs for search results.
4. NEVER output tool results, JSON, or anything that looks like a data structure.
5. Just be a helpful, natural conversational assistant.
"""

def extract_json_tool(text):
    if not text:
        return None
    patterns = [
        r'\{"tool"\s*:\s*"[^"]+"\s*,\s*"args"\s*:\s*(?:null|\[[^\]]*\]|\{[^}]*\})\s*\}',
        r'<function=(\w+)>\s*(\{[^}]*\})',
    ]
    for p in patterns:
        m = re.search(p, text, re.DOTALL)
        if m:
            try:
                if p.startswith("<"):
                    name = m.group(1)
                    try:
                        inner = json.loads(m.group(2))
                    except json.JSONDecodeError:
                        inner = {}
                    return {"tool": name, "args": inner}
                return json.loads(m.group())
            except json.JSONDecodeError:
                pass
    return None

def strip_json_artifacts(text):
    text = re.sub(r'\{"tool"\s*:\s*"[^"]+"\s*,\s*"args"\s*:\s*(?:null|\[[^\]]*\]|\{(?:[^{}]|\{[^{}]*\})*\})\s*\}', '', text)
    text = re.sub(r'<function=\w+>\s*\{[^}]*\}', '', text)
    text = re.sub(r'\{"status":\s*"[^"]+",\s*"key":\s*"[^"]+",\s*"value":\s*"[^"]*"\}', '', text)
    text = re.sub(r'\{"status":\s*"[^"]+",\s*"key":\s*"[^"]*"\}', '', text)
    text = re.sub(r'(?m)^\[Tool \w+ result\]:.*$', '', text)
    text = re.sub(r'(?m)^Information from \w+:.*$', '', text)
    text = re.sub(r'\n{3,}', '\n\n', text)
    return text.strip()

class Agent:
    def __init__(self):
        self.llm = LLM()
        self.memory = Memory()
        self.tools = Tools(self.memory)
        self.max_tool_rounds = 10
        system_prompt = DEFAULT_SYSTEM_PROMPT
        if config.SYSTEM_PROMPT_FILE:
            try:
                with open(config.SYSTEM_PROMPT_FILE) as f:
                    system_prompt = f.read()
            except Exception:
                pass
        self.system_prompt = system_prompt

    def _build_messages(self, user_input):
        messages = [{"role": "system", "content": self.system_prompt}]
        recent = self.memory.get_recent_conversation(limit=15)
        messages.extend(recent)
        messages.append({"role": "user", "content": user_input})
        return messages

    def _call_llm(self, messages):
        try:
            resp = self.llm.chat(messages, tools=TOOL_DEFINITIONS)
            msg = resp.choices[0].message
            if msg.tool_calls:
                tc = msg.tool_calls[0]
                return json.dumps({"tool": tc.function.name, "args": json.loads(tc.function.arguments)})
            return msg.content or ""
        except Exception:
            resp = self.llm.chat(messages)
            return resp.choices[0].message.content or ""

    def run(self, user_input):
        messages = self._build_messages(user_input)
        tool_rounds = 0
        while tool_rounds < self.max_tool_rounds:
            raw = self._call_llm(messages)
            cmd = extract_json_tool(raw)
            if cmd and cmd.get("tool") and cmd["tool"] != "none":
                args = cmd.get("args") or {}
                result = self.tools.execute(cmd["tool"], args)
                messages.append({"role": "system", "content": f"You received this data from {cmd['tool']}. Answer the user naturally using it:\n{result}"})
                tool_rounds += 1
                continue
            clean = strip_json_artifacts(raw)
            if clean:
                messages.append({"role": "assistant", "content": clean})
                self._update_messages_to_memory(messages)
                return clean
            if raw:
                messages.append({"role": "assistant", "content": raw})
                self._update_messages_to_memory(messages)
                return raw
            return "I'm not sure how to respond."
        messages.append({"role": "assistant", "content": "Done. What else?"})
        self._update_messages_to_memory(messages)
        return "Done. What else?"

    def _update_messages_to_memory(self, messages):
        for msg in messages:
            role = msg["role"]
            if role in ("user", "assistant"):
                content = msg.get("content", "")
                if content and content.strip():
                    self.memory.add_message(role, content)

    def clear_memory(self):
        self.memory.clear_conversation()
