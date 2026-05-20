# security_validator/tools/security_rag.py
import os
import re
import math
from collections import Counter
from config_loader import RemoteConfig

# Triggers the 0.5 second dowload to RAM
knowledgebase_text, prompts = RemoteConfig.load_from_gcs()

# Now, read prompts.yaml from dictionary
layer_1_prompts = prompts.get("LAYER1_FILTER_PROMPT")

# KNOWLEDGE_PATH = "knowledge/knowledge_base.txt"

# --- GOLDEN PATTERNS  ----
GOLDEN_PATTERNS = {
    "service_account": """
    --- GOLDEN PATTERN: SERVICE ACCOUNT ---
    Best Practice: Do not download keys. User IAM bindings.
    Code:
    module "service_accounts" {
        source        = "terraform-google-modules/service-accounts/google"
        project_id    = var.project_id
        names         = ["my-sa"]
        project_roles = ["${var.project_id}=>roles/viewer"]
    }
    """,
    "secret_manager": """
    --- GOLDEN PATTERN: SECRET MANAGER ---
    Source: Google Cloud Security Foundation
    Best Practice: Store secrets in GSM, access via data source.
    Code (Terraform):
    data "google_secret_manager_secret_version" "db_pass: {
        secret = "database-password"
    }
    """    
}

def tokenize(text: str) -> list:
    """Converts text to a lowecase list of alphanumeric words."""
    words = re.findall(r'\b\w+\b', text.lower())
    stop_words = {"how", "do", "i", "a", "an", "the", "to", "of", "in", "on", "is", "for", "with", "and", "or",}
    return [w for w in words if w not in stop_words]

def calculate_jaccard(set1: set, set2: set) -> float:
    """Caculates pure similarirty between two sets of words(0.0 to 1.0)"""
    if not set1 and not set2: return 0.0
    return len(set1.intersection(set2)) / len(set1.union(set2))

def load_local_knowledge_from_ram(memory_text: str) -> list:
    """Processes the GCS text directly from RAM, zero disk I/O"""
    if not memory_text: 
        return []
    # split the raw string into lines and filter out tiny/empty lines
    return [line.strip() for line in memory_text.splitlines() if len(line.strip()) > 10]

# --- BM25 SCORING ENGINE ---
def rank_with_bm25(query_tokens: list, corpus_lines: list) -> list:
    """
    Ranks all lines using the BM25 algorithm.
    Factors in the Term Frequency (TF), Inverse Document Frequency(IDF) and Document Length.
    """
    if not query_tokens or not corpus_lines: return []

    N = len(corpus_lines)
    corpus_tokenized = [tokenize(line) for line in corpus_lines]

    # Calculate Average Document Length (avgdl)
    avgdl = sum(len(doc) for doc in corpus_tokenized) / N if N else 1
    k1 = 1.5 # Term frequency saturation parameter
    b = 0.75 # Length normalization parameter

    # Pre-compute Document Frquencies (How many lines contain word X?)
    df = Counter()
    for doc in corpus_tokenized:
        for token in set(doc):
            df[token] += 1

    scored_candidates = []

    for i, doc_tokens in enumerate(corpus_tokenized):
        doc_len = len(doc_tokens)
        score = 0.0
        term_freqs = Counter(doc_tokens)

        for q in query_tokens:
            if q not in term_freqs: continue
            
            # 1. IDF (Rarity of the word across all lines)
            nq = df[q]
            idf = math.log(((N - nq + 0.5) / (nq + 0.5)) + 1.0)

            # 2. Term Frequency & Length Normalization
            tf = term_freqs[q]
            numerator = tf * (k1 + 1)
            denominator = tf + k1 * (1 - b + b * (doc_len / avgdl))

            score += idf + (numerator / denominator)

        if score > 0:
            scored_candidates.append((score, set(doc_tokens), corpus_lines[i]))

    return scored_candidates

# --- MMR DIVERSITY ENGINE ---
def select_with_mmr(candidates: list, top_k: int = 3, lambda_param: float = 0.7) -> list:
    """
    Applies Maximal Marginal Relevance (MMR) to prevent duplicate context.
    lambda_param: 1.0 = Pure relevance (ignore diversity), 0.0 = Pure diversity(ignore relevance).
    0.7 is the industry sweet spot.
    """
    if not candidates: return []

    # Sort by initial BM25 score
    candidates.sort(key=lambda x: x[0], reverse=True)

    # Normalize BM25 scores to [0.0 - 1.0] so they can be mathematically compared to Jaccard similarity 
    max_bm25 = candidates[0][0]
    normalized_candidates = [
        (score / max_bm25 if max_bm25 > 0 else 0, tokens, text)
        for score, tokens, text in candidates
    ]

    selected = [normalized_candidates.pop(0)]

    while len(selected) < top_k and normalized_candidates:
        best_mmr_score = -float('inf')
        best_idx = -1

        for i, (norm_bm25, cand_tokens, cand_text) in enumerate(normalized_candidates):
            max_sim_to_selected = max(calculate_jaccard(cand_tokens, sel[1]) for sel in selected)

            mmr_score = (lambda_param * norm_bm25) - ((1 - lambda_param) * max_sim_to_selected)

            if mmr_score > best_mmr_score:
                best_mmr_score = mmr_score
                best_idx = i

        selected.append(normalized_candidates.pop(best_idx))

    return [item[2] for item in selected]

# --- MAIN RAG INTERFACE ---
def consult_knowledge_base(query: str) -> str:
    """
    Retrives content using BM25 and refines it using MMR.
    """
    results = []
    query_tokens = tokenize(query)
    query_set = set(query_tokens)

    # 1. Check Golden Patterns (bypass algorithms for hardcoded rules)
    if query_set.intersection({"service", "account", "key"}):
        results.append(GOLDEN_PATTERNS["service_account"])
    if query_set.intersection({"secret", "passwrod", "credential"}):
        results.append(GOLDEN_PATTERNS["secret_manager"])

    # 2. Check Architecture Framework
    lines = load_local_knowledge_from_ram(knowledgebase_text)
    if lines:
        # Step A: Store all lines automatically (BM25)
        bm25_candidates = rank_with_bm25(query_tokens, lines)

        # Step B: Filter out redundancy and pick the top 3 (MMR)
        top_3_hits = select_with_mmr(bm25_candidates, top_k=3)

        if top_3_hits:
            results.append("--- ARCHITECTURE FRAMEWORK GUIDELINES ---\n" + "\n".join(top_3_hits))

        if not results:
            return (
                "No specific blueprint found." 
                "CRITICAL INSTRUCTION: Standard configuration variables (PROJECT_IDs, URLs, "
                "boolean flags like DEBUG_MODE, environment names) are SAFE. "
                "Only flag actual authentication credentials (password, API Keys, tokens) AS VIOLATIONS. "
                "HOWEVER, if a Key contains the exact tag '(Symbol Heuristic)', Layer 1 has mathematically "
                "proven the value is a highly obfuscated secret. You MUST flag any '(Symbol Heuristic)' "
                "findings as HIGH RISK VIOLATIONS, even if the variable name looks safe" 
            )
        
    return "\n\n".join(results)
