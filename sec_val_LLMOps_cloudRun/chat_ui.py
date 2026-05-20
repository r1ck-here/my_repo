import os
from dotenv import load_dotenv
import re
from datetime import datetime

load_dotenv()

import asyncio
import streamlit as st
from security_validator.agent import root_agent
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

# -- UI CONFIGURATION --
st.set_page_config(page_title="Security Evaluator", page_icon="🛡️", layout="centered")
st.title("🛡️ Enterprise Security Evaluator")
st.caption(
    "Powered by the Probabilistic Funnel & Vertex AI "
    "<sup style='border: 1px solid #888888; border-radius: 10px; padding: 2px 6px; margin-left: 4px; font-weight: bold;'>P</sup> ",
    unsafe_allow_html=True
)

# --- INITIALIZE REPORT CACHE ---
if "final_report_cache" not in st.session_state:
    st.session_state.final_report_cache = None
    st.session_state.report_filename = "ADK_Security_Report.md"

# --- ENTERPRISE SIDEBAR & LOGO ---
with st.sidebar:
    # logo
    st.image("assets/company_logo.png", width=250)
    st.divider()

    st.info("🐋 **Docker Users:**\n\nRemmber your local workspace is mapped to `/scan_target/`")

   # ⬇️ EXPORT BUTTON(only when report exists)
    if st.session_state.final_report_cache:
        st.divider()
        st.subheader("⬇️ Export Results")
        st.download_button(
            label="Download Final Report",
            data=st.session_state.final_report_cache,
            file_name=st.session_state.report_filename,
            mime="text/markdown"
        )
    
# --- INITIALIZE RUNNER ---
@st.cache_resource
def get_runner():
    session_service = InMemorySessionService()

    # 1. create the runner, but DON'T return it yet
    runner = Runner(
        app_name="security-evaluator",
        agent=root_agent,
        session_service=session_service
    )

    # 2. synchronously create the session
    async def init_session():
        await session_service.create_session(
            app_name="security-evaluator",
            user_id="local_developer",
            session_id="ui_session"
        )
    asyncio.run(init_session())

    return runner

runner = get_runner()

# --- INITIALIZE CHAT HISTORY ---
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "👋🏼 **Welcome!** I'm your Enterprise Security Evaluator. I will scan your codebase for exposed secrets and verify them against our corporate security policies. ✨\n\n📂 Please provide the **Local Directory Path** or **Git Repository URL** to scan.\n\n*(🐋 Docker users: Remember your local workspace is mapped to `/scan_target/`)*"}
    ]

# -- RENDER EXISTING CHAT --
for msg in st.session_state.messages:
    st.chat_message(msg["role"]).markdown(msg["content"], unsafe_allow_html=True)

def generate_report_filename(input_string):
    """Generates a clean, timestamped filename based on the user's input path/URL"""
    # clean whitespaces and trailing shashes
    clean_input = input_string.strip().rstrip('/')

    if clean_input.startswith(('http://', 'https://', 'git@')):
        # If Git URL, grab last part
        base_name = clean_input.split('/')[-1]
        if base_name.endswith('.git'):
            base_name = base_name[:-4] #remove .git
    else:
        # its local path
        base_name = os.path.basename(os.path.normpath(clean_input))
        if not base_name or base_name in ['.', '..']:
            base_name = "workspace"

        # sanitize (remove weird characters, just in case)
        safe_name = re.sub(r'[^a-zA-Z0-9_-]', '_', base_name)

        # add timestamp
        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        return f"ADK_Report_{safe_name}_{timestamp}.md"


# -- HANDLE USER INPUT --
if user_input := st.chat_input("Enter directory path, Git URL, 'code', or 'exit'..."):

    # SECURE MEMORY WIPE
    if user_input.strip().lower() not in ['code', 'get_code', 'yes']:
        st.session_state.final_report_cache = None
        # generate dynamic filename
        st.session_state.report_filename = generate_report_filename(user_input)

    st.session_state.messages.append({"role": "user", "content": user_input})
    st.chat_message("user").write(user_input)

    if user_input.strip().lower() == 'exit':
        goodbye_msg = "🔁 Session reset. Please provide a new directory or URL to scan."
        st.chat_message("assistant").write(goodbye_msg)
        st.session_state.messages = [{"role": "assistant", "content": goodbye_msg}]
        st.session_state.clear()
        goodbye_msg = "🔁 Session reset. Please provide a new directory or URL to scan."
        st.rerun()

    with st.chat_message("assistant"):
        with st.spinner("Running Math Engine & Verifying Policies.."):
            message_placeholder = st.empty()
            try:
                # 1. format the user imput into the strict ADK content object
                content_message = types.Content(
                    role="user",
                    parts=[types.Part.from_text(text=user_input)]
                )

                # 2. use the standard runnel.run()
                event_stream = runner.run(
                    user_id="local_developer",
                    session_id="ui_session",
                    new_message=content_message
                )

                # 3. extract the text
                output_text = ""

                for event in event_stream:
                    try:
                        # PATH A: it's an ADK event object
                        if hasattr(event, 'content') and getattr(event, 'content', None) and hasattr(event.content, 'parts'):

                            if getattr(event, 'partial', False) is True:
                                continue

                            for part in event.content.parts:
                                if getattr(part, 'function_call', None) or getattr(part, 'function_response', None):
                                    continue
                                if getattr(part, 'text', None):
                                    output_text += part.text

                        # PART B: its a raw google SDK response object
                        elif hasattr(event, 'canditates') and getattr(event, 'canditates', None):
                            for cand in event.canditates:
                                if hasattr(cand, 'content') and getattr(cand, 'content', None) and hasattr(cand.content, 'parts'):
                                    for part in cand.content.parts:
                                        if getattr(part, 'function_call', None) or getattr(part, 'function_response', None):
                                            continue
                                        if getattr(part, 'text', None):
                                            output_text += part.text
                                
                                    message_placeholder.markdown(output_text + "▌", unsafe_allow_html=True)
                                   
                    except Exception:
                        pass

                # fallback ~ just in case
                if not output_text.strip():
                    output_text = "✅ Scan complete. No text response generated by the agent."
                
                # FIX : CATCH THE RAW REPORT BEFORE HTML MODIFICATIONS
                # save untouched markdown to the cache for the download button
                if "### 🚨 Final Security Report" in output_text:
                    # inject the source target directly into UI text
                    output_text = output_text.replace(
                        "### 🚨 Final Security Report",
                        f"### 🚨 Final Security Report\n**Scanned Target:** `{user_input.strip()}`\n"
                    )
                    st.session_state.final_report_cache = output_text
                
                # --- SHRINK THE FOOTER ---
                # Shrink the Phase 1 Footer(using flexible regex)
                output_text = re.sub(
                    r'(💡\s*\**Next Steps:\**)(.*?=$)',
                    r"<div style='font-size: 0.90em; color: #888888; margin-top: 15px;'>\1 \2</div>",
                    output_text,
                    flags=re.IGNORECASE | re.DOTALL
                )

                output_test = re.sub(r"quit\.\s*---", "quit.", output_text)

                # Shrink the Phase 2 Footer
                output_text = re.sub(
                    r'(✅\s*\**Remediation Complete!:\**)(.*)(📂\s*Provide another.*)',
                    r"<div style='font-size: 0.90em; color: #888888; margin-top: 15px;'>\1 \2<br><br> \3</div>",
                    output_text,
                    flags=re.IGNORECASE | re.DOTALL
                )
                                                                                                                                                      
                message_placeholder.markdown(output_text, unsafe_allow_html=True)
                st.session_state.messages.append({"role": "assistant", "content": output_text})
                if "### 🚨 Final Security Report" in output_text:
                    st.rerun()
        
            except Exception as e:
                error_msg = f"❌ An error occured during the scan:**\n\n`{str(e)}`"
                st.error(error_msg)
                st.session_state.messages.append({"role": "assistant", "content": error_msg})


