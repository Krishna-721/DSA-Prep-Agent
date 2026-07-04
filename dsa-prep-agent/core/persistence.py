import re
import os
import json
from datetime import datetime

def save_session(state: dict, output_dir="session_audits"):
    os.makedirs(output_dir, exist_ok=True)
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")

    pattern = state.get("problem_pattern", "unknown")
    pattern = re.sub(r"[^a-zA-Z0-9_-]", "_", pattern)  # replace anything not alphanumeric/-/_ with _
    filename = f"{output_dir}/{timestamp}_{pattern}.json"

    with open(filename, "w") as f:
        json.dump(state, f, indent=2, default=str)

    return filename