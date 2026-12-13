import os
import json
from datetime import datetime

CHECKPOINT_PATH = os.path.abspath("brain/context_checkpoint.json")

def save_checkpoint(agent_name, state_data):
    os.makedirs(os.path.dirname(CHECKPOINT_PATH), exist_ok=True)
    data = {}
    if os.path.exists(CHECKPOINT_PATH):
        try:
            with open(CHECKPOINT_PATH, "r", encoding="utf-8") as f:
                data = json.load(f)
        except Exception:
            pass
    
    data[agent_name] = {
        "timestamp": datetime.now().isoformat(),
        "state": state_data
    }
    
    with open(CHECKPOINT_PATH, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2, ensure_ascii=False)
    print(f"Checkpoint saved for {agent_name} at {CHECKPOINT_PATH}")

def load_checkpoint(agent_name):
    if not os.path.exists(CHECKPOINT_PATH):
        return None
    try:
        with open(CHECKPOINT_PATH, "r", encoding="utf-8") as f:
            data = json.load(f)
            return data.get(agent_name)
    except Exception:
        return None

if __name__ == "__main__":
    print("Context Manager initialized.")
