"""
Autonomous Web Auditor, Multi-Page Crawler & Visual Inspection Pipeline
(Cognitive Mesh Ultimate)
Empowers the 102+ expert agents to crawl, scrape, extract features,
and audit all pages and content of any web application.
"""

import urllib.request
import urllib.parse
import re
import html
import structlog
from typing import Dict, Any, List, Set
from html.parser import HTMLParser

logger = structlog.get_logger(__name__)

class SimpleHTMLPageParser(HTMLParser):
    def __init__(self):
        super().__init__()
        self.links = set()
        self.headings = []
        self.text_content = []
        self.forms = []
        self.buttons = []
        self._current_tag = None

    def handle_starttag(self, tag, attrs):
        self._current_tag = tag
        attrs_dict = dict(attrs)
        if tag == 'a' and 'href' in attrs_dict:
            self.links.add(attrs_dict['href'])
        elif tag in ['h1', 'h2', 'h3']:
            self._current_tag = tag
        elif tag == 'form':
            self.forms.append(attrs_dict)
        elif tag == 'button' or (tag == 'input' and attrs_dict.get('type') in ['submit', 'button']):
            self.buttons.append(attrs_dict)

    def handle_data(self, data):
        cleaned = data.strip()
        if cleaned:
            if self._current_tag in ['h1', 'h2', 'h3']:
                self.headings.append((self._current_tag, cleaned))
            self.text_content.append(cleaned)

class AutonomousWebAuditor:
    def __init__(self):
        self.log = logger.bind(component="AutonomousWebAuditor")

    def audit_page(self, url: str) -> Dict[str, Any]:
        """
        Crawls and audits a single web page, extracting structure, headings, forms, buttons, and content.
        """
        self.log.info("web_auditor.audit_start", url=url)
        try:
            req = urllib.request.Request(
                url,
                headers={"User-Agent": "CognitiveMesh-WebAuditor/2.0"}
            )
            with urllib.request.urlopen(req, timeout=10) as response:
                html_bytes = response.read()
                charset = response.headers.get_content_charset() or 'utf-8'
                html_str = html_bytes.decode(charset, errors='ignore')

            parser = SimpleHTMLPageParser()
            parser.feed(html_str)

            return {
                "url": url,
                "success": True,
                "headings": parser.headings[:15],
                "total_links": len(parser.links),
                "links": list(parser.links)[:20],
                "forms_count": len(parser.forms),
                "buttons_count": len(parser.buttons),
                "sample_text": " ".join(parser.text_content[:50])
            }
        except Exception as e:
            self.log.error("web_auditor.audit_failed", url=url, error=str(e))
            return {
                "url": url,
                "success": False,
                "error": str(e)
            }
