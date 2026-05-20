# security_validator/prompt.py
from config_loader import RemoteConfig

# 1. Fetch the in-memory configuation (already loaded by config_loader)
_, _prompts = RemoteConfig.load_from_gcs()

# 2. Safety check
if not _prompts:
    raise RuntimeError("❌ CRITICAL: Could not find the Prompt Registry in GCS/RAM!")

# 3. Export the promts as variables so your tools don't break!
ARCHITECT_INSTRUCTIONS = _prompts.get("ARCHITECT_INSTRUCTIONS", "")
LAYER1_FILTER_PROMPT = _prompts.get("LAYER1_FILTER_PROMPT", "")
LAYER2_VERIFY_PROMPT = _prompts.get("LAYER2_VERIFY_PROMPT", "")
LAYER3_VERIFY_PROMPT = _prompts.get("LAYER3_VERIFY_PROMPT", "")