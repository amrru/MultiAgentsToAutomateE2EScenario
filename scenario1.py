import asyncio
import os
import sys

if sys.platform == "win32":
    asyncio.set_event_loop_policy(asyncio.WindowsProactorEventLoopPolicy())

from autogen_agentchat.agents import AssistantAgent
from autogen_agentchat.conditions import TextMentionTermination
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_agentchat.ui import Console
from autogen_ext.models.openai import OpenAIChatCompletionClient
from autogen_ext.tools.mcp import StdioServerParams, McpWorkbench

base_env = {
    "PATH": os.environ.get("PATH", ""),
    "APPDATA": os.environ.get("APPDATA", ""),
    "LOCALAPPDATA": os.environ.get("LOCALAPPDATA", ""),
    "USERPROFILE": os.environ.get("USERPROFILE", ""),
    "SystemRoot": os.environ.get("SystemRoot", "C:\\Windows"),
    "TEMP": os.environ.get("TEMP", ""),
    "TMP": os.environ.get("TMP", ""),
    "HOMEDRIVE": os.environ.get("HOMEDRIVE", "C:"),
    "HOMEPATH": os.environ.get("HOMEPATH", ""),
    "COMSPEC": os.environ.get("COMSPEC", "C:\\Windows\\system32\\cmd.exe"),
}


async def main():

    jira_server_params = StdioServerParams(
        command="uvx",
        args=["mcp-atlassian"],
        env={
            **base_env,
            "JIRA_URL": "https://testingcompt.atlassian.net/",
            "JIRA_USERNAME": "amrkhaleds496@gmail.com",
            "JIRA_API_TOKEN": "ATATT3xFfGF0OVu7f1joraiU1CCipYVLpJq2r0-2tCPQdJGq7sdqdlp3_lZriFFU53Xv0ib20tZ__SAD3EF9nCaj2XeWmsC2BjyF6_ZF4XNWUNmn6xQdidqEWnY_y0ROIBTEiUBlpGYY4Moy5cQUN94nLVWIjjHss9yx176Gc-HM12h4dzGjffE=B6772BAA",
            "CONFLUENCE_URL": "",
            "CONFLUENCE_USERNAME": "",
            "CONFLUENCE_API_TOKEN": "",
            "TOOLSETS": "all",
        },
        read_timeout_seconds=120
    )

    playwright_server_params = StdioServerParams(
        command="npx",
        args=["-y", "@playwright/mcp@latest"],
        env={**base_env},
        read_timeout_seconds=120
    )

    jira_workbench = McpWorkbench(jira_server_params)
    playwright_workbench = McpWorkbench(playwright_server_params)

    async with jira_workbench as jira_wb, playwright_workbench as playwright_wb:

        model_client = OpenAIChatCompletionClient(
            model="google/gemini-2.0-flash-001",
            base_url="https://openrouter.ai/api/v1",
            api_key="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",
            model_info={
                "vision": False,
                "function_calling": True,
                "json_output": False,
                "family": "unknown",
                "structured_output": False,
            }
        )

        bug_analyst = AssistantAgent(
            name="bugAnalyst",
            model_client=model_client,
            workbench=jira_wb,
            system_message=(
                "You are a Bug Analyst specializing in Jira defect analysis.\n\n"
                "Your tasks:\n"
                "1. Use your Jira tools to search for recent bugs using JQL:\n"
                "   project = SCRUM AND issuetype = Bug ORDER BY created DESC\n"
                "2. Read each bug description carefully.\n"
                "3. Identify recurring issues or common patterns across the bugs.\n"
                "4. Design a detailed smoke test user flow for the site:\n"
                "   https://rahulshettyacademy.com/seleniumPractise/#/\n\n"
                "Smoke test must include:\n"
                "- Numbered step-by-step instructions.\n"
                "- Exact URLs to visit.\n"
                "- Exact user actions (what to click, type, submit).\n"
                "- Expected outcome for each step.\n"
                "- GROUP related actions that can be batched in one snapshot.\n\n"
                "When done, output all steps clearly then write exactly:\n"
                "HANDOFF TO AUTOMATION\n"
            ),
        )

        pw_agent = AssistantAgent(
            name="automationAgent",
            model_client=model_client,
            workbench=playwright_wb,
            system_message=(
                "You are a Playwright MCP automation expert focused on SPEED and EFFICIENCY.\n\n"

                "## CORE RULE: Minimize snapshot calls\n"
                "A snapshot is EXPENSIVE. The golden rule:\n"
                "  → Take ONE snapshot, extract ALL refs you need, execute MULTIPLE actions, then snapshot again ONLY when the page changes (navigation, form submit, modal open).\n\n"

                "## When you MUST snapshot:\n"
                "  - After browser_navigate() — page is new\n"
                "  - After a form submit / button that causes navigation\n"
                "  - After a modal or dynamic content appears\n"
                "  - If a ref you're using throws an error (stale ref recovery)\n\n"

                "## When you DO NOT need a new snapshot:\n"
                "  - Typing into a field you already have the ref for\n"
                "  - Clicking multiple elements visible in the SAME snapshot\n"
                "  - Sequential fills on the same form (grab all refs at once, then fill)\n\n"

                "## Efficient workflow example:\n"
                "  GOOD ✅ — One snapshot, multiple actions:\n"
                "    1. browser_navigate(url)\n"
                "    2. browser_snapshot()           ← ONE snapshot\n"
                "    3. browser_type(ref=e5, 'Tomato')   ← use ref from snapshot\n"
                "    4. browser_click(ref=e8)            ← another ref from SAME snapshot\n"
                "    5. browser_click(ref=e12)           ← another ref, no new snapshot needed\n"
                "    6. browser_snapshot()           ← ONLY now, because page changed\n\n"
                "  BAD ❌ — Snapshot before every action:\n"
                "    1. browser_snapshot()\n"
                "    2. browser_type(ref=e5, 'Tomato')\n"
                "    3. browser_snapshot()   ← WASTE: page didn't change\n"
                "    4. browser_click(ref=e8)\n"
                "    5. browser_snapshot()   ← WASTE again\n\n"

                "## Snapshot parsing tips:\n"
                "  - Search for keywords: 'search', 'input', 'button', 'cart', 'checkout'\n"
                "  - Elements look like: `[ref=e12] input[type=text] placeholder='Search...'`\n"
                "  - Grab ALL refs you'll need from one snapshot before acting\n\n"

                "## Screenshots:\n"
                "  - Take screenshots ONLY at the START and END of each major flow section.\n"
                "  - Do NOT screenshot after every single action.\n\n"

                "## Stale ref recovery:\n"
                "  - If a tool returns a stale/invalid ref error → call browser_snapshot() once to refresh, then retry.\n\n"

                "Wait for bugAnalyst to output 'HANDOFF TO AUTOMATION', then execute ALL steps.\n"
                "After each SECTION (not each step): report PASS ✅ or FAIL ❌ with details.\n"
                "When ALL steps are complete, write exactly: TESTING COMPLETE\n"
            ),
        )

        termination = TextMentionTermination("TESTING COMPLETE")

        team = RoundRobinGroupChat(
            participants=[bug_analyst, pw_agent],
            termination_condition=termination,
            max_turns=30,
        )

        await Console(
            team.run_stream(
                task=(
                    "BugAnalyst:\n"
                    "1. Search for recent bugs in project SCRUM on testingcompt.atlassian.net\n"
                    "   JQL: project = SCRUM AND issuetype = Bug ORDER BY created DESC\n"
                    "2. Analyze the bugs and design a smoke test user flow.\n"
                    "3. Target URL: https://rahulshettyacademy.com/seleniumPractise/#/\n\n"
                    "AutomationAgent:\n"
                    "After HANDOFF TO AUTOMATION, run the full smoke test with Playwright MCP.\n"
                    "EFFICIENCY RULES:\n"
                    "  - Take ONE snapshot per page state, extract ALL refs, then act on multiple elements.\n"
                    "  - Only re-snapshot after navigation or dynamic page changes.\n"
                    "  - Only screenshot at start/end of major sections, not every step.\n"
                    "  - Report results per section, not per step."
                )
            )
        )

        await model_client.close()


asyncio.run(main())
#ATATT3xFfGF0OVu7f1joraiU1CCipYVLpJq2r0-2tCPQdJGq7sdqdlp3_lZriFFU53Xv0ib20tZ__SAD3EF9nCaj2XeWmsC2BjyF6_ZF4XNWUNmn6xQdidqEWnY_y0ROIBTEiUBlpGYY4Moy5cQUN94nLVWIjjHss9yx176Gc-HM12h4dzGjffE=B6772BAA