import sys
import os

# Add backend directory to path
sys.path.append(os.path.join(os.path.dirname(__file__), "backend"))

import uvicorn

if __name__ == "__main__":
    print("🚀 Starting VinaHentai Pro Web Application...")
    print("📂 Access Web UI at: http://127.0.0.1:8000/web")
    print("📖 API Documentation at: http://127.0.0.1:8000/docs")
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
