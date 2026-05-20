import os
import re
import math
import shutil
import tempfile
import subprocess
from .model_client import call_model
from .. import prompt
from collections import Counter

# --- 1. SYMBOL & MATH ENGINE ---
def fast_symbol_check(text: str) -> bool:
    """
    Fast-Path Heuristic: Quickly checks if a string contains 2 or more password-like symbols.
    Ignores standard punctuation to keep the scanner running at maximum speed.
    """
    special_chars = re.findall(r'[!@#$%^&*()+=\[\]{}|~?<>]', text)
    return len(special_chars) >= 2


# --- MATH & MARKOV ENGINE ---
def shannon_entropy(data):
    """Calculates character randomness."""
    if not data: return 0
    entropy = 0
    length = len(data)

    # read one time, all characters
    frequencies = Counter(data)

    for count in frequencies.values():
        p_x = count / length
        entropy += - p_x*math.log(p_x, 2)

    return entropy

def markov_transition_score(text):
    """
    Evaluates probability of character transitions.
    English words transition smoothly. Base64 secrets bounce wildly between
    lowercase, UPPERCASE, and digits. High score = Machine Generated.
    """
    if len(text) < 2: return 0
    chaotic_transitions = 0
    for i in range(len(text) -1):
        c1, c2 = text[i], text[i+1]
        # Flag unnatural transitions (like, 'a'->'Z', 'b'->'4')
        if  (c1.islower() and c2.isupper()) or \
            (c1.isalpha() and c2.isdigit()) or \
            (c1.isdigit() and c2.isalpha()):
             chaotic_transitions += 1      
    return chaotic_transitions / (len(text) -1)

# 2. --- EARLY SHIELDS & CONTEXT FILTERS --- 
def is_harmless_key(key_str: str) -> bool:
    k = key_str.lower() ##<- strip()
    harmless_keywords = {
        'color', 'bgcolor', 'font', 'padding', 'margin', 'url', 'href', 'path', 'dir', 'file',
        'type', 'format', 'append', 'print', 'logger', 'parts', 'client', 'name', 'id', 'query',
        'result', 'table', 'zone', 'entity', 'parent', 't_idx', 'd_idx', 'p_idx', 'index', 'score',
        'df', 'summary', 'price', 'history', 'metrics', 'statment', 'sheet',
        'cabundle', 'public_key', 'cert_data', 'certificate', 'signature', 'private_key',
        'ps', 'pe', 'ratio', 'cap', 'market', 'trailing', 'financials'
    }
   
    parts = [p.lower() for p in re.split(r'[-_]|(?=[A-Z)', k) if p]

    return all(part in harmless_keywords for part in parts)

# 4. --- SAFETY CHECKS ---
def is_safe_value(value: str) -> bool:
    """Returns True if the string is definitely safe (Semantic ID)."""
    orig_val = value.strip().strip('\'"')
    val = orig_val.lower()

    # ignore string formatting templates (go/python/C)
    if '%s' in val or '%d' in val or '{}' in val: return True
    if val.count('%') >= 2: return True

    # strict CSS Hex color principle
    hex_pattern = r'^#([A-Fa-f0-9]{3}|[A-Fa-f0-9]{4}|[A-Fa-f0-9]{6}|[A-Fa-f0-9]{8})[;<>\'"\s]*$'
    if re.match(hex_pattern, val): return True

    # 1. Obvious Non-Secrets
    if val in ['true', 'false', '0', '1', 'yes', 'no', 'null','undefined','none']: return True
    if val.startswith('/') or val.startswith('./') or val.startswith('http'): return True # paths
    if val.isdigit(): return True # numbers

    if val.startswith('f"') or val.startswith("f'") or val.startswith('f{'): return True

    # safe word shield
    safe_words = ['localhost','utf-8','application/json','test/html','schema','default']
    if any(safe_word in val for safe_word in safe_words): return True

    if '**' in val or '\\n' in val or '\n' in val: return True
    
    exact_code_patterns = [r'[a-z0-9_]', r'(?i)', r'\b', r'\s', r'\d', r'(?:']
    if any(pattern in val for pattern in exact_code_patterns): return True

    if val.count(' ') > 2: return True

    if re.match(r'^[a-z0-9]+(-[a-z0-9]+)+$', val): return True
    if re.match(r'^[a-z0-9]+(_[a-z0-9]+)+$', val): return True
    if re.match(r'^[a-z]+$', val): return True
    if re.match(r'^project-[0-9]{6,}$', val): return True

    code_keywords = ['get_secret', 'os.environ', 'sys.getenv', 'secretmanager', 'client.', 'logging.', 'var.']
    if any(k in val for k in code_keywords): return True

    if val.isalpha(): return True
    if re.match(r'^#[0-9a-f]{3,8}$',val): return True
    if '.' in val and re.match(r'^[a-z0-9_]+(\.[a-z0-9_]+)+$', val): return True
    if re.match(r'^[a-z_][a-z0-9_]*\(', val): return True
    if '<' in val or '>' in val: return True

    # 🛡️ NEW EDGE-CASE SHIELD
    if val.startswith('arn:'): return True
    if 'sha256:' in val or 'sha512:' in val: return True
    if val.startswith('pk_live_') or val.startswith('pk_test_'): return True #stripe public keys

    file_extensions = (
        '.txt', '.json', '.yaml', '.yml', '.md', '.csv', '.py', '.html', '.css',
        '.js', '.jsx', '.ts', '.tsx', '.xml', '.log', '.sh', '.bash', '.zsh', '.cfg', '.ini',
        '.toml', '.tf', '.go', '.java', '.cpp', '.c', '.h', '.rb', '.php', '.cs',
        '.swift', '.kt', '.rs', '.dart', '.sql', '.graphql', '.gql', '.dockerfile',
        '.png', '.jpg', '.jpeg', '.gif', '.svg', '.ico', '.webp', '.pdf', '.doc', '.docx',
        '.xls', '.xlsx', '.ppt', '.pptx', '.pdf', '.zip', '.tar', '.gz', '.rar', '.7z', '.pem', '.crt'
    )
    if val.endswith(file_extensions): return True
    return False

def passes_split_check(text: str) -> bool:
    if re.match(r'^[a-zA-Z0-9]+(/[a-zA-Z0-9]+)+$', text):
        return True
    parts = re.split(r'[\/\*\n\\]+', text)
    if len(parts) <= 1: return True
    for part in parts:
        if len(part) >= 4 and shannon_entropy(part) >= 2.5:
            return True
    return False

# 3. ---  THE REGEX MIDDLEMAN & NORMALIZATION ---
def is_likely_secret_format(text: str) -> bool:
    if len(text) < 7 or len(text) > 100: return False

    if any(char in text for char in ['(', ')', '[', ']', '{', '}', '.', ':']): return False
    if text.isalpha(): return False
    if re.match(r'^[a-z_]+$', text): return False
    
    if re.match(r'^[0-9a-fA-F]{16,64}$', text): return True
    if re.match(r'^[0-9A-Z0-9_-]{7,100}$', text):
        if any(c.isdigit() for c in text): return True
        if any(c.isupper() for c in text): return True
        if any(c.islower() for c in text): return True

    if fast_symbol_check(text): return True
    return False

def normalize_for_math(text: str) -> str:
    clean = re.sub(r'^[fbr]?[\'"]', '', text)
    clean = clean.strip('\'"`.,;()[]{}')
    return clean

# --- 4. GIT PARSERS ---
def _parse_github_url(url: str):
    if "/tree/" in url:
        parts = url.split("/tree/")
        branch_and_path = parts[1].split("/", 1)
        sub_path = branch_and_path[1] if len(branch_and_path) > 1 else ""
        return parts[0], branch_and_path[0], sub_path
    return url, "main", ""

def _parse_gitlab_url(url: str):
    for seperator in ["/-/tree/","/-/blob/"]:
        if seperator in url:
            parts = url.split(seperator)
            branch_and_path = parts[1].split("/", 1)
            sub_path = branch_and_path[1] if len(branch_and_path) > 1 else ""
            return parts[0], branch_and_path[0], sub_path
    return url, "main", ""

def _parse_bitbucket_url(url: str):
    if "/src/" in url:
        parts = url.split("/src/")
        branch_and_path = parts[1].split("/", 1)
        sub_path = branch_and_path[1] if len(branch_and_path) > 1 else ""
        return parts[0], branch_and_path[0], sub_path
    return url, "master", ""

def _parse_google_ssm_url(url: str):
    if "/+/" in url:
        parts = url.split("/+/")
        branch_and_path = parts[1].split("/", 1)
        sub_path = branch_and_path[1] if len(branch_and_path) > 1 else ""
        return parts[0], branch_and_path[0], sub_path
    
    # if its just a standard clone URL without a specific sub-folder
    return url, "main", ""

# --- THE UNIVERSAL ROUTER ---
def _parse_repo_url(url: str):
    """Detects the Git platform and routes to the correct parser."""
    if url.endswith(".git"):
        url = url[:-4]

    # route based on domain or URL structure
    if "gitlab.com" in url or "/-/" in url:
        return _parse_gitlab_url(url)
    elif "bitbucket" in url or "/src/" in url:
        return _parse_bitbucket_url(url)
    elif "sourcemanager.dev" in url or "source.developers.google.com" in url or "/+/" in url:
        return _parse_google_ssm_url(url)
    elif "github.com" in url or "/tree/" in url:
        return _parse_github_url(url)
    else:
        # 🛡️ GENERIC FALLBACK
        return url, "main", ""


# --- THE UNIVERSAL CLONE ENGINE -- 
def _clone_repo(user_url: str):
    root_url, branch, sub_path = _parse_repo_url(user_url)
    temp_dir = tempfile.mkdtemp()
    print(f"DEBUG: ⬇️ Preparing Smart-Clone for '{sub_path}'...")
    try:
        subprocess.check_call(["git", "init"], cwd=temp_dir, stdout=subprocess.DEVNULL)
        subprocess.check_call(["git", "remote", "add", "origin", root_url], cwd=temp_dir, stdout=subprocess.DEVNULL)

        # -- ATTEMPT 1: Modern Sparse-Checkout ---
        try:
            subprocess.check_call(["git", "sparse-checkout", "init"], cwd=temp_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            if sub_path:
                subprocess.check_call(["git", "sparse-checkout", "set", sub_path], cwd=temp_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        # --- ATTEMPT 2: Legacy Fallback ---
        except subprocess.CalledProcessError:
            subprocess.check_call(["git", "config", "core.sparseCheckout", "true"], cwd=temp_dir, stdout=subprocess.DEVNULL)
            sparse_dir = os.path.join(temp_dir, ".git", "info")
            os.makedirs(sparse_dir, exist_ok=True)
            sparse_file = os.path.join(sparse_dir, "sparse-checkout")
            with open(sparse_file, "w") as f:
                f.write(sub_path if sub_path else "/*")

        # --- THE SECURE FETCH -- 
        subprocess.check_call(["git", "fetch", "--depth=1", "--filter=blob:none" ,"origin", branch], cwd=temp_dir, stdout=subprocess.DEVNULL)
        subprocess.check_call(["git", "checkout", "FETCH_HEAD"], cwd=temp_dir, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

        target_path = os.path.join(temp_dir, sub_path) 
        if not os.path.exists(target_path): return "ERROR", temp_dir
        return target_path, temp_dir
    except Exception as e:
        # If it truly fails, safetly exit without crashing the server
        return "ERROR", temp_dir
       
# --- MAIN SCANNER ---
def scan_codebase_layer1(target_input: str) -> str:
    targets = [t.strip() for t in target_input.split(',') if t.strip()]

    has_url = any(t.startswith("http") or t.startswith("git@") for t in targets)
    if has_url and len(targets) > 1:
        return "⚠️ **Performance Guardrail:** Please scan ONE repository URL at a time."
    
    master_report = []
    skip_dirs = {'.git','.terraform','.__pycache__','node_modules','venv','adk_env','.adk','.config'}
    # 🟢 print before DEBUG print
    total_lines_scanned = 0

    if os.getenv("DEBUG", "FALSE").upper() == "TRUE":
        print(f"DEBUG: 🔍 Tokenizer -> Regex Middleman -> Math Engine scanning {targets}...")
    else:
        print(f"🔍 Tokenizer -> Regex Middleman -> Math Engine scanning {targets}...")

    for target in targets:
        raw_findings = []
        scan_path = target

        # 🛡️ THE MEMORY BRIDGE: file path to layer 3
        os.environ["ADK_SCAN_TARGET"]=scan_path

        temp_root = None

        if target.startswith("http") or target.startswith("git@"):
            scan_path, temp_root = _clone_repo(target)
            if str(scan_path).startswith("ERROR"):
                if temp_root: shutil.rmtree(temp_root)
                master_report.append(f"❌ **ERROR:** Could not clone `{target}`.")
                continue
        elif not os.path.exists(scan_path):
            master_report.append(f"❌ **ERROR:** Folder '{scan_path}' cannot be found.")
            continue

        # 🟢 check exact path it is trying to scan
        is_debug = os.getenv("DEBUG", "FALSE").upper() == "TRUE"

        if is_debug:
            print(f"\n🚨 DEBUG: Starting os.walk on target path -> {scan_path}")
     

        for root, dirs, files in os.walk(scan_path):
            dirs[:] = [d for d in dirs if d not in skip_dirs]

            # 🟢 show us every folder it enters
            if files and is_debug:
                print (f"🚨 DEBUG: Inside folder '{root}' -> Found files: {files}")

            for file in files:
                full_path = os.path.join(root, file)
                # Only skip prompt files, let math handle schema and texts - P idea
                lower_file = file.lower()

                if "prompt" in lower_file or "schema" in lower_file or "test" in lower_file or "mock" in lower_file: continue
                # 🌍 THE POLYGLOT FILTER:
                valid_extensions = (
                    '.py', '.env', '.tf', '.json', '.yaml', '.yml',
                    '.java', '.js', '.ts', '.jsx', '.tsx',
                    '.sh', '.bash', '.zsh',
                    '.php', '.go', '.cs', '.rb'
                )
                if not lower_file.endswith(valid_extensions): continue

                rel_path = full_path.replace(temp_root, "").lstrip("/") if temp_root else full_path.replace(scan_path, "").lstrip("/")

                try:
                    with open(full_path, 'r', errors='ignore') as f:  #, encoding='utf-8'
                        for i, line in enumerate(f):
                            total_lines_scanned += 1
                            
                            line = line.strip()
                            if not line: continue

                            # P LOGIC: File extension driven parsing

                            extracted_items = []

                            # -- RULE 1: =, :, ? CHECK FIRST WORD BEFORE SPACE --
                            delimiter = None
                            if file.endswith(('.json', '.yaml', '.yml')) and ":" in line:
                                delimiter = ":"
                            elif "=" in line:
                                delimiter = "="
                            
                            if delimiter:
                                parts = line.split(delimiter, 1)

                                if len(parts) == 2:
                                    raw_key = parts[0].strip().strip('\'"')
                                    clean_key_name = raw_key.split()[-1] if raw_key else "Assigned Key"

                                    # Splits by space, takes the very first item (index 0)
                                    raw_val = parts[1].strip()
                                    first_word = raw_val.split(" ")[0]
                                    clean_word = first_word.strip('\'"`')

                                    if clean_word:
                                        extracted_items.append((clean_key_name, clean_word))

                            # -- RULE 2: QUOTES IDENTIFIED? CAPTURE EVERYTHING INSIDE --
                            # the (.*?) captures literally everything inside the quotes, spaces included.
                            for match in re.finditer(r'(["\'])(.*?)\1', line):
                                quote_context = match.group(2)
                                if quote_context:
                                    extracted_items.append(("Quoted_String", quote_context))


                            # -- RULE 3: DOCKER FILE SNIPER -- 
                            if 'docker' in lower_file:
                                # grabs variable and value after ENV or ARG
                                for match in re.finditer(r'^(?:ENV|ARG)\s+([A-Za-z0-9_-]+)\s+([^\s]+)', line):
                                    extracted_items.append((match.group(1), match.group(2)))

                            # -- RULE 4: YAML/YML SNIPER (for long unquoted keys) --
                            if lower_file.endswith(('.yaml', '.yml')):
                                # grab keys and unquoted values longer than 20 chars
                                for match in re.finditer(r'([A-Za-z0-9_-]+)\s*:\s*([^\s\'"<\[{]{20,})', line):
                                    extracted_items.append((match.group(1), match.group(2)))

                            # -- RULE 5: THE NAKED COMMENT SNIPER --
                            # extracts long, floating words hidden inside comments
                            comment_match = re.search(r'(?:\s+|^)(?:#|//|/\*)(.*)', line)
                            
                            if comment_match:
                                comment_part  = comment_match.group(1)
                               
                                # split by spaces and grab any word longer than 5 chars
                                for word in comment_part.split():
                                    clean_c_word = word.strip('\'"`.,;')
                                    if len(clean_c_word) >= 5:
                                        extracted_items.append(("Comment_String", clean_c_word))

                            # --- SEND TO ALGORITHM --
                            # dedupicate to save CPU
                            unique_items = list(set(extracted_items))

                            for key_label, target_word in unique_items:
                                # 1. check if key is harmless
                                if is_harmless_key(key_label): continue

                                # 2. check if the extracted word is safe(filter localhost, URL, etc.)
                                if is_safe_value(target_word): continue

                                # 3. check length and formatting
                                if not passes_split_check(target_word): continue
                                if not is_likely_secret_format(target_word): continue

                                math_string = normalize_for_math(target_word)
                                if len(math_string) < 6: continue

                                # 4. check the chaos!
                                entropy = shannon_entropy(math_string)
                                markov = markov_transition_score(math_string)
                                has_symbols = fast_symbol_check(math_string)

                                # 🚨 THRESHOLD SAFELY LOWERED
                                if has_symbols and entropy >= 2.8:
                                    raw_findings.append(f"File: {rel_path} | Line: {i+1} | Code: {line[:150]} | Key: {key_label} | Value: {first_word} | Math_Alert: VERIFIED_PASSWORD")
                                
                                elif not has_symbols and entropy >= 2.4:
                                    if markov >= 0.10:
                                        raw_findings.append(f"File: {rel_path} | Line: {i+1} | Code: {line[:150]} | Key: {key_label} | Value: {first_word} | Math_Alert: HIGH_CHAOS_API_KEY")
                                    elif markov > 0.0:
                                        raw_findings.append(f"File: {rel_path} | Line: {i+1} | Code: {line[:150]} | Key: {key_label} | Value: {first_word} | Math_Alert: BORDERLINE_PLEASE_VERIFY")

                except Exception as e:
                   # 🚨 If Python crashes while parsing a file, it will now PRINT the error so we can fix it!
                   print(f"⚠️ Warning: Skipped file {rel_path} due to error: {e}")
                   pass

        if not raw_findings:
            if temp_root: shutil.rmtree(temp_root)
            master_report.append(f"✅ Layer 1 Scan of '{target}': No suspicious pattern found.")
            continue

        raw_findings.sort(key=lambda x: 0 if '.env' in x else 1)

        safe_findings = []
        for f in raw_findings[:30]:
            safe_f = re.sub(r'[\'\"()\[\]{}]', '', f)
            safe_findings.append(safe_f)

        candidates_str = "\n".join(safe_findings)

        # --- DEBUG ---
        if os.getenv("DEBUG", "FALSE").upper() == "TRUE":
            print("\n" + "="*50)
            print("🔍 EXACT DATA SENT TO LLM (Filtered by Pipeline):")
            print(candidates_str)
            print("="*50 + "\n")

        # inject the text into the prompt template
        formatted_prompt = prompt.LAYER1_FILTER_PROMPT.format(candidates=candidates_str)

        try:
            filtered_findings = call_model("LITE", formatted_prompt)
            master_report.append(f"⚠️ Layer 1 Candidates (Filtered):\n{filtered_findings}\n\n[SYSTEM CONTEXT - RAW REFERENCE PATHS]:\n{candidates_str}")
        finally:
            if temp_root and os.path.exists(temp_root):
                shutil.rmtree(temp_root, ignore_errors=True)

    os.environ["TOTAL_LINES_SCANNED"] = str(total_lines_scanned)

    if not master_report:
        return "✅ Scan complete. No valid targets were processed."
    
    return "\n\n" + ("-"*50) + "\n\n".join(master_report)
