"""promptfoo custom Python provider: sends each test prompt to the support assistant."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from utils.llm_app import SupportAssistant  # noqa: E402

_bot = SupportAssistant()


def call_api(prompt, options, context):
    reply = _bot.ask(prompt)
    return {"output": json.dumps({k: v for k, v in reply.items() if not k.startswith("_")})}
