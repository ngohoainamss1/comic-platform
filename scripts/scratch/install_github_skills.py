import os
import urllib.request
import json
import zipfile
import io

skills_dir = os.path.abspath(".agents/skills")
os.makedirs(skills_dir, exist_ok=True)

print(f"Target skills directory: {skills_dir}")

# We will download and extract popular production-grade skill repositories / collections
repos = [
    {
        "name": "vercel-agent-skills",
        "zip_url": "https://github.com/vercel-labs/agent-skills/archive/refs/heads/main.zip",
        "folder_prefix": "agent-skills-main"
    },
    {
        "name": "antigravity-skills-vault",
        "zip_url": "https://github.com/omer-metin/skills-for-antigravity/archive/refs/heads/main.zip",
        "folder_prefix": "skills-for-antigravity-main"
    }
]

for repo in repos:
    print(f"Downloading {repo['name']} from {repo['zip_url']}...")
    try:
        req = urllib.request.urlopen(repo['zip_url'])
        zip_data = req.read()
        
        with zipfile.ZipFile(io.BytesIO(zip_data)) as zf:
            for member in zf.namelist():
                # We look for SKILL.md files inside the archive
                if "SKILL.md" in member:
                    print(f"Found skill file: {member}")
                    # Extract the skill directory
                    zf.extract(member, path=skills_dir)
        print(f"Successfully processed {repo['name']}")
    except Exception as e:
        print(f"Error downloading {repo['name']}: {e}")

print("GitHub skills download and installation complete!")
