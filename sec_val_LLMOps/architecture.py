# architecture.py
from diagrams import Diagram, Cluster, Edge
from diagrams.onprem.client import User, Client
from diagrams.programming.language import Python, Bash
from diagrams.onprem.container import Docker
from diagrams.onprem.vcs import Git
from diagrams.onprem.network import Internet

# --- IMPORT GCP ---
from diagrams.gcp.ml import VertexAI, AIPlatform
from diagrams.gcp.storage import Storage
from diagrams.gcp.security import Iam
from diagrams.gcp.security import SecurityCommandCenter

# Official Google Cloud subtle gray background
graph_attributes = {
    "bgcolor":  "#F8F9FA",
    "pad": "1.0",           # increases outer canvas padding to let the whole image breathe
    "splines": "ortho",     # keeps the arrows at strict 90-degree right angles
    "nodesep": "1.5",       # doubled the horizontal space between nodes (in inches)
    "ranksep": "2.0",       # doubled the vertical space between clusters (in inches)             # 
    "dpi" : "300",          
    "fontsize": "32",
    "fontname": "Helvetica-Bold",
    "rankdir": "LR"
}

# Clean, modern text without breaking the internal icon scaling
node_attributres = {
    "fontname": "Helvetica",
    "fontsize": "14",
    "fontweight": "bold",
    "margin": "0.3"
}

with Diagram("Enterprise AI Security Evaluatot (LLMOps)\nSecurity Initiative by Patrick Royce", 
        show=False,
        outformat="png",
        filename="enterprise_adk_architecture",
        graph_attr=graph_attributes, 
        node_attr=node_attributres
    ):

    dev = User("Developer/ CI")
    web_sources = Internet("Online Securty Docs\n(Google, Spacelift)")

    with Cluster("MLOps & Security Governance"):
        sec_team = User("Security / Platform Team")
        evals = Python("run_evals.py\n(Continuous Evaluation Suite)")

    with Cluster("Google Cloud Platform",graph_attr={"margin":"40"}):
        gcs_bucket = Storage("GCS Bucket\n(Knowledge Base & Telemetry)")

        with Cluster("Vertex AI Brain"):
            safetly_shields = SecurityCommandCenter(
                "Vertex Safety Shields\n"
                "Dangerous: BLOCK_ONLY_HIGH\n"
                "HR Policies: BLOCK_MED_AND_ABOVE"
            )
            manager_model = VertexAI("Orchestrator Model")
            lite_model = VertexAI("Layer 2 Verifier\n(Gemini 2.5 Flash-Lite)")
            smart_model = VertexAI("Layer 3 Code Generator\n(Gemini 2.5 Flash)")

    # ------ THE ARCHITECTURAL FIX: Separating host from container ---  
    with Cluster("Local Host Machine",graph_attr={"margin":"40"}):
        wrapper = Bash("Wrapper & Makefile\n(OS/Auth Auto-Detect)")
        gcp_creds = Iam("Local GCP Credentials\n(~/.config/gcloud)")
        Host_workspace = Git("Local Workspace\n(Target Codebase)")
        docker_engine = Docker("Docker Engine\n(Builds & Runs Image)")

        browser = Client("Web Browser\n(localhost:8501)")

    with Cluster("🐋 Stateless Docker Container (:ro mounts)",graph_attr={"margin":"40"}):
        streamlit_ui = Python("chat_ui.py\n(Streamlit Web Server)")
        
        orchestrator = AIPlatform("SecurityOrchestrator\n(Google ADK Llmagent)")

        with Cluster("FunctionTools (Agent Capabilities)"):
            ingest_tool = Python("ingest_knowledge.py\n(Web Scrapper)")
            rag_tool = Python("security_rag.py\n(BM25 & MMR in RAM)")

            l1_scanner = Python("Layer 1: scanner_tools.py\n[Extraction] Regex Snipers: Quotes, ENV, YAML, Comments\n[Validation] Math Engine: Shannon Entropy & Markov Chains\n[Filtering] Context Shields: False-Positive Buncer)")
            l2_tool = Python("Layer 2: verifier_tools.py\n(Prompt Formatter)")
            l3_tool = Python("Layer 3: remediation_tools.py\n[Content Detective] Workspace Scan\n[Dual-Payload] Template Injector")

            telemetry = Python("SOC Telemetry Broker: model_client.py\n(Token & Trace Logger)")


    # ---- Exact wiring ---

    # 1. Knowledge Ingestion(Data flows strictly Web -> Tool -> GCS)
    web_sources >> Edge(label="Scrape & Compress HTML", color="darkblue") >> ingest_tool
    ingest_tool >> Edge(label="Upload Knowledge base to GCS", color="darkblue") >> gcs_bucket

    # 2. Boot Sequence
    dev >> wrapper
    wrapper >> Edge(label="1. Validates IAM Identity", color="darkred", fontcolor="darkred") >> gcp_creds

    # The volume mount (run_docker)
    gcp_creds >> Edge(label="2. Mounts Credentials (:ro)", color="black",constraint="true") >> docker_engine
    wrapper >> Edge(label="3. Mounts Workspace to /scan_target/ (:ro)", color="black") >> Host_workspace
    Host_workspace >> Edge(label="Pass-through", style="dotted") >> docker_engine

    #execution
    docker_engine >> Edge(label="Executes 'make run-docker'", color="black") >> streamlit_ui

    # user interacts with the UI via mapped port
    dev >> Edge(label="Opens Dashboard", color="blue") >> browser
    browser >> Edge(label="Port 8501", color="blue") >> streamlit_ui

    # streamlit triggers the ADK runner
    streamlit_ui >> Edge(label="runner.run(user_input)", color="darkblue") >> orchestrator

    # connecting the code to the scanner
    Host_workspace >> Edge(label="Read-Only Scan", color="gray", style = "dashed") >> l1_scanner

    # 3. orchestration
    orchestrator >> Edge(label="Agent Planning", color="darkblue") >> manager_model

    # 4. execution: layer 1
    orchestrator >> Edge(label="Call Tool") >> l1_scanner
    l1_scanner >> Edge(label="Mathematically Verified Secrets", color="darkred", fontcolor="darkred") >> l2_tool

    # 5. execution
    orchestrator >> Edge(label="Call Tool") >> l2_tool
    l2_tool >> Edge(label="Fetch Context") >> rag_tool
    rag_tool << Edge(label="Load into RAM", style="dashed") << gcs_bucket

    # traffic goes through the shield
    l2_tool >> Edge(label="Prompt + RAG Context", color="darkorange", fontcolor="darkorange") >> safetly_shields
    safetly_shields >> lite_model

    # 6. execution: layer 3
    l3_tool << Edge(label="Go/No-Go Signature\n(Triggers Fix)", color="darkorange") << lite_model
    orchestrator >> Edge(label="Call Tool") >> l3_tool

    # raw code bypassed layer 2 entrierly:
    l1_scanner >> Edge(label="Raw Code Syntax\n(Root Agent Memory)", color="purple", style="dashed", penwidth="2.0") >> l3_tool

    # the context detection scans
    Host_workspace >> Edge(label="Language Detection Scan", color="purple", style="dotted") >> l3_tool
    
    # traffic goes through the shield
    l3_tool >> Edge(label="Violation + Code Templates", color="darkgreen", fontcolor="darkgreen") >> safetly_shields
    safetly_shields >> smart_model

    # 7. Output & telemetry
    streamlit_ui << Edge(label="Secure Remediation Code", color="darkgreen", fontcolor="darkgreen", constraints="false") << smart_model

    # streamlit renders it to the users browser & downloads the request
    browser << Edge(label="Renders UI & Downloads .MD Report", color="darkgreen", pendwidth="2.0") << streamlit_ui

    # telemetry flow
    telemetry << Edge(label="dotted", color="gray") << lite_model
    telemetry << Edge(label="dotted", color="gray") << smart_model
    telemetry >> Edge(label="Stream SOC Telemetry & FinOps TXT", style="dotted", color="gray", constraint="false") >> gcs_bucket

    # 8. MLOps & continuous evaluation (NIST AI RMF)
    sec_team >> Edge(label="Triggers Benchmark", color="purple") >> evals
    evals >> Edge(label="Fires Async Golden Dataset", color="purple", style="dashed") >> safetly_shields
    safetly_shields >> Edge(label="dashed", color="purple") >> lite_model

