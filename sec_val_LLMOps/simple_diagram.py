from diagrams import Diagram, Cluster, Edge
from diagrams.onprem.container import Docker
from diagrams.programming.language import Python
from diagrams.gcp.ml import VertexAI
from diagrams.gcp.storage import Storage
from diagrams.gcp.security import SecurityCommandCenter
from diagrams.onprem.network import Internet
from diagrams.onprem.client import Client


# clean-ppt styliing
graph_attr = {
    "bgcolor":  "#FFFFFF",
    "pad": "0.5",
    "fondsize": "28",
    "fontname": "Helvetica-Bold",
    "rankdir": "LR",
    "splines": "ortho",
    "randsep": "0.8",
    "nodesep": "0.8"
}

node_attr = {
    "fontname": "Helvetica-Bold",
    "fontsize": "14",
    "margin": "0.4"
}

with Diagram("Security Validator(LLMOps): Bird's Eye View", show=False, outformat="png", filename="high_level_diagram", graph_attr=graph_attr, node_attr=node_attr):

    #1. the entry point cluster (added deliverable artifact node)
    with Cluster("User Application Interface"):
        web_ui = Docker("Local Web UI\n(Streamlit Container)")
        final_report_artifact = Client("🔻Local Artifact\n(Final_Report.md)") 

    # 2. The math sieve
    with Cluster("The Local Sieve (Drops 99.5% of Noise)"):
        layer_1 = Python("Layer 1: Math Engine\n(Regex + Entropy Normalization)")

    # 3. the AI brain
    with Cluster("The Cloud AI (Expert Consultant)"):
        layer_2 = VertexAI("Layer 2: AI Verification\n(Gemini 2.5 Flash-Lite)")
        layer_3 = VertexAI("Layer 3: Secure Code Gen\n(Gemini 2.5 Flash)")

    # the RAG
    with Cluster("Automated Knowledge Pipeline", graph_attr={"bgcolor": "#F8FAFC"}):
        web_source = Internet("🌐 Online Securty Docs\n(Google Cloud / Spacelift)")
        rag_rules = Storage("Auto-Updating RAG\n(GCS Bucket)",
                            width="3.0",
                            height="2.0"
                            )

    with Cluster("Governance & Observability", graph_attr={"bgcolor": "#F0Fdf4"}): #light green
        gov_node = SecurityCommandCenter(
            "      Guardrails & Telemetry      \n(Compliance, Evals, FinOps)",
            width="3.0",
            height="4.0"
        )

    # interactive-story-flow

    # code goes in
    web_ui >> Edge(xlabel="1. Raw Codebase\n(Millions of lines)", color="black", penwidth="2.0") >> layer_1

    # math finds it
    layer_1 >> Edge(label="2. Verified Secrets\n(Only ~10 lines)", color="darkred", fontcolor="darkred", penwidth="3.0",  minlen="2") >> layer_2

    # RAG
    web_source >> Edge(label="Monthly Sync", color="gray", style="dotted", penwidth="2.0") >> rag_rules
    rag_rules >> Edge(label="Injects Security Policies", color="blue", style="dashed") >> layer_2

    # 3. layer 2 hands report BACK to UI
    layer_2 >> Edge(label="3. Final Security Report\n(Displays Violations)", color="darkred", fontcolor="darkred", penwidth="2.0") >> web_ui

    # 5. user triggers layer 3
    web_ui >> Edge(xlabel="5. User enters 'code'\n(Requests Remediation)", color="darkorange", fontcolor="darkorange", penwidth="2.0", minlen="2") >> layer_3

    # 6. root agent memory handoff
    layer_1 >> Edge(label="6. Raw Code Syntax\n(Direct Payload)", color="purple", fontcolor="purple", style="dashed",penwidth="2.0") >> layer_3

    # 7. AI generates fix & sends to UI
    polyglot_label = (
        "7. Verified Security Fixes\n"
        "[Python][Go][C#][Terraform]\n"
        "[Ruby][Javascript][PHP][Shell]"
    )
    layer_3 >> Edge(xlabel=polyglot_label, color="darkgreen", fontcolor="darkgreen", penwidth="3.0") >> web_ui

    # 4. user downloads the final report locally
    web_ui >> Edge(label="4. 1-Click Compliance Export", color="darkgreen", fontcolor="darkgreen", penwidth="3.0") >> final_report_artifact

    # tying the governance node visually under the flow
    layer_2 - Edge(style="dotted", color="gray", penwidth="1.0", tailport="s", headport="n") - gov_node
    layer_3 - Edge(style="dotted", color="gray", penwidth="1.0", tailport="s", headport="n") - gov_node