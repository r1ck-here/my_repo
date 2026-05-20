# import os
# import uvicorn
# import vertexai
# from google.cloud import secretmanager
# from vertexai.preview.reasoning_engines import AdkApp

# def get_secret(project_id: str, secret_id: str, version_id: str = "latest") -> str:
#     client = secretmanager.SecretManagerServiceClient()
#     name = f"projects/{project_id}/secrets/{secret_id}/versions/{version_id}"
#     response = client.access_secret_version(request={"name": name})
#     return response.payload.data.decode("UTF-8")

# vertexai.init()

# project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
# if not project_id: raise ValueError("GOOGLE_CLOUD_PROJECT environment variable not set.")

# print(" Initializing Agent: Fetching API Keys from Secret Manager...")
# try:
# 	os.environ["ALPHA_VANTAGE_API_KEY"] = get_secret(project_id, "alpha-vantage-api-key")
# 	os.environ["FMP_API_KEYS"] = get_secret(project_id, "FMP_API_KEY")
# 	#os.environ["FINNHUB_API_KEY"] = get_secret(project_id, "FINNHUB_API_KEY")
# 	print("✅ API keys retrieved and set successfully.")
# except Exception as e:
# 	print(f"❌ FAILED to retrieve API keys from Secret Manager. Error: {e}")
# 	exit()
	
# app = AdkApp(agent=root_agent)

# if __name__ == "__main__":
# 	print(" Starting Financial Advisor Agent Server...")
# 	uvicorn.run(app, host="0.0.0.0", port=8080)


import os
import uvicorn
import vertexai
from dotenv import load_dotenv
# from google.cloud import secretmanager # Comment out for now if billing is an issue

# SET THIS TO TRUE FOR LOCAL TESTING
USE_LOCAL_ENV = True 

# Load .env file variables into os.environ
load_dotenv()

def get_secret(project_id: str, secret_id: str, version_id: str = "latest") -> str:
    """Fallback: checks local environment first, then Secret Manager."""
    if USE_LOCAL_ENV:
        # Standardize names: FMP_API_KEY in .env usually matches FMP_API_KEY secret name
        # For 'alpha-vantage-api-key', we look for the uppercase env version
        env_key = secret_id.replace("-", "_").upper()
        return os.getenv(env_key)
    
    # Original Secret Manager Logic
    from google.cloud import secretmanager
    client = secretmanager.SecretManagerServiceClient()
    name = f"projects/{project_id}/secrets/{secret_id}/versions/{version_id}"
    response = client.access_secret_version(request={"name": name})
    return response.payload.data.decode("UTF-8")

# Initialize Cloud Environment
project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
if not project_id: 
    raise ValueError("GOOGLE_CLOUD_PROJECT environment variable not set in .env or system.")

print("🚀 Initializing Agent: Fetching API Keys...")

try:
    # Use the helper to fetch keys
    os.environ["ALPHA_VANTAGE_API_KEY"] = get_secret(project_id, "alpha-vantage-api-key")
    os.environ["FMP_API_KEYS"] = get_secret(project_id, "FMP_API_KEY")
    
    if not os.environ["ALPHA_VANTAGE_API_KEY"] or not os.environ["FMP_API_KEYS"]:
        raise ValueError("Required API keys are empty. Check your .env file!")

    print("✅ API keys loaded successfully (Local Mode)." if USE_LOCAL_ENV else "✅ API keys retrieved from Secret Manager.")
except Exception as e:
    print(f"❌ FAILED to retrieve API keys. Error: {e}")
    exit()

# vertexai.init(project=project_id) # Ensure project is passed if needed
# app = AdkApp(agent=root_agent)

if __name__ == "__main__":
    print(" Starting Financial Advisor Agent Server...")
    # uvicorn.run(app, host="0.0.0.0", port=8080)