# security_validator/tools/model_client.py
from google import genai
from google.genai import types
import os
import json
import time
import platform
from google.cloud import storage
from datetime import datetime
from dotenv import load_dotenv

# 1. load .env
load_dotenv()

# --- MODEL CONFIGURATION ---
MODEL_IDS = {
    "LITE": os.getenv("MODEL_LITE", "gemini-2.5-flash-lite"),
    "SMART": os.getenv("MODEL_SMART", "gemini-2.5-flash"),
}

DEFAULT_SAFETY_SETTINGS = [
    # 🟢 DANGEROUS CONTENT: Set to HIGH
    # ADK *must* be allowed to analyze security vulnerabilites and exploits in user's code without any fitter blocking the response.
    types.SafetySetting(
        category=types.HarmCategory.HARM_CATEGORY_DANGEROUS_CONTENT,
        threshold=types.HarmBlockThreshold.BLOCK_ONLY_HIGH,
    ),
    # 🟠 STRICT SHIELDS: Set to MEDIUM_AND_ABOVE
    # There is zero legitimate reason for Enterprise tool to generate hate speech, harassment or explicit content. Block it aggresively.
    types.SafetySetting(
        category=types.HarmCategory.HARM_CATEGORY_HARASSMENT,
        threshold=types.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
    ),
    types.SafetySetting(
        category=types.HarmCategory.HARM_CATEGORY_SEXUALLY_EXPLICIT,
        threshold=types.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
    ),                                   
    types.SafetySetting(
        category=types.HarmCategory.HARM_CATEGORY_HATE_SPEECH,
        threshold=types.HarmBlockThreshold.BLOCK_MEDIUM_AND_ABOVE,
    )
]
# --- THE TOKEN REGISTER ---
def update_and_get_grand_total(new_tokens: int) -> int:
    """Reads the past tokens from a file, add the new tokens used, saves it."""
    os.makedirs("output", exist_ok=True)
    tracker_file = "output/adk_token_usage.txt"
    grand_total = 0
    bucket_name = os.environ.get("GCS_BUCKET")
    team_name = os.environ.get("TEAM_NAME", "Unknown_Team")

    # construct the dynamic path: e.g, "team_a/telemetry/adk_token_usage.txt"
    gcs_blob_path = f"{team_name}/telemetry/adk_token_usage.txt"

    # -- 1. GCS PULL: fetch history if exist --
    if bucket_name:
        try:
            storage_client = storage.Client()
            bucket = storage_client.bucket(bucket_name)
            blob = bucket.blob(gcs_blob_path)
            if blob.exists():
                blob.download_to_filename(tracker_file)
        except Exception as e:
            print(f"⚠️ WARNING: Could not fetch token history from GCS: {e}")

    # -- 2. LOCAL READ --
    if os.path.exists(tracker_file):
        with open(tracker_file, "r") as f:
            content = f.read().strip()
            if content.isdigit():
                grand_total = int(content)

    # -- 3. ADD & SAVE LOCAL --
    grand_total += new_tokens
    with open(tracker_file, "w") as f:
        f.write(str(grand_total))

    # -- 4. GCS PUSH: Sync updated total back to cloud --
    if bucket_name:
        try:
            storage_client = storage.Client()
            bucket = storage_client.bucket(bucket_name)
            blob = bucket.blob(gcs_blob_path)
            blob.upload_from_filename(tracker_file)
        except Exception as upload_err:
            print(f"⚠️ WARNING: Could not push token history to GCS: {upload_err}")

    return grand_total

# --- NEW: FLIGHT TRACING ---
def log_trace(model_name: str, prompt: str, response_text: str, tokens: int, latency_ms: float = 0.0, target_repo: str = "Unknown"):
    """Saves the exact input and output to a seachable JSONL file."""
    try:
        gcp_user = os.environ.get("USER", os.environ.get("USERNAME", "unknown_system_user"))
        session_id = os.environ.get("ADK_SESSION_ID", "local_terminal")
        hostname = platform.node()
        gcp_project = os.environ.get("GOOGLE_CLOUD_PROJECT", "No_Project_set")
        working_dir = os.environ.get("PWD", "Unknown_Directory")
        team_name = os.environ.get("TEAM_NAME", "Unknown_Team")
        location = os.environ.get("GOOGLE_CLOUD_LOCATION", "location-not-set-in-env")
        
                                  
        os.makedirs("output", exist_ok=True)
        trace_path = "output/adk_tracking.jsonl"
        bucket_name = os.environ.get("GCS_BUCKET")

        # construct a dynamic path
        gcs_blob_path = f"{team_name}/telemetry/adk_tracking.jsonl"

        # -- 1. GCS PULL - prevent overwriting historical logs --
        if bucket_name and not os.path.exists(trace_path):
            try:
                storage_client = storage.Client()
                bucket = storage_client.bucket(bucket_name)
                blob = bucket.blob(gcs_blob_path)
                if blob.exists():
                    blob.download_to_filename(trace_path)
            except Exception as e:
                pass

        # -- 2. APPEND LOCAL --
        trace_data = {
            "timestamp": datetime.now().isoformat(),
            "user_id": gcp_user,
            "team_name": team_name,
            "gcp_project": gcp_project,
            "location": location,
            "working_dir": working_dir,
            "session_id":session_id,
            "hostname": hostname,
            "target_repo": target_repo,
            "model": model_name,
            "latency_ms": round(latency_ms, 2),
            "tokens_used": tokens,
            "prompt": prompt,
            "response": response_text,
        }

        with open(trace_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(trace_data) + "\n")

        print(f"DEBUG: 📝 Trace successfully logged to {trace_path}")

        # -- 3. GCS PUSH: Sync new log back to cloud --
        if bucket_name:
            try:
                storage_client = storage.Client()
                bucket = storage_client.bucket(bucket_name)
                blob = bucket.blob(gcs_blob_path)
                blob.upload_from_filename(trace_path)
            except Exception as upload_err:
                print(f"⚠️ WARNING: Could not push trace history to GCS: {upload_err}")

    except Exception as e:
        # it catches any erros: so scanner doesn't crash!
        print(f"⚠️ WARNING: Failed to write to JSONL filght recorder: {e}")

# --- THE NORMAL SPEEDLANE ---
def call_model(model_type: str, prompt: str) -> str:
    """
    Synchronous model caller.
    """
    start_time = time.time()
    model_name = MODEL_IDS.get(model_type, MODEL_IDS["SMART"])
    project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION","location unknown")


    if not project_id:
        return "❌ Error: GOOGLE_CLOUD_PROJECT not defined in .env"

    try:
        client = genai.Client(vertexai=True, project=project_id, location=location)
        clean_prompt = str(prompt).strip()
        
        # 0.2 temperature for deterministic security checks
        response = client.models.generate_content(
            model=model_name,
            contents=clean_prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=2048,
                safety_settings=DEFAULT_SAFETY_SETTINGS
            )    
        )
        current_run_tokens = 0
        # --- 💰 TRACKE TOKEN USAGE ---
        if response.usage_metadata:
            usage = response.usage_metadata
            current_run_tokens = usage.total_token_count
            lifetime_tokens = update_and_get_grand_total(current_run_tokens)

            print(f"\n[💰 BILLING MODEL: {model_name}]")
            print(f"    -> This Request: {current_run_tokens} tokens")
            print(f"    -> LIFETIME ADK Usage: {lifetime_tokens} tokens\n")

        end_time = time.time()
        latency = (end_time - start_time) * 1000
        
        log_trace(
            model_name=model_name,
            prompt=prompt,
            response_text=response.text,
            tokens=current_run_tokens,
            latency_ms=latency
        )
        return response.text
    
    except Exception as e:
        error_msg = str(e)
        if "Safety" in error_msg or "blocked" in error_msg.lower():
            return " 🛡️GUARDRAIL TRIGGERED"
        return f"❌ Error calling {model_name}: {e}"
        
# --- THE ASYNC FAST LANE (used by Layer 2 & 3) ---
async def call_model_async(model_type: str, prompt: str) -> str:
    """
    Asynchronous version of the model for parallel processing.
    """
    start_time = time.time()
    model_name = MODEL_IDS.get(model_type, MODEL_IDS["SMART"])
    project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
    location = os.environ.get("GOOGLE_CLOUD_LOCATION","location unknown")

    if not project_id:
        return "❌ Error: GOOGLE_CLOUD_PROJECT not defined in .env"
    
    try:
        client = genai.Client(vertexai=True, project=project_id, location=location)
        clean_prompt = str(prompt).strip()
        
        # 0.2 temperature for deterministic security checks
        response = await client.aio.models.generate_content(
            model=model_name,
            contents=clean_prompt,
            config=types.GenerateContentConfig(
                temperature=0.2,
                max_output_tokens=2048,
                safety_settings=DEFAULT_SAFETY_SETTINGS
            )    
        )
        current_run_tokens = 0
        # --- 💰 TRACKE TOKEN USAGE ---
        if response.usage_metadata:
            usage = response.usage_metadata
            current_run_tokens = usage.total_token_count
            lifetime_tokens = update_and_get_grand_total(current_run_tokens)

            print(f"\n[💰 BILLING MODEL: {model_name}]")
            print(f"    -> This Request: {current_run_tokens} tokens")
            print(f"    -> LIFETIME ADK Usage: {lifetime_tokens} tokens\n")

        end_time = time.time()
        latency = (end_time - start_time) * 1000
        
        log_trace(
            model_name=model_name,
            prompt=prompt,
            response_text=response.text,
            tokens=current_run_tokens,
            latency_ms=latency
        )
        return response.text
    
    except Exception as e:
        error_msg = str(e)
        if "Safety" in error_msg or "blocked" in error_msg.lower():
            return " 🛡️GUARDRAIL TRIGGERED"
        return f"❌ Error calling {model_name}: {e}"

    
