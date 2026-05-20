# security_validator/tools/remediation_tools.py
from .model_client import call_model_async
from .. import prompt
import re
import os
from collections import Counter


# --- MULTI-LANGAUGE TEMPLATES ---
# By providing templates, we stop the LLM from hallucinating complex architectures.
REMEDIATION_TEMPLATES = {
    "python": """
from google.cloud import secretmanager
import os

def get_secret(project_id: str, secret_id: str, version_id: str = "latest") -> str:
   client = secretmanager.SecretManagerServiceClient()
   name = f"projects/{project_id}/secrets/{secret_id}/versions/{version_id}"
   response = client.access_secret_version(request={"name": name})
   return response.payload.data.decode("UTF-8")
     
# Implementation
project_id = os.environ.get("GOOGLE_CLOUD_PROJECT")
# REPLACE THIS LINE WITH FETCH LOGIC
os.environ["YOUR_VAR"] = get_secret(project_id, "your-secret-id")
""",
    "javascript": """
const {SecretManagerServiceClient} = require('@google-cloud/secret-manager');
const client = new SecretManagerServiceClient();

async function getSecret(projectId, secretId, versionId = 'latest') {
  const name = `projects/${projectId}/secrets/${secretId}/versions/${versionId}`;
  const [version] = await client.accessSecretVersion({name});
  return version.payload.data.toString('utf8');
}

// Implementation
const project_id = process.env.GOOGLE_CLOUD_PROJECT;
// REPLACE THIS LINE WITH FETCH LOGIC
process.env.YOUR_VAR = await getSecret(project_id, 'your-secret-id');
""",
    "go": """
import (
    "context"
    "fmt"
    "os"

    secertmanager "cloud.google.com/go/secretmanager/apiv1"
    secretmanagerpb "cloud.google.com/go/secretmanager/apiv1/secretmanagerpb"
)

func getSecret(projectID, secretID, versionID string) (string, error) {
    ctx := context.Background()
    client, err := secretmanager.NewClient(ctx)
    if err != nil {
        return "", err
    }
    defer client.Close()

    req := &secretmanagerpb.AccessSecretVersionRequest{
        Name: fmt.Sprintf("projects/%s/secrets/%s/versions/%s", projectID, secretID, versionID),
    }
    result, err := client.AccessSecretVersion(ctx, req)
    if err != nil {
        return "", err
    }
    return string(result.Payload.Data), nil
}

// Implementation
// projectID := os.Getenv("GOOGLE_CLOUD_PROJECT")
// REPLACE THIS LINE WITH FETCH LOGIC
// yourVar, err := getSecret(projectID, "your-secret-id", "latest")
""",
    "java": """
import com.google.cloud.secretmanager.v1.AccessSecretVersionResponse;
import com.google.cloud.secretmanager.v1.SecretManagerServiceClient;
import com.google.cloud.secretmanager.v1.SecretVersionName;

public class SecretManagerHelper {
    public static String getSecret(String projectId, String secretId, String versionId)) throws Exception {
        try (SecretManagerServiceClient client = SecretManagerServiceClient.create()) {
            SecretVersionName secretVersionName = SecretVersionName.of(projectId, secretId, versionId);
            AccessSecretVersionResponse response = client.accessSecretVersion(secretVersionName);
            return response.getPayload().getData().toStringUtf8();
        }
    }
}

// Implementation
// String projectId = System.getenv("GOOGLE_CLOUD_PROJECT");
// REPLACE THIS LINE WITH FETCH LOGIC
// String yourVar = SecretManagerHelper.getSecret(projectId, "your-secret-id", "latest");
""",
    "csharp": """
using Google.Cloud.SecretManager.V1;
using System;

public class SecretManagerHelper
{
    public static string GetSecret(string projectId, string secretId, string versionId ="latest")
    {
        SecretManagerServiceClient client = SecretManagerServiceClient.Create();
        SecretVersionName secretVersionName = new SecretVersionName(projectId, secretId, versionId);
        AccessSecretVersionResponse result = client.AccessSecretVersion(secretVersionName);
        return result.Payload.Data.ToStringUtf8();
    }
}

// Implementation
// string projectId = Environment.GetEnvironmentVariable("GOOGLE_CLOUD_PROJECT");
// REPLACE THIS LINE WITH FETCH LOGIC
// string yourVar = SecretManagerHelper.GetSecret(projectId, "your-secret-id");
""",
    "ruby": """
require "google/cloud/secret_manager"

def get_secret(project_id:, secret_id:, version_id: "latest")
  client = Google::Cloud::SecretManager.secret_manager_service
  name = client.secret_version_path(project: project_id, secret: secret_id, secret_version: version_id)

  response = client.access_secret_version(name: name)
  response.payload.data
end

// Implementation
# project_id = ENV["GOOGLE_CLOUD_PROJECT"]
# REPLACE THIS LINE WITH FETCH LOGIC
# your_var = get_secret project_id: project_id, secret_id: "your-secret-id"
""",
    "php": r"""
require 'vendor/autoload.php';
use Google\Cloud\SecretManager\V1\Client\SecretManagerServiceClient;
use Google\Cloud\SecretManager\V1\AccessSecretVersionRequest;

function get_secret(string $projectId, string $secretId, string $versionId = 'latest'): string {
    $client = new SecretManagerServiceClient();
    $name = $client->secretVersionName($projectId, $secretId, $versionId);
    $request = (new AccessSecretVersionRequest())
        ->setName($name);
    $response = $client->accessSecretVersion($request);
    return $response->getPayload()->getData();
}

// Implementation
// $projectId = getenv('GOOGLE_CLOUD_PROJECT');
// REPLACE THIS LINE WITH FETCH LOGIC
// $yourVar = get_secret($projectId, 'your-secret-id');
""",
    "shell": """
#!/bin/bash

get_secret() {
    local project_id="$1"
    local secret_id="$2"
    local version_id="${3:-latest}"

    gcloud secrets versions access "$version_id" \
        --secret="$secret_id" \
        --project="$project_id"
}

# Implementation
# Fallback Magic: Use the Env Var first. If missing, ask the local gcloud config!
# PROJECT_ID="${GOOGLE_CLOUD_PROJECT:-$(gcloud config get-value project 2>/dev/null)}"
# REPLACE THIS LINE WITH FETCH LOGIC
# YOUR_VAR=$(get_secret PROJECT_ID "your-secret-id")
"""
}

def _get_language_from_file(finding: str) -> str:
    """Extracts the likely programming language, prioritizing config files first to trigger Context Scanning."""
    lower_finding = finding.lower()

    # 1. FIX: check config files first! ( .env, .yaml, etc)
    if re.search(r'\.(env|yaml|yml|json|ini|toml|cfg)\b', lower_finding) or '.env' in lower_finding:
        # fast heuristic: is the langauge in the folder path? (../boot_agent_go/)
        if 'java' in lower_finding or 'mvn' in lower_finding: return "java"
        if re.search(r'\bgo\b', lower_finding): return "go"
        if 'node' in lower_finding or 'js' in lower_finding: return "javascript"
        if 'python' in lower_finding or 'py' in lower_finding: return "python"
        if 'ruby' in lower_finding or 'rails' in lower_finding: return "ruby"
        if 'csharp' in lower_finding or 'dotnet' in lower_finding or '.net' in lower_finding: return "csharp"
        if 'php' in lower_finding or 'laravel' in lower_finding: return "php"
        if 'shell' in lower_finding or 'bash' in lower_finding: return "shell"
        if 'terraform' in lower_finding or '/tf' in lower_finding: return "terraform"
        if 'tfvars' in lower_finding: return "terraform"
        
        #deep heuristics: scan the mapped workspace to find the dominant langauge
        try:
            ext_counts = Counter()
            # docker maps to /scan_targetr/ , fallback to '.' for local testing
            scan_dir = os.environ.get("ADK_SCAN_TARGET", "/scan_target")
            if not os.path.exists(scan_dir):
                scan_dir = '.'

            for root, _, files in os.walk(scan_dir):
                for file in files:
                    ext = os.path.splitext(file)[1].lower()
                    if ext in ['.py', '.js', '.ts', '.go', '.java', '.cs', '.rb', '.php']:
                        ext_counts[ext] += 1

            if ext_counts:
                top_ext = ext_counts.most_common(1)[0][0]
                lang_map = {
                    '.py': 'python',
                    '.js': 'javascript',
                    '.ts': 'javascript',
                    '.go': 'go',
                    '.java': 'java',
                    '.cs': 'csharp',
                    '.rb': 'ruby',
                    '.php': 'php',
                    '.sh': 'shell',
                    '.tf': 'terraform',
                    '.tfvars': 'terraform'
                }
                return lang_map.get(top_ext, 'unknown')
        except Exception:
            pass

        return "unknown"
    
    # 2. standard code filters
    # \b to match end of the word
    if re.search(r'\.py\b', lower_finding): return "python"
    if re.search(r'\.(js|ts)\b', lower_finding): return "javascript"
    if re.search(r'\.go\b', lower_finding): return "go"
    if re.search(r'\.java\b', lower_finding): return "java"
    if re.search(r'\.cs\b', lower_finding): return "csharp"
    if re.search(r'\.php\b', lower_finding): return "php"
    if re.search(r'\.rb\b', lower_finding): return "ruby"
    if re.search(r'\.sh\b', lower_finding): return "shell"
    if re.search(r'\.(tf|tfvars)\b', lower_finding): return "terraform"
    
    return "unknown"

# --- THE SINGLE, ASYNC LAYER 3 FUNCTION ---
async def generate_fix_layer3(finding: str) -> str:
    """
    LAYER 3: Generate 'Developer-Friendly' remediation code using dynamic templates.
    """
    language = _get_language_from_file(finding)

    lower_finding = finding.lower()

    has_config_ext = bool(re.search(r'\.(env|yaml|yml|json|ini|toml|cfg|conf|config|properties|xml)\b', lower_finding))
    is_dot_env = '.env' in lower_finding
    is_framework_config = bool(re.search(r'(appsettings\.json|web\.config|secrets\.yml|credentials\.json)\b', lower_finding))

    is_config = has_config_ext or is_dot_env or is_framework_config

    print(f"DEBUG: 🔧 Layer 3 Generating Fix for {language} (Config File: {is_config})..")
    
    if language in REMEDIATION_TEMPLATES:
        if is_config:
            # markdown !=secret
            pattern_instruction = f"""
            This secret was found in a configuration file. You MUST output TWO seperate, colorful code blocks:

            1. First, output the `.env` fix. Scrub the secret and add the `gcloud secrets create` command as a comment. CRITICAL SECURITY RULE: DO NOT print the actual plaintext secret in the gcloud command. Use a generic placeholder like `<YOUR_SECRET_VALUE>`. You MUST wrap this in ```env backticks.

            2. Second, generate the {language} Application Fix required to fetch this secret from Google Cloud. You MUST wap this in ```{language} backticks and use EXACTLY this pattern:
            {REMEDIATION_TEMPLATES[language]}
            """
        else:
            # standard instruction for regular code files.
            pattern_instruction = f"""
            USE THIS EXACT PATTERN. Do no write new classes. Just adapt the variable names to match the findings. You MUST wrap this in ```{language} backticks:
            ```
            {REMEDIATION_TEMPLATES[language]}
            ```
            """
    else:
        pattern_instruction = "Write a minimal, functional halper method using the official Google Cloud SDK. Do not write new clases."
    
    formatted_prompt = prompt.LAYER3_VERIFY_PROMPT.format(
        finding=finding,
        language=language,
        pattern_instruction=pattern_instruction
    )

    code_fix = await call_model_async("SMART", formatted_prompt)

    iam_warning = (
        "\n\n** 🔐 Infrastructure Prerequisite:**\n"
        "> Ensure the Service Account executing this code has the "
        "`roles/secretmanager.secretAccessor` IAM role bound to it in Google Cloud."
    )

    return code_fix + iam_warning

    