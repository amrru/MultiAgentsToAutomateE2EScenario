# genai.py
import os
from dotenv import load_dotenv
from openai import OpenAI
import sys
sys.stdout.reconfigure(encoding='utf-8')

# ── Setup ────────────────────────────────────────────
load_dotenv()

client = OpenAI(
    api_key=os.getenv("OPENROUTER_API_KEY"),
    base_url="https://openrouter.ai/api/v1",
)

MODEL = "google/gemma-3-4b-it:free"

# ── Prompt Templates ─────────────────────────────────
system_prompt = """
You are a senior QA engineer with expertise in software testing.
Your job is to generate clear, structured test cases from user stories.

For each user story, generate test cases in this exact format:

Test Case ID: TC_001
Title: [short title]
Description: [what this test case verifies]
Steps:
  1. [first action]
  2. [second action]
Expected Result: [what should happen]
---

Rules:
- Always cover the happy path (normal flow)
- Always cover at least 2 edge cases
- Be specific, not vague
- Number each test case
"""

# ── Agent Function ────────────────────────────────────
def generate_test_cases(user_story: str) -> str:
    """
    Takes a user story as input,
    sends it to the AI model,
    and returns generated test cases as a string.
    """

    user_prompt = f"""
    User Story:
    {user_story}

    Generate test cases for the above user story.
    """

    response = client.chat.completions.create(
        model=MODEL,
        messages=[
    {"role": "user", "content": system_prompt + "\n\n" + user_prompt},
    ]
    )

    return response.choices[0].message.content


# ── Main Entry Point ──────────────────────────────────
if __name__ == "__main__":

    # Example user story
    story = """
    As a user, I want to log in with my email and password
    so that I can access my personal dashboard.
    """

    print("🧪 Generating test cases...\n")
    result = generate_test_cases(story)
    print(result)