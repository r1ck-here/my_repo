# security_validator/agent.py
import os
from dotenv import load_dotenv

from google.adk.agents import LlmAgent
from google.adk.tools import FunctionTool
from google.adk.planners import BuiltInPlanner
from google.genai.types import ThinkingConfig

from . import prompt
from .tools import scanner_tools, verifier_tools, remediation_tools, security_rag, ingest_knowledge

load_dotenv()
ORCHESTRATOR_MODEL = os.getenv("MODEL_SMART", "model_not_defined")

root_agent = LlmAgent(
    model=ORCHESTRATOR_MODEL,
    name="SecurityOrchestrator",
    instruction=prompt.ARCHITECT_INSTRUCTIONS,
    planner=BuiltInPlanner(thinking_config=ThinkingConfig(include_thoughts=False)),
    tools=[
        # Layer 1: Scan & Filter
        FunctionTool(func=scanner_tools.scan_codebase_layer1),

        # Layer 2: Verify against Policy
        FunctionTool(func=verifier_tools.verify_risk_layer2),

        # Layer 3: Generate Code
        FunctionTool(func=remediation_tools.generate_fix_layer3),

        # Knowledge management
        FunctionTool(func=security_rag.consult_knowledge_base),
        FunctionTool(func=ingest_knowledge.refresh_knowledge_base),

    ]
)

