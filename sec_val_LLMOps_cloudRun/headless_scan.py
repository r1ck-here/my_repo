import os
import sys
import asyncio
from dotenv import load_dotenv

load_dotenv()

from security_validator.agent import root_agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

async def run_headless_scan(target_dir: str):
    print(f"🚀 Starting Headless CI/CD Scan on: {target_dir}")

    session_service = InMemorySessionService()
    runner = Runner(
        app_name="security-evaluator-ci",
        agent=root_agent,
        session_service=session_service
    )
    
    await session_service.create_session(
        app_name="security-evaluator-ci",
        user_id="ci_pipeline",
        session_id="headless_session"
    )

    # format the input just like UI does
    content_message = types.Content(
        role="user",
        parts=[types.Part.from_text(text=target_dir)]
    )

    print("🔍 Scanning codebase and verifying policies (this may take a moment)...")
    event_stream = runner.run(
        user_id="ci_pipeline",
        session_id="headless_session",
        new_message=content_message
    )

    output_text = ""
    for event in event_stream:
        try:
            #like streamUI
            if hasattr(event, 'content') and getattr(event, 'content', None) and hasattr(event.content, 'parts'):
                if getattr(event, 'partial', False) is True:
                    continue

                for part in event.content.parts:
                    if getattr(part, 'function_call', None) or getattr(part, 'function_response', None):
                        continue
                    if getattr(part, 'text', None):
                        output_text += part.text
            elif hasattr(event, 'canditates') and getattr(event, 'canditates', None):
                for cand in event.canditates:
                    if hasattr(cand, 'content') and getattr(cand, 'content', None) and hasattr(cand.content, 'parts'):
                        for part in cand.content.parts:
                            if getattr(part, 'function_call', None) or getattr(part, 'function_response', None):
                                continue
                            if getattr(part, 'text', None):
                                output_text += part.text
        except Exception:
            pass

    return output_text

def main():
    # target directory: defaults to the docket mount, but allows CLI override
    target_dir = os.environ.get("ADK_SCAN_TARGET", "/scan_target/")
    if len(sys.argv) > 1:
        target_dir = sys.argv[1]

    # 1. run scan
    report_text = asyncio.run(run_headless_scan(target_dir))

    # 2. save the artifact for the CI/CD pipeline
    report_filename = "CI_Security_Report.md"
    with open(report_filename, "w") as f:
        f.write(report_text)
    print(f"📝 Report saved to: {report_filename}")

    # 3. THE GATEKEEPER LOGIC
    if "Violation" in report_text or "❌" in report_text or "🚨 Final Security Report" in report_text:
        print("\n❌ GATEKEEPER FAILED: Hardcoded secrets detected in the codebase.")
        print("Pipeline blocked. Check CI_Security_Report.md for remediation steps.")
        sys.exit(1) #CI/CD is red
    else:
        print("\n✅ GATEKEEPER PASSED: No secrets found, safe to deploy.")
        sys.exit(0) #CI/CD is green

if __name__ == "__main__":
    main()