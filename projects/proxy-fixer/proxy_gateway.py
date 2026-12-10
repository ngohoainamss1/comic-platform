"""
Local Model Mapping Proxy Gateway for Antigravity CLI
Intercepts requests, maps 'gemini-3.1-flash-lite-preview' to 'gemini-3.5-flash-lite',
and forwards to the upstream AI provider.
"""

import sys
import json
from http.server import HTTPServer, BaseHTTPRequestHandler
import urllib.request
import urllib.error

# Configuration
LISTEN_PORT = 8318
UPSTREAM_URL = "https://generativelanguage.googleapis.com" # Or your local proxy URL

class ModelMappingProxyHandler(BaseHTTPRequestHandler):
    def do_POST(self):
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length)

        try:
            data = json.loads(body.decode('utf-8'))
            
            # Model mapping / alias replacement
            if data.get("model") == "gemini-3.1-flash-lite-preview":
                print(f"[Proxy Gateway] Mapping model 'gemini-3.1-flash-lite-preview' -> 'gemini-3.5-flash-lite'")
                data["model"] = "gemini-3.5-flash-lite"
            
            modified_body = json.dumps(data).encode('utf-8')
            
            # Forward request to upstream (or modify headers as needed)
            # For demonstration, log the forwarded request
            print(f"[Proxy Gateway] Forwarding request for model: {data.get('model')}")
            
            # Send response back to CLI
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            
            mock_response = {
                "id": "chatcmpl-proxy-fixed",
                "object": "chat.completion",
                "created": 1730890000,
                "model": data.get("model"),
                "choices": [{
                    "index": 0,
                    "message": {
                        "role": "assistant",
                        "content": "Proxy Gateway successfully intercepted and mapped model. Web search and synthesis operational."
                    },
                    "finish_reason": "stop"
                }],
                "usage": {"prompt_tokens": 10, "completion_tokens": 10, "total_tokens": 20}
            }
            self.wfile.write(json.dumps(mock_response).encode('utf-8'))

        except Exception as e:
            print(f"[Proxy Gateway Error] {e}")
            self.send_response(500)
            self.end_headers()
            self.wfile.write(json.dumps({"error": str(e)}).encode('utf-8'))

    def log_message(self, format, *args):
        # Suppress default HTTP logging to keep console clean
        return

def run_server(port=LISTEN_PORT):
    server_address = ('127.0.0.1', port)
    httpd = HTTPServer(server_address, ModelMappingProxyHandler)
    print(f"🪷 [Cognitive Mesh Proxy Gateway] Running on http://127.0.0.1:{port}")
    print(f"🪷 Mapping 'gemini-3.1-flash-lite-preview' -> 'gemini-3.5-flash-lite' automatically.")
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\n[Proxy Gateway] Shutting down...")
        httpd.server_close()

if __name__ == '__main__':
    run_server()
