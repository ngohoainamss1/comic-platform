"""
Agent-Reach Integration Bridge for Cognitive Mesh Ultimate
Provides zero-API-fee web reading, GitHub repository inspection, and internet search capabilities
inspired by Agent-Reach (leveraging Jina Reader and open scrapers).
"""

import urllib.request
import urllib.parse
import json
import re
import html
from typing import Dict, Any, List

class AgentReachBridge:
    def __init__(self):
        self.jina_base_url = "https://r.jina.ai/"

    def search_internet(self, query: str, max_results: int = 5) -> List[Dict[str, str]]:
        """
        Searches the internet via DuckDuckGo HTML without API keys.
        """
        encoded_query = urllib.parse.quote_plus(query)
        url = f"https://html.duckduckgo.com/html/?q={encoded_query}"
        
        req = urllib.request.Request(
            url,
            headers={
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
            }
        )
        
        try:
            with urllib.request.urlopen(req, timeout=10) as response:
                html_content = response.read().decode('utf-8')
                
            snippets = re.findall(r'<a class="result__snippet"[^>]*>(.*?)</a>', html_content, re.DOTALL)
            titles = re.findall(r'<a class="result__url"[^>]*>(.*?)</a>', html_content, re.DOTALL)
            
            results = []
            for i in range(min(max_results, len(snippets))):
                clean_snippet = html.unescape(re.sub('<[^<]+?>', '', snippets[i])).strip()
                clean_title = html.unescape(re.sub('<[^<]+?>', '', titles[i] if i < len(titles) else "")).strip()
                results.append({
                    "title": clean_title or f"Result {i+1}",
                    "snippet": clean_snippet
                })
            return results
        except Exception as e:
            return [{"title": "Error", "snippet": str(e)}]

    def read_url_to_markdown(self, target_url: str) -> str:
        """
        Reads any webpage or GitHub repository using Jina Reader (https://r.jina.ai/{url})
        to convert web content into clean Markdown with zero API keys.
        """
        jina_url = f"{self.jina_base_url}{target_url}"
        req = urllib.request.Request(
            jina_url,
            headers={
                "User-Agent": "CognitiveMesh-AgentReach/1.0",
                "Accept": "text/markdown"
            }
        )
        
        try:
            with urllib.request.urlopen(req, timeout=15) as response:
                return response.read().decode('utf-8')
        except Exception as e:
            return f"[AgentReach Error] Failed to read URL {target_url}: {e}"

    def inspect_github_repo(self, repo_url: str) -> str:
        """
        Inspects a GitHub repository via Jina Reader.
        """
        return self.read_url_to_markdown(repo_url)
