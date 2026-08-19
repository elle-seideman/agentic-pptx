# Agentic PPTX Generator

A local AI agent that builds PowerPoint presentations: hand-built from scratch to
understand how agentic loops actually work, rather than relying on a framework.

## What this is (plain-English version)

I gave an AI model one specific job it's allowed to do: add a slide to a
PowerPoint file. Then I wrote a loop that keeps asking it "what next?" until it
says it's finished. The AI never touches the file directly, it just says what
it wants, and my code does the actual work. That separation is what makes the
system predictable and debuggable instead of a black box.

## What this is (technical version)

A minimal agent loop built directly on the Anthropic Messages API, no LangChain, no agent framework. The loop is intentionally hand-rolled so that
every core mechanic of an agentic system is visible and owned:

- **Tool**: `create_pptx_slide`, a plain Python function (using `python-pptx`)
  paired with a JSON schema describing it to the model. The model never
  executes code; it only requests a tool call, which the loop then runs.
- **State**: a single `messages` list. This *is* the agent's entire memory.
  Nothing persists outside it.
- **Autonomy**: a `while`/`for` loop that keeps making API calls, executing
  requested tool calls, and appending results back into `messages`, until the
  model responds with `stop_reason != "tool_use"` (i.e., it's done) or a
  `max_iterations` safety valve is hit.

## Why hand-rolled instead of a framework

Frameworks like LangChain are built to hide the loop from the developer, which
is exactly the part this project exists to understand. Building it manually
forces direct engagement with the failure modes (bad tool arguments, infinite
loops, partial results) that frameworks otherwise paper over.

## Setup

```powershell
# clone and enter the repo
git clone https://github.com/elle-seideman/agentic-pptx.git
cd agentic-pptx

# create and activate a virtual environment
python -m venv venv
.\venv\Scripts\Activate.ps1

# install dependencies
pip install -r requirements.txt
```

Create a `.env` file in the project root (not committed, see `.gitignore`)
containing:

```
ANTHROPIC_API_KEY=your-key-here
```

Then run:

```powershell
python agent_step1.py
```

This generates `water_cycle.pptx` in the project folder as a demo, printing
each tool call the agent makes along the way.

## Project status

- [x] **Step 1**: single tool, working end-to-end loop
- [ ] **Step 2**: a second tool, with Claude chaining multiple tool calls
- [ ] **Step 3**: error handling and recovery when a tool call fails

## Design decisions log

| Decision | Reasoning |
|---|---|
| Anthropic API over a local model | Reliable multi-step tool-calling; local small models are too inconsistent for structured document generation |
| `python-pptx` for document generation | Direct, well-documented library control over slide structure |
| Hand-rolled loop over LangChain | Learning value: every mechanic stays visible and debuggable |
