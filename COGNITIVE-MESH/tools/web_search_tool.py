"""
Autonomous Python Web Search Tool for Cognitive Mesh
Bypasses CLI proxy model limitations by querying DuckDuckGo HTML directly via Python standard libraries.
"""

import sys
import urllib.request
import urllib.parse
import re
import html

def search_web(query: str, max_results: int = 5):
    print(f"🔍 [Autonomous Search] Searching for: '{query}'...")
    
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
            
        # Parse results using regex
        # DuckDuckGo HTML result snippets are typically in class="result__snippet" and titles in class="result__url" or result__title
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
            
        if not results:
            print("⚠️ No direct snippets found, returning search page info.")
            print(f"🔗 Direct Search URL: https://duckduckgo.com/?q={encoded_query}")
        else:
            for idx, r in enumerate(results, 1):
                print(f"\n{idx}. {r['title']}\n   {r['snippet']}")
                
    except Exception as e:
        print(f"❌ Search Error: {e}")
        print(f"🔗 Fallback URL: https://duckduckgo.com/?q={encoded_query}")

if __name__ == "__main__":
    query = " ".join(sys.argv[1:]) if len(sys.argv) > 1 else "agent-reach github"
    search_web(query)
