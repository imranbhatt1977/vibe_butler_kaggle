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
"""Demo script to show Vibe Butler's multi-agent coordination, tool execution, and security safety gates."""

import asyncio
from google.adk.agents.run_config import RunConfig, StreamingMode
from google.adk.runners import Runner
from google.adk.sessions import InMemorySessionService
from google.genai import types

from app.agent import root_agent


async def run_query(runner: Runner, session_id: str, query: str) -> None:
    """Runs a query asynchronously through the agent runner and displays events stream."""
    print("\n" + "=" * 60)
    print(f"USER: {query}")
    print("=" * 60)

    message = types.Content(
        role="user", parts=[types.Part.from_text(text=query)]
    )

    # Use run_async to run all steps inside a single event loop,
    # preventing Python 3.13 event loop lifecycle and default executor shutdown bugs.
    events = runner.run_async(
        new_message=message,
        user_id="demo_user",
        session_id=session_id,
        run_config=RunConfig(streaming_mode=StreamingMode.SSE),
    )

    async for event in events:
        if event.content and event.content.parts:
            for part in event.content.parts:
                if part.text:
                    print(part.text, end="", flush=True)
                elif part.function_call:
                    fc = part.function_call
                    if fc.name == "adk_request_confirmation":
                        args = fc.args or {}
                        orig_call = args.get("originalFunctionCall") or {}
                        print(f"\n\n[SAFETY GATE] Sensitive tool '{orig_call.get('name')}' requested!")
                        print(f"   Recipient: {orig_call.get('args', {}).get('email')}")
                        print(f"   Payload Confirmation Required.")
                    elif fc.name == "transfer_to_agent":
                        agent_name = fc.args.get("agent_name")
                        print(f"\n[ROUTER] Delegating task to {agent_name}...")
    print()


async def main() -> None:
    print("====================================================")
    print("         VIBE BUTLER - PERSONAL CONCIERGE           ")
    print("           Multi-Agent capability Demo              ")
    print("====================================================")

    # Initialize in-memory sessions
    session_service = InMemorySessionService()
    session = session_service.create_session_sync(
        user_id="demo_user", app_name="vibe-butler"
    )
    
    # Initialize agent runner
    runner = Runner(
        agent=root_agent, session_service=session_service, app_name="vibe-butler"
    )

    # 1. Calendar Inquiry (Delegates to CalendarAgent)
    await run_query(runner, session.id, "What's on my calendar for 2026-06-20?")

    # 2. Research Query (Delegates to ResearchAgent)
    await run_query(runner, session.id, "Research AI security papers in my knowledge base")

    # 3. Sensitive Action (Delegates to DigestEmailAgent, triggers HITL)
    await run_query(runner, session.id, "Send a daily digest email to client@example.com")


if __name__ == "__main__":
    asyncio.run(main())
