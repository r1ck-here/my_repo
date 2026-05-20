#security_validator/tools/verifier_tools.py
import re
import os
from .model_client import call_model_async
from .security_rag import consult_knowledge_base
from .. import prompt


async def verify_risk_layer2(candidate_finding: str) -> str:
    """
    LAYER 2:
    1. Takes a specific candidate from Layer 1.
    2. Cleans the input to query the RAG accurately.
    3. Uses Gemini to confirm if this violates a policy.
    """
    if os.getenv("DEBUG", "FALSE").upper() == "TRUE":
        print(f"DEBUG: 🛡️ Layer 2 Verifying: {candidate_finding[:40]}...")

    # 1. Clean Data Extraction (the fix)
    key_match = re.search(r'Key:\s*([A-Za-z0-9)]+)', candidate_finding)
    clean_key_name = key_match.group(1).lower() if key_match else "secret"

    # 2. Query the Optimized RAG
    rag_context = consult_knowledge_base(clean_key_name)

    # 3. Verify with LLM (Optimized Prompt)
    formatted_prompt = prompt.LAYER2_VERIFY_PROMPT.format(
        candidate_finding=candidate_finding,
        rag_context=rag_context
    )

    return await call_model_async("STD", formatted_prompt)