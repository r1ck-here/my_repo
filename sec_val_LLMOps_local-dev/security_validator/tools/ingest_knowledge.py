# security_validator/tools/ingest_knowledge.py
import requests
import os
import re
import time
from bs4 import BeautifulSoup
from datetime import datetime, timezone
from google.cloud import storage
from dotenv import load_dotenv

load_dotenv()

# --- GCS CONFIGURATION ---
BUCKET_NAME = os.getenv("GCS_BUCKET")
if not BUCKET_NAME:
    raise ValueError("🚨CRITICAL: GCS_BUCKET environment variable is missing!")

BLOB_PATH = "SECURITY_VALIDATOR/RAG/knowledge_base.txt"


SOURCES = {
    # 1. General Security
    "Security, Privacy & Compliance pillar": "https://cloud.google.com/architecture/framework/security/printable",
    # 2. Terraform/IaC Best practices (Spacelift)
    "Terraform Best practices": "https://spacelift.io/blog/terraform-best-practices"
}

def compress_text(html_text: str) -> str:
    """
    Cleaning for Machine Efficiency (Chunking):
    Uses BeautifulSoup to intelligently extract the main article content
    and destroy any noisy website menus, header and footers.
    """
    # 1. Parse the HTML structure
    soup = BeautifulSoup(html_text, 'html.parser')

    # 2. Rip out the noise tags(navigation, footers, headers, sidebars, scripts, styles)
    for noise in soup(['nav', 'footer', 'header', 'aside', 'script', 'style']):
        noise.decompose()

    # 3. Target ONLY the main article container(fallback to body if needed)
    main_content = soup.find('main') or soup.find('article') or soup.body
    if not main_content:
        return ""

    # 4. Extract the clean text, seperating blocks with newlines
    text = main_content.get_text(separator='\n')

    # 5. Force sentence breaks(Turn periods followed by space into newlines)
    text = re.sub(r'\.\s+', '.\n', text)

    # 6. Clean up excessive blank lines and tiny fragments (keep lines > 10 chars)
    lines = [line.strip() for line in text.split('\n') if len(line.strip()) > 10]

    return '\n'.join(lines)


def get_new_knowledge_content() -> str:
    """
    Downloads, cleans and returns the knowledge base as a string.
    Zero local disk I/O.
    """
    print(f"🚀 Ingesting & Compressing Knowledge from web sources...")
    combined_text = ""

    for name, url in SOURCES.items():
        try:
            print(f"Fetching: {name}...")
            # Adding user-agent to prevent blocks from websites (like Spacelift)
            headers = {'User-Agent': 'Mozilla/5.0 (SecurityValidator Bot 1.0)'}
            response = requests.get(url, headers=headers, timeout=10)

            if response.status_code == 200:
                clean_text = compress_text(response.text)
                compressed = clean_text[:50000]
                combined_text += f"\n=== SOURCE: {name} ===\n{compressed}\n"
            else:
                print(f"⚠️ Failed: {name} (Status: {response.status_code})")
        except Exception as e:
            print(f"❌ Error fetching {name}: {e}")

    if not combined_text:
        raise ValueError("No content was fetched from the sources.")
    
    return combined_text
    
def refresh_knowledge_base(force=False) -> str:
    """
    Check the GCS file age and updates it if it's older than 30 days(or if forced).
    """
    try:
        client = storage.Client()
        bucket = client.bucket(BUCKET_NAME)

        existing_blob = bucket.get_blob(BLOB_PATH)

        # 1. check the 30 day timer
        if not force and existing_blob is not None:
            # 🚨 Check if file is empty!
            if existing_blob.size == 0:
                print("⚠️ GCS Knowledge base is empty(0 bytes) Immediate update triggered")
            else:
                # Check file age
                last_updated = existing_blob.updated
                now = datetime.now(timezone.utc)
                age_days = (now - last_updated).days

                if age_days < 30:
                    return f"🛡️ GCS Knowledge base is still fresh ({age_days} days old). Skipping refresh."
                else:
                    print(f"⚠️ GCS Knowledge base is {age_days} days old. Routine update triggered...") 

        # 2. fetch the new content
        print("☁️ Fetching latest security policies from internal sources...")
        new_content = get_new_knowledge_content()

        # 3. push to GCS(force UTF-8)
        print("☁️ Pushing updated knowledge base to GCS...")
        upload_blob = bucket.blob(BLOB_PATH)
        upload_blob.upload_from_string(
            new_content.encode('utf-8'),
            content_type="text/plain; charset=utf-8"
        )

        return f"✅ Successfully updated {BLOB_PATH} in GCS"
    
    except Exception as e:
        return f"❌ Failed to update GCS knowledge base: {e}"
    
if __name__ == "__main__":
# triggered by 'make refresh'
    print(refresh_knowledge_base(force=False))