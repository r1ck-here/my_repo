import logging
from google.adk.apps import App
from .agent import root_agent
from dotenv import load_dotenv

logging.basicConfig(level=logging.INFO)
load_dotenv()   

app = App(
    name = "SecurityValidatorApp",
    root_agent=root_agent
)
# netstat -tulpn | grep :8000
# kill 9 <port>