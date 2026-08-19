"""
STEP 1: A minimal agent loop with ONE tool.

Run this on your own laptop with:  ANTHROPIC_API_KEY=sk-... python agent_step1.py

What this file teaches:
  1. TOOL      - a Python function + a JSON "schema" describing it to the model
  2. STATE     - the growing `messages` list that IS the agent's memory
  3. AUTONOMY  - the while-loop that keeps going until Claude says "I'm done"
"""

import os
import json
from pptx import Presentation
from pptx.util import Inches, Pt
import anthropic
from dotenv import load_dotenv

load_dotenv()  # reads the .env file in this folder and loads ANTHROPIC_API_KEY into the environment

client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from your environment

# ---------------------------------------------------------------------------
# 1. THE TOOL
#    A tool is really two things: (a) a real Python function that does work,
#    and (b) a plain-English + JSON description so the MODEL knows the tool
#    exists and how to call it. The model never runs the code itself -- it
#    just outputs "please call create_pptx_slide with these arguments" and
#    YOUR code is the one that actually executes it.
# ---------------------------------------------------------------------------

# Global slide deck the tool will build up across multiple calls.
deck = Presentation()


def create_pptx_slide(title: str, bullet_points: list[str]) -> str:
    """The real function. This is 100% ordinary Python -- no AI involved."""
    layout = deck.slide_layouts[1]  # "Title and Content" layout
    slide = deck.slides.add_slide(layout)
    slide.shapes.title.text = title

    body = slide.placeholders[1].text_frame
    body.clear()
    for i, point in enumerate(bullet_points):
        p = body.paragraphs[0] if i == 0 else body.add_paragraph()
        p.text = point
        p.font.size = Pt(18)

    return f"Slide '{title}' added with {len(bullet_points)} bullet points."


# The JSON description the MODEL reads. Notice: no code in here, just a
# contract. This is the exact thing that makes an LLM into an "agent" --
# it's being told what levers exist in the world it can pull.
TOOLS = [
    {
        "name": "create_pptx_slide",
        "description": "Add one slide with a title and bullet points to the presentation being built.",
        "input_schema": {
            "type": "object",
            "properties": {
                "title": {"type": "string"},
                "bullet_points": {
                    "type": "array",
                    "items": {"type": "string"},
                },
            },
            "required": ["title", "bullet_points"],
        },
    }
]


# ---------------------------------------------------------------------------
# 2. STATE
#    `messages` is the entire memory of this agent. There is no database,
#    no hidden memory -- if it's not in this list, the model has no idea
#    it happened. Every tool call and tool result gets appended here.
# ---------------------------------------------------------------------------

def run_agent(user_request: str):
    messages = [{"role": "user", "content": user_request}]

    # -----------------------------------------------------------------
    # 3. AUTONOMY OVER THE LOOP
    #    This while-loop IS the agent. Each pass: send state to the
    #    model -> did it ask for a tool? -> run the tool -> append the
    #    result -> loop again. It stops when Claude responds with plain
    #    text instead of a tool call (stop_reason == "end_turn").
    # -----------------------------------------------------------------
    max_iterations = 10  # safety valve -- never let a bug spin forever
    for step in range(max_iterations):
        response = client.messages.create(
            model="claude-sonnet-5",
            max_tokens=1024,
            tools=TOOLS,
            messages=messages,
        )

        messages.append({"role": "assistant", "content": response.content})

        if response.stop_reason != "tool_use":
            # Claude gave a final text answer -> the loop ends here.
            final_text = next(
                (b.text for b in response.content if b.type == "text"), ""
            )
            print(f"\n[Agent finished after {step + 1} step(s)]: {final_text}")
            return

        # Claude asked to call one or more tools. Execute each one.
        tool_results = []
        for block in response.content:
            if block.type != "tool_use":
                continue
            print(f"[Step {step + 1}] Claude is calling: {block.name}({block.input})")

            if block.name == "create_pptx_slide":
                result = create_pptx_slide(**block.input)
            else:
                result = f"Unknown tool: {block.name}"

            tool_results.append(
                {
                    "type": "tool_result",
                    "tool_use_id": block.id,
                    "content": result,
                }
            )

        # This is the crucial "loop back" step: the tool's output becomes
        # the next user turn, so Claude can see what happened and decide
        # what to do next (call another tool, or wrap up).
        messages.append({"role": "user", "content": tool_results})

    print("[Agent stopped: hit max_iterations safety limit]")


if __name__ == "__main__":
    run_agent(
        "Create a 3-slide presentation about the water cycle for a 5th grade "
        "class: one slide on evaporation, one on condensation, one on precipitation."
    )
    deck.save("water_cycle.pptx")
    print("Saved water_cycle.pptx")
