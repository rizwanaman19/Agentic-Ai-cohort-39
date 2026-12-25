"""A job-hunting agent: a model, three tools, and a loop.

Run:  uv run agent.py
      uv run agent.py "your own question here"
"""
import json
import os
import sys

from dotenv import load_dotenv
from openrouter import OpenRouter

from tools import FUNCTIONS, TOOLS

load_dotenv()  # reads your key and model from the .env file

MODEL = os.getenv("MODEL")
client = OpenRouter(api_key=os.environ["API_KEY"])

RULES = """
You are a job-hunting agent.

Your tasks:
1. Read the user's profile.
2. Search for multiple relevant job openings on himalayas.app.
3. Search using different relevant keywords if necessary.
4. Collect at least 5 suitable job opportunities if available.
5. Evaluate each job against the user's actual skills and experience.
6. Avoid duplicate job listings.
7. For each suitable job, draft one short, honest application letter
   under 150 words.
8. Save each application using save_application.

Important rules:
- Use only facts from the user's profile.
- Never invent skills or experience.
- Prefer entry-level, junior, trainee and internship positions.
- Clearly identify missing skills or experience.
- Do not apply to jobs automatically.
- Save a separate application draft for each suitable job.
- Finish with a summary of all selected jobs, their links,
  why they fit, and missing requirements.
- Mention himalayas.app as the source.

"""


def run_agent(question: str, max_steps: int = 20) -> str:
    messages = [
        {"role": "system", "content": RULES},
        {"role": "user", "content": question},
    ]
    for step in range(1, max_steps + 1):
        # 1. Ask the model what to do next.
        reply = client.chat.send(model=MODEL, messages=messages, tools=TOOLS).choices[0].message

        # 2. No tool requested? Then it is giving its final answer. Done.
        if not reply.tool_calls:
            return reply.content

        # 3. Otherwise: remember what it asked for...
        messages.append({
            "role": "assistant",
            "content": reply.content,
            "tool_calls": [
                {"id": c.id, "type": "function",
                 "function": {"name": c.function.name, "arguments": c.function.arguments}}
                for c in reply.tool_calls
            ],
        })
        # 4. ...run each tool ourselves, and hand the results back. Then loop.
        for call in reply.tool_calls:
            args = json.loads(call.function.arguments)
            print(f"step {step}: model calls {call.function.name}({str(args)[:120]})")
            try:
                result = FUNCTIONS[call.function.name](**args)
            except Exception as e:  # a failing tool must not crash the agent
                result = f"error: {e}"
            print(f"         result: {result[:200]}")
            messages.append({"role": "tool", "tool_call_id": call.id, "content": result})

    return "Stopped: too many steps."


if __name__ == "__main__":
    default = """Find 5 different jobs that match my profile.
                 Search using relevant keywords, evaluate each job,
                 and save a separate application draft for every suitable job. """
    question = " ".join(sys.argv[1:]) or default
    print("Q:", question, "\n")
    print("\nA:", run_agent(question))
