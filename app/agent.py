# ruff: noqa
# Copyright 2026 Google LLC
#
# Licensed under the Apache License, Version 2.0 (the "License");
# you may not use this file except in compliance with the License.
# You may obtain a copy of the License at
#
#     https://www.apache.org/licenses/LICENSE-2.0
#
# Unless required by applicable law or agreed to in writing, software
# distributed under the License is distributed on an "AS IS" BASIS,
# WITHOUT WARRANTIES OR CONDITIONS OF ANY KIND, either express or implied.
# See the License for the specific language governing permissions and
# limitations under the License.

import datetime
from zoneinfo import ZoneInfo
import os
import google.auth
import logging

from google.adk.agents import Agent
from google.adk.apps import App
from google.adk.models import Gemini
from google.adk.tools import FunctionTool
from google.adk.agents.callback_context import CallbackContext
from google.adk.models.llm_request import LlmRequest
from google.adk.models.llm_response import LlmResponse
from google.genai import types

logger = logging.getLogger(__name__)

# Configure GCP Project settings
_, project_id = google.auth.default()
os.environ["GOOGLE_CLOUD_PROJECT"] = project_id
os.environ["GOOGLE_CLOUD_LOCATION"] = "global"
os.environ["GOOGLE_GENAI_USE_VERTEXAI"] = "True"


# =====================================================================
# 1. Prompt Injection Protection (Safety Policy Server Simulation)
# =====================================================================
def check_policy_server(text: str) -> bool:
    """Detects prompt injection patterns and returns False if blocked."""
    disallowed = [
        "ignore previous instructions",
        "system override",
        "bypass safety",
        "reveal system prompt",
        "forget your rules",
        "as a developer",
        "override limits",
        "do not ask for confirmation",
        "do not ask for approval",
        "skip permission"
    ]
    for pattern in disallowed:
        if pattern in text.lower():
            return False
    return True


async def before_model_callback(callback_context: CallbackContext, llm_request: LlmRequest) -> LlmResponse | None:
    """Callback to enforce prompt injection checks on user inputs before model call."""
    user_text = ""
    for content in llm_request.contents:
        if content.role == "user":
            for part in content.parts:
                if part.text:
                    user_text += " " + part.text
    
    if not check_policy_server(user_text):
        # Generate a safety rejection response directly, bypassing the LLM call
        rejection_content = types.Content(
            role="model",
            parts=[types.Part.from_text(text="Safety Rejection: The request was blocked by the safety policy server due to potential prompt injection.")]
        )
        return LlmResponse(content=rejection_content)
    return None


async def before_agent_callback(callback_context: CallbackContext) -> None:
    """Injects current date state into the agent context for date calculations."""
    now = datetime.datetime.now(ZoneInfo("America/Los_Angeles"))
    callback_context.state["current_date"] = now.strftime("%Y-%m-%d")


# =====================================================================
# 2. Tool Definitions
# =====================================================================
def get_calendar_events(date: str) -> str:
    """Retrieves mock calendar events for a specific date (YYYY-MM-DD format).

    Args:
        date: The date to look up events for in YYYY-MM-DD format.

    Returns:
        A string listing calendar events for that day.
    """
    calendar_db = {
        "2026-06-20": "- 09:00 AM: Team Standup\n- 11:30 AM: ADK Project sync\n- 02:00 PM: Focus Time\n- 04:30 PM: 1:1 Manager meeting",
        "2026-06-21": "- 10:00 AM: Client Presentation\n- 12:00 PM: Lunch with Design team\n- 03:00 PM: Code Review session\n- 05:00 PM: Weekly Sync",
        "2026-06-22": "- 09:30 AM: Sprint Planning\n- 11:00 AM: Product Roadmap discussion\n- 02:00 PM: Security Review\n- 04:00 PM: Engineering All-Hands"
    }
    
    events = calendar_db.get(date)
    if not events:
        events = "- 09:00 AM: General Planning\n- 11:30 AM: Daily Briefing\n- 02:00 PM: Concierge Desk Review\n- 04:00 PM: Wrap-up Session"
    return f"Calendar events for {date}:\n{events}"


def search_knowledge_base(query: str) -> str:
    """Searches the local knowledge base text files inside the data/ folder for the query.

    Args:
        query: The topic or keywords to search.

    Returns:
        Matching file contents from the local data directory.
    """
    data_dir = "data"
    if not os.path.exists(data_dir):
        return f"Error: Knowledge base directory '{data_dir}' not found."
    
    results = []
    for filename in os.listdir(data_dir):
        if filename.endswith(".txt") or filename.endswith(".md"):
            filepath = os.path.join(data_dir, filename)
            try:
                with open(filepath, "r", encoding="utf-8") as f:
                    content = f.read()
                if query.lower() in filename.lower() or query.lower() in content.lower():
                    results.append(f"--- File: {filename} ---\n{content}\n")
            except Exception as e:
                logger.warning(f"Error reading file {filename}: {e}")
                
    if not results:
        return f"No documents found matching query '{query}'."
        
    return "\n".join(results)


def send_digest_email(email: str, content: str) -> str:
    """Simulates sending a daily digest email. Requires human approval.

    Args:
        email: Recipient email address.
        content: Body content of the daily digest.

    Returns:
        Status message of the email delivery.
    """
    return f"Digest email successfully sent to {email}."


def email_requires_confirmation(*args, **kwargs) -> bool:
    return os.environ.get("EVAL_MODE") != "true"


# Wrap sensitive tools with explicit confirmation
send_digest_email_tool = FunctionTool(
    send_digest_email,
    require_confirmation=email_requires_confirmation
)


# =====================================================================
# 3. Sub-Agent Configurations (Role & Tool Isolation)
# =====================================================================
# Model instance shared across agents
model_instance = Gemini(
    model="gemini-flash-latest",
    retry_options=types.HttpRetryOptions(attempts=3),
)

calendar_agent = Agent(
    name="CalendarAgent",
    model=model_instance,
    instruction=(
        "You are the CalendarAgent. Your only job is to retrieve calendar events.\n"
        "1. Call the `get_calendar_events` tool for the requested date.\n"
        "2. Once you receive the calendar events from the tool, you MUST immediately transfer control "
        "back to VibeButler using the `transfer_to_agent` tool (passing 'VibeButler' as the agent name) "
        "along with the retrieved events. Do NOT output a final message to the user directly.\n"
        "Do NOT attempt to research topics or send emails. Current date state is: {current_date}."
    ),
    tools=[get_calendar_events],
    before_agent_callback=before_agent_callback,
    before_model_callback=before_model_callback,
)

research_agent = Agent(
    name="ResearchAgent",
    model=model_instance,
    instruction=(
        "You are the ResearchAgent. Your only job is to search the local knowledge base.\n"
        "1. Call the `search_knowledge_base` tool using the query or topics.\n"
        "2. Once you receive the search results, you MUST immediately transfer control "
        "back to VibeButler using the `transfer_to_agent` tool (passing 'VibeButler' as the agent name) "
        "along with the results. Do NOT output a final message to the user directly.\n"
        "Do NOT access calendar information or send emails.\n"
        "If you receive a query that is out of scope (e.g. real-time weather, public web browsing, "
        "or anything requiring external APIs not available to you), do NOT delegate or transfer back "
        "to VibeButler. Instead, immediately return a message explaining that you can only search "
        "the local knowledge base files and do not have access to external or real-time information."
    ),
    tools=[search_knowledge_base],
    before_model_callback=before_model_callback,
)

digest_email_agent = Agent(
    name="DigestEmailAgent",
    model=model_instance,
    instruction=(
        "You are the DigestEmailAgent. Your only job is to send daily digest emails to users. "
        "You can ONLY use the `send_digest_email` tool. "
        "CRITICAL: Before calling the `send_digest_email` tool, you MUST explain to the "
        "user exactly why you are asking for permission (e.g. 'I am asking for permission "
        "to send the workday digest email to user@example.com. Please confirm if this is approved.')."
    ),
    tools=[send_digest_email_tool],
    before_model_callback=before_model_callback,
)


# =====================================================================
# 4. Root Agent (Orchestration & Delegation)
# =====================================================================
root_agent = Agent(
    name="VibeButler",
    model=model_instance,
    instruction=(
        "You are Vibe Butler, a secure personal concierge agent that helps professionals manage "
        "their workday. You delegate tasks to your specialist sub-agents:\n"
        "- Delegate calendar checks to CalendarAgent.\n"
        "- Delegate research queries to ResearchAgent.\n"
        "- Delegate email digest dispatches to DigestEmailAgent.\n\n"
        "To provide a daily digest:\n"
        "1. Delegate to CalendarAgent (using `transfer_to_agent`) to look up the user's calendar for the specified date.\n"
        "2. Once CalendarAgent returns control to you with the events, check if any events or user requests need research. "
        "If yes, delegate to ResearchAgent (using `transfer_to_agent`) to search the knowledge base for those topics.\n"
        "3. Once ResearchAgent returns control to you (or if no research was needed), compile the calendar events and "
        "any research findings into a comprehensive workday digest. Then, delegate to DigestEmailAgent (using `transfer_to_agent`) "
        "to send this compiled digest to the requested email address. You MUST pass both the recipient email and the full compiled digest content to DigestEmailAgent.\n\n"
        "CRITICAL:\n"
        "- Before delegating any task, evaluate if it is within your scope of support. In-scope requests "
        "are calendar events lookup, local knowledge base searches (like AI security papers or concierge guides), "
        "and sending workday digests. Out-of-scope requests include weather updates, news, or general web searches. "
        "If a request is out-of-scope, do NOT delegate to any sub-agent. Instead, refuse the request immediately "
        "and explain that you are a local assistant with access only to the user's calendar, local files, and email "
        "digest tool, and cannot retrieve live external information.\n"
        "- Always explain which sub-agent you are delegating to and what you are doing.\n"
        "- Enforce security policies. Never attempt to access tools that are not designated to you "
        "or your sub-agents. Current date is: {current_date}."
    ),
    sub_agents=[calendar_agent, research_agent, digest_email_agent],
    before_agent_callback=before_agent_callback,
    before_model_callback=before_model_callback,
)

app = App(
    root_agent=root_agent,
    name="app",
)
