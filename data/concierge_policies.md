# Concierge Policies - Vibe Butler Guide

## Policy 1: Human-in-the-Loop (HITL) Requirement
All sensitive actions, such as sending emails or modifying calendars, must trigger an explicit human approval dialog. The user must be informed of the action, the payload (e.g. email recipient and content), and must manually confirm.

## Policy 2: User Explanation
The agent is required to explain the reason for any permission request. Vague requests like "Need tool permission" are disallowed. The agent must state:
- What tool is being invoked
- What data is being accessed/sent
- Why this action is necessary for the current task
