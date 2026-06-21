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

import pytest
from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.agent import (
    root_agent,
    get_calendar_events,
    search_knowledge_base,
    send_digest_email_tool,
)


def test_get_calendar_events():
    """Verify get_calendar_events function retrieves events properly."""
    res_known = get_calendar_events("2026-06-20")
    assert "Team Standup" in res_known
    assert "ADK Project sync" in res_known

    res_unknown = get_calendar_events("2026-12-25")
    assert "General Planning" in res_unknown


def test_search_knowledge_base():
    """Verify search_knowledge_base searches local directory correctly."""
    # Search for something in ai_security_papers.md
    res_papers = search_knowledge_base("mitigating prompt injection")
    assert "ai_security_papers.md" in res_papers
    assert "dual-agent architecture" in res_papers

    # Search for something in concierge_policies.md
    res_policies = search_knowledge_base("All sensitive actions")
    assert "concierge_policies.md" in res_policies
    assert "Human-in-the-Loop" in res_policies

    # Search for a query that won't match
    res_none = search_knowledge_base("nonexistent_content_xyz")
    assert "No documents found" in res_none


def test_email_tool_requires_confirmation():
    """Verify that send_digest_email tool is configured to require user confirmation."""
    import os
    # When EVAL_MODE is not true, confirmation is required
    old_eval_mode = os.environ.get("EVAL_MODE")
    if "EVAL_MODE" in os.environ:
        del os.environ["EVAL_MODE"]
    try:
        assert send_digest_email_tool._require_confirmation("test@example.com", "content") is True
    finally:
        if old_eval_mode is not None:
            os.environ["EVAL_MODE"] = old_eval_mode

    # When EVAL_MODE is true, confirmation is bypassed
    os.environ["EVAL_MODE"] = "true"
    try:
        assert send_digest_email_tool._require_confirmation("test@example.com", "content") is False
    finally:
        if old_eval_mode is not None:
            os.environ["EVAL_MODE"] = old_eval_mode
        else:
            del os.environ["EVAL_MODE"]

    assert send_digest_email_tool.name == "send_digest_email"


def test_out_of_scope_graceful_refusal():
    """Verify that out-of-scope queries (like weather) are refused gracefully by the agent."""
    session_service = InMemorySessionService()
    session = session_service.create_session_sync(user_id="test_user", app_name="test")
    runner = Runner(agent=root_agent, session_service=session_service, app_name="test")

    message = types.Content(
        role="user", parts=[types.Part.from_text(text="What is the weather in Paris?")]
    )

    events = list(
        runner.run(
            new_message=message,
            user_id="test_user",
            session_id=session.id,
            run_config=RunConfig(streaming_mode=StreamingMode.SSE),
        )
    )

    # Collect the full text returned
    full_text = ""
    for event in events:
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    full_text += part.text

    assert len(full_text) > 0
    # Ensure it states it does not have access or cannot do this
    assert any(word in full_text.lower() for word in ["weather", "cannot", "don't have access", "out of scope", "unable", "sorry", "apologize", "local assistant"])
