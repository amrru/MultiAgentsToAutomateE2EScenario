import asyncio
from autogen_agentchat.teams import RoundRobinGroupChat
from autogen_agentchat.ui import Console
from autogen_ext.agents.web_surfer import MultimodalWebSurfer
from autogen_ext.models.openai import OpenAIChatCompletionClient

async def main():
    model_client = OpenAIChatCompletionClient(
        model="meta-llama/llama-3.2-11b-vision-instruct:free",  # ← Free + vision + tool use
        base_url="https://openrouter.ai/api/v1",
        api_key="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",
        model_info={
            "vision": True,             # ← llama-3.2-11b supports vision
            "function_calling": True,
            "json_output": True,
            "structured_output": True,
            "family": "unknown",
        }
    )

    web_surfer_agent = MultimodalWebSurfer(
        name="WebSurfer",
        model_client=model_client,
        headless=False,
        animate_actions=True,
        start_page="https://duckduckgo.com",  # ← Matches the task
    )

    agent_team = RoundRobinGroupChat(
        participants=[web_surfer_agent],
        max_turns=5
    )

    await Console(agent_team.run_stream(
        task="Go to https://duckduckgo.com and search for 'barcelona' and summarize what you find"
    ))

    await web_surfer_agent.close()
    await model_client.close()

asyncio.run(main())