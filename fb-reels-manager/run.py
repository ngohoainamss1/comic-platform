import os
import sys
import uvicorn

def main():
    # Change working directory to project root (where run.py resides)
    os.chdir(os.path.dirname(os.path.abspath(__file__)))
    
    os.makedirs("data/downloads", exist_ok=True)
    os.makedirs("data/thumbnails", exist_ok=True)
    
    print("==================================================")
    print(" Starting ReelHub Pro - Facebook Reels Manager")
    print(" URL: http://127.0.0.1:8000")
    print("==================================================")
    
    uvicorn.run("backend.main:app", host="127.0.0.1", port=8000, reload=True)

if __name__ == "__main__":
    main()
