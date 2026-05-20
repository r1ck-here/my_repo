# config_loader.py
import yaml
import os
from google.cloud import storage
from datetime import datetime, timezone


class RemoteConfig:
    _instance_loaded = False
    knowledgebase_text = ""
    prompts = {}

    @classmethod
    def load_from_gcs(cls):
        """Strict prerequisite with Self-Healing GCS bootstrapping."""
        if not cls._instance_loaded:
            print("☁️ Validating Enterprise prerequisites in Google Cloud Storage...")
            
            raw_bucket = os.getenv("GCS_BUCKET")
            if not raw_bucket:
                raise ValueError("🚨 FATAL ERROR: GCS_BUCKET environment variable is missing!")
            
            #strip the invisible spaces & quotes
            bucket_name = raw_bucket.strip().strip('\'"')

            client = storage.Client()
            bucket = client.bucket(bucket_name)

             # =========================================
            # 0. AUTO-BOOTING: PROMPTS.YAML
            # =========================================
            if not bucket.exists():
                print(f"⚠️ [Bootstrap] Bucket '{bucket_name}' not found! creating it now...")
                location = os.getenv("GOOGLE_CLOUD_LOCATION", "location_unavailable")
                bucket = client.create_bucket(bucket_name, location=location)
                print(f"✅ [Bootstrap] Successfully created bucket '{bucket_name}' in '{location}'")
  

            # =========================================
            # 1. AUTO-BOOTING: PROMPTS.YAML
            # =========================================
            prompts_blob = bucket.blob("SECURITY_VALIDATOR/prompts.yaml")
            if not prompts_blob.exists():
                print("⚠️ [Bootstrap] prompts.yaml not found in GCS. Auto-uploading local defaults...")

                # the local path where the Docker container holds the file
                local_prompt = "security_validator/prompts.yaml"
                
                if os.path.exists(local_prompt):
                    prompts_blob.upload_from_filename(local_prompt)
                    print("✅ [Bootstrap] Successfully uploaded prompts.yaml to GCS")
                else:
                    raise FileNotFoundError(f"🚨 FATAL: Could not locate {local_prompt} to upload!")
                
            cls.prompts = yaml.safe_load(prompts_blob.download_as_text())

            # =========================================
            # 2. AUTO-BOOTING: THE RAG KNOWLEDGE BASE
            # =========================================
            possible_rag_paths = [
                "SECURITY_VALIDATOR/RAG/knowledge_base.txt",
                "SECURITY_VALIDATOR/RAG/rag.txt",
                "SECURITY_VALIDATOR/RAG/famework.txt"
            ]

            kb_blob = None
            for path in possible_rag_paths:
                #temp_blob = bucket.blob(path)
                temp_blob = bucket.get_blob(path)
                #if temp_blob.exists():
                if temp_blob is not None:
                    kb_blob = temp_blob
                    print(f"🔍 Found Knowledge Base at {path}")
                    break

            needs_update = False

            if not kb_blob:
                print("⚠️ [Bootstrap] RAG framework not found in GCS. Auto-generating now...")
                needs_update = True
            else:
                # THE 30-DAY MATH
                last_updated = kb_blob.updated
                now = datetime.now(timezone.utc)
                age_days = (now - last_updated).days

                if age_days >= 30:
                    print(f"🔁 [Self-healing] RAG Framework is {age_days} days old. Auto-refreshing from onliine sources...")
                    needs_update = True
                else:
                    print(f"🛡️ [Cache] RAG framework is fresh ({age_days} days old). Skipping web-scrape.")
        
            # Trigger the scrapper if RAG missing or old!
            # if not kb_blob:
            if needs_update:
                print("⚠️ [Bootstrap] Initializing knowledge ingestion (this takes ~5 seconds)...")

                # Import dynamically to avoid circular dependency issues at boot
                from security_validator.tools.ingest_knowledge import refresh_knowledge_base

                # Force the scrape and upload to GCS
                refresh_knowledge_base(force=True)

                # Point exactly to where ingest_knowledge.py just saved it
                kb_blob = bucket.blob("SECURITY_VALIDATOR/RAG/knowledge_base.txt")

                # Final safety check
                if not kb_blob.exists():
                    raise FileNotFoundError("🚨 FATAL: Auto-generation failed. Could you find knowedge_base.txt in GCS after refesh?")
                
                print("✅ [Bootstrap] Successfully auto-generated RAG framework in GCS")

            cls.knowledgebase_text = kb_blob.download_as_text()
            
            cls._instance_loaded = True
            print("✅ All prerequisites met. In-memory configuration loaded successfully")
            
        return cls.knowledgebase_text, cls.prompts