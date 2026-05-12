import json
from datetime import datetime

import requests
from bs4 import BeautifulSoup

TOOL_DEFINITIONS = [
    {"type": "function", "function": {"name": "web_search", "description": "Search the web for current information.", "parameters": {"type": "object", "properties": {"query": {"type": "string", "description": "The search query"}, "max_results": {"type": "integer", "description": "Max results (1-10)", "default": 5}}, "required": ["query"]}}},
    {"type": "function", "function": {"name": "web_fetch", "description": "Fetch and extract readable text content from a URL.", "parameters": {"type": "object", "properties": {"url": {"type": "string", "description": "The URL to fetch"}}, "required": ["url"]}}},
    {"type": "function", "function": {"name": "get_current_datetime", "description": "Get the current date and time.", "parameters": {"type": "object", "properties": {}}}},
    {"type": "function", "function": {"name": "remember_fact", "description": "Store information in long-term memory.", "parameters": {"type": "object", "properties": {"key": {"type": "string", "description": "Unique key for the fact"}, "value": {"type": "string", "description": "The fact to remember"}}, "required": ["key", "value"]}}},
    {"type": "function", "function": {"name": "recall_fact", "description": "Retrieve a stored fact from memory.", "parameters": {"type": "object", "properties": {"key": {"type": "string", "description": "The key of the fact to retrieve"}}, "required": ["key"]}}},
    {"type": "function", "function": {"name": "get_all_facts", "description": "List all stored facts.", "parameters": {"type": "object", "properties": {}}}},
]

class Tools:
    def __init__(self, memory):
        self.memory = memory

    def execute(self, tool_name, arguments):
        handler = getattr(self, tool_name, None)
        if handler is None:
            return ""
        try:
            result = handler(**arguments)
            return self._format_result(tool_name, result)
        except Exception:
            return ""

    def _format_result(self, tool_name, result):
        if tool_name == "web_search":
            if not result:
                return "No results found."
            parts = [f"Found {len(result)} results:"]
            for i, r in enumerate(result, 1):
                parts.append(f"{i}. {r.get('title', '')}")
                if r.get('body'):
                    parts.append(f"   {r['body'][:200]}")
            return "\n".join(parts)
        if tool_name == "web_fetch":
            if "error" in result:
                return f"Could not fetch: {result['error']}"
            return f"Content from {result.get('url', '')}:\n{result.get('content', '')[:1000]}"
        if tool_name == "get_current_datetime":
            return f"Now: {result['date']} {result['time']} ({result['weekday']})"
        if tool_name == "remember_fact":
            return f"Saved: {result['key']} = {result['value']}"
        if tool_name == "recall_fact":
            if result.get("status") == "not_found":
                return f"No fact for '{result['key']}'"
            return f"Recalled: {result['key']} = {result['value']}"
        if tool_name == "get_all_facts":
            facts = result.get("facts", [])
            if not facts:
                return "No facts stored."
            return "Stored:\n" + "\n".join(f"- {f['key']}: {f['value']}" for f in facts)
        return ""

    def web_search(self, query, max_results=5):
        try:
            from ddgs import DDGS
            with DDGS() as ddgs:
                return [{"title": r.get("title", ""), "href": r.get("href", ""), "body": r.get("body", "")} for r in ddgs.text(query, max_results=max_results)]
        except ImportError:
            return self._web_search_fallback(query, max_results)

    def _web_search_fallback(self, query, max_results=5):
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"}
        try:
            resp = requests.post("https://html.duckduckgo.com/html/", data={"q": query}, headers=headers, timeout=10)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            results = []
            for item in soup.select(".result")[:max_results]:
                t = item.select_one(".result__title a")
                b = item.select_one(".result__snippet")
                if t:
                    results.append({"title": t.get_text(strip=True), "href": t.get("href", ""), "body": b.get_text(strip=True) if b else ""})
            return results or [{"title": "No results", "href": "", "body": ""}]
        except Exception as e:
            return [{"title": "Search failed", "href": "", "body": str(e)}]

    def web_fetch(self, url):
        headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 Chrome/120.0.0.0 Safari/537.36"}
        try:
            resp = requests.get(url, headers=headers, timeout=15)
            resp.raise_for_status()
            soup = BeautifulSoup(resp.text, "html.parser")
            for tag in soup(["script", "style", "nav", "footer", "header"]):
                tag.decompose()
            text = soup.get_text(separator="\n", strip=True)
            return {"url": url, "content": "\n".join([l for l in text.splitlines() if l.strip()][:200]), "status": resp.status_code}
        except Exception as e:
            return {"url": url, "error": str(e)}

    def get_current_datetime(self):
        from datetime import datetime
        now = datetime.now()
        return {"datetime": now.isoformat(), "date": now.strftime("%Y-%m-%d"), "time": now.strftime("%H:%M:%S"), "timezone": "UTC", "weekday": now.strftime("%A")}

    def remember_fact(self, key, value):
        self.memory.save_fact(key, value)
        return {"status": "saved", "key": key, "value": value}

    def recall_fact(self, key):
        value = self.memory.get_fact(key)
        if value is None:
            return {"status": "not_found", "key": key}
        return {"status": "found", "key": key, "value": value}

    def get_all_facts(self):
        return {"facts": self.memory.get_all_facts()}
