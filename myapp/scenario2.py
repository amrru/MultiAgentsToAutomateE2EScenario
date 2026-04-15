"""
Multi-Agent QA System: Jira Bug Analyst + Playwright Automation
Optimized for reliability, clarity, and smooth execution.
"""

import asyncio
import logging
import os
import sys

# ── Must be first on Windows ──
if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.conditions import TextMentionTermination
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_agentchat.ui import Console
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_ext.tools.mcp import StdioServerParams, McpWorkbench

# ── Logging ──
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger(__name__)

# ─────────────────────────────────────────────
# Configuration (edit here or move to .env)
# ─────────────────────────────────────────────
JIRA_URL        = "https://testingcompt.atlassian.net/"
JIRA_USERNAME   = "amrkhaleds496@gmail.com"
JIRA_API_TOKEN  = (
    "ATATT3xFfGF0OVu7f1joraiU1CCipYVLpJq2r0-2tCPQdJGq7sdqdlp3_lZriFFU53Xv0ib20tZ"
    "__SAD3EF9nCaj2XeWmsC2BjyF6_ZF4XNWUNmn6xQdidqEWnY_y0ROIBTEiUBlpGYY4Moy5cQUN"
    "94nLVWIjjHss9yx176Gc-HM12h4dzGjffE=B6772BAA"
)
OPENROUTER_API_KEY = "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"
MODEL_NAME         = "google/gemini-2.0-flash-001"

TARGET_URL = "https://rahulshettyacademy.com/seleniumPractise/#/"
JIRA_JQL   = "project = SCRUM AND issuetype = Bug ORDER BY created DESC"

MAX_TURNS          = 35
MCP_TIMEOUT_SECS   = 120

# ── Minimal Windows-compatible environment for subprocesses ──
_WIN_ENV = {k: os.environ.get(k, v) for k, v in {
    "PATH":        "",
    "APPDATA":     "",
    "LOCALAPPDATA":"",
    "USERPROFILE": "",
    "SystemRoot":  "C:\\Windows",
    "TEMP":        "",
    "TMP":         "",
    "HOMEDRIVE":   "C:",
    "HOMEPATH":    "",
    "COMSPEC":     "C:\\Windows\\system32\\cmd.exe",
}.items()}


# ─────────────────────────────────────────────
# Server parameter factories
# ─────────────────────────────────────────────
def _jira_server() -> StdioServerParams:
    return StdioServerParams(
        command="uvx",
        args=["mcp-atlassian"],
        env={
            **_WIN_ENV,
            "JIRA_URL":           JIRA_URL,
            "JIRA_USERNAME":      JIRA_USERNAME,
            "JIRA_API_TOKEN":     JIRA_API_TOKEN,
            "CONFLUENCE_URL":     "",
            "CONFLUENCE_USERNAME":"",
            "CONFLUENCE_API_TOKEN":"",
            "TOOLSETS":           "all",
        },
        read_timeout_seconds=MCP_TIMEOUT_SECS,
    )


def _playwright_server() -> StdioServerParams:
    return StdioServerParams(
        command="npx",
        args=["-y", "@playwright/mcp@latest"],
        env={**_WIN_ENV},
        read_timeout_seconds=MCP_TIMEOUT_SECS,
    )


# ─────────────────────────────────────────────
# Agent system messages
# ─────────────────────────────────────────────
BUG_ANALYST_PROMPT = f"""\
You are a Bug Analyst specializing in Jira defect analysis.

Tasks:
1. Use your Jira tools to search for recent bugs with JQL:
   {JIRA_JQL}
2. Read each bug description carefully.
3. Identify recurring issues or common patterns across the bugs.
4. Design a detailed smoke-test user flow for:
   {TARGET_URL}

Smoke-test requirements:
- Numbered, step-by-step instructions.
- Exact URLs to visit.
- Exact user actions (what to click, type, submit).
- Expected outcome for each step.

After listing all steps, output exactly (on its own line):
HANDOFF TO AUTOMATION
"""

AUTOMATION_AGENT_PROMPT = f"""\
You are a Playwright MCP automation expert.

═══════════════════════════════════════════
PLAYWRIGHT MCP — MANDATORY WORKFLOW
═══════════════════════════════════════════

For EVERY user interaction, follow these three micro-steps:
  1. browser_snapshot()            ← always first
  2. Identify target element ref   ← read snapshot output
  3. browser_click/type/etc(ref)   ← use exact ref from snapshot

Refs look like: [ref=e12] — use the value (e.g. "e12") only.
NEVER pass CSS selectors as refs.

Tool reference:
  browser_navigate(url)            → go to a URL (no snapshot needed before)
  browser_snapshot()               → capture current page state + refs
  browser_click(ref)               → click element by ref
  browser_type(ref, text)          → type into element by ref
  browser_select_option(ref, val)  → select dropdown option by ref
  browser_take_screenshot()        → capture a screenshot

Snapshot tips:
  - Search for keywords: 'search', 'input', 'button', 'cart', 'checkout'
  - If the target element is missing, call browser_navigate + re-snapshot

Wait for bugAnalyst to output "HANDOFF TO AUTOMATION", then execute all steps.

After every step report: PASS ✅ or FAIL ❌ with a brief reason.
Take a screenshot after each major action.

When ALL steps are complete, output exactly (on its own line):
TESTING COMPLETE
"""

TASK_DESCRIPTION = f"""\
BugAnalyst:
1. Search for recent bugs in project SCRUM on Jira.
   JQL: {JIRA_JQL}
2. Analyze the bugs and design a smoke-test user flow.
3. Target URL: {TARGET_URL}

AutomationAgent:
After HANDOFF TO AUTOMATION, run the full smoke test via Playwright MCP.
Remember: ALWAYS call browser_snapshot() before every interaction.
Never pass CSS selectors as refs — only use refs from live snapshots.
"""


# ─────────────────────────────────────────────
# Main
# ─────────────────────────────────────────────
async def main() -> None:
    logger.info("Starting multi-agent QA session…")

    jira_wb_ctx      = McpWorkbench(_jira_server())
    playwright_wb_ctx = McpWorkbench(_playwright_server())

    async with jira_wb_ctx as jira_wb, playwright_wb_ctx as pw_wb:

        model_client = OpenAIChatCompletionClient(
            model=MODEL_NAME,
            base_url="https://openrouter.ai/api/v1",
            api_key=OPENROUTER_API_KEY,
            model_info={
                "vision":           False,
                "function_calling": True,
                "json_output":      False,
                "family":           "unknown",
                "structured_output": False,
            },
        )

        try:
            bug_analyst = AssistantAgent(
                name="bugAnalyst",
                model_client=model_client,
                workbench=jira_wb,
                system_message=BUG_ANALYST_PROMPT,
            )

            pw_agent = AssistantAgent(
                name="automationAgent",
                model_client=model_client,
                workbench=pw_wb,
                system_message=AUTOMATION_AGENT_PROMPT,
            )

            team = RoundRobinGroupChat(
                participants=[bug_analyst, pw_agent],
                termination_condition=TextMentionTermination("TESTING COMPLETE"),
                max_turns=MAX_TURNS,
            )

            await Console(team.run_stream(task=TASK_DESCRIPTION))
            logger.info("Session completed successfully.")

        finally:
            await model_client.close()
            logger.info("Model client closed.")


if __name__ == "__main__":
    asyncio.run(main())