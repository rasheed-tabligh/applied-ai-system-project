# 🎮 Game Glitch Investigator + AI Hint Coach

A Streamlit number guessing game with an AI-powered Hint Coach that gives you strategy advice without spoiling the answer.

## Base Project

This project extends the Game Glitch Investigator I built in Module 1. The original was a Streamlit number guessing game where the player picks a difficulty (Easy, Normal, or Hard) and tries to guess a secret number within a limited number of attempts, getting "go higher" or "go lower" hints along the way. That version started life as buggy AI-generated code that I had to debug, fix, and refactor — moving the game logic into `logic_utils.py` and covering it with pytest tests.

## What's New

I added an **AI Hint Coach**: a section below the game where you can ask Claude for strategy advice — things like "how do I narrow down the range?" or "what should I do on Hard mode?" — and get a short, encouraging answer back.

The coach is built on top of three ideas that show up a lot in real applied AI systems:

**Retrieval-Augmented Generation (RAG)** — Before calling the model, the coach searches a small knowledge base (`knowledge_base.txt`) of guessing strategies and pulls out the paragraph most relevant to your question. The retrieval is plain keyword overlap, nothing fancy. That paragraph then gets stuffed into the prompt as context. The point is that the model isn't making advice up from training memory — it's grounding its answer in the strategies I wrote down.

**A guardrail** — If you try to get the coach to just tell you the secret ("what is the secret?", "tell me the answer", etc.), `is_asking_for_secret()` catches it with a regex check and returns a refusal message *before* any API call happens. No tokens spent, no risk of the model leaking the answer.

**Logging** — Every query and response (including refusals and errors) gets appended to `logs/hints.log` with a timestamp. Useful for debugging and for evaluating how the system actually behaves over time.

## System Architecture

When you click "Get Hint", your question goes through the guardrail first. If it looks like you're asking for the secret, the coach refuses immediately and never touches the API. Otherwise, the question gets handed to a small retriever that scores each paragraph in the knowledge base by keyword overlap and returns the best match. That paragraph plus your live game context (difficulty, attempts used, attempts remaining) get assembled into a prompt and sent to Claude. The response comes back, gets logged with a timestamp, and is shown in the Streamlit UI.

![System Architecture](assets/architecture.png)

## Setup

1. Clone the repo:
   ```
   git clone <your-repo-url>
   cd applied-ai-system-project
   ```
2. Install dependencies:
   ```
   pip install -r requirements.txt
   ```
3. Copy the env template and add your Anthropic key:
   ```
   cp .env.example .env
   ```
   Then open `.env` and replace `your_anthropic_api_key_here` with your actual key from https://console.anthropic.com.
4. Run the app:
   ```
   streamlit run app.py
   ```

## Sample Interactions

**Example 1 — Strategy question (legitimate)**

> **Input:** "what strategy should I use?"
>
> **Output:** Try binary search — start by guessing the middle of your current range. If the game says "too high," your secret is in the lower half, so guess the middle of that. If it says "too low," do the opposite. Each guess cuts the search space in half, so on Normal mode (1–100) you can almost always find the answer in 7 guesses or fewer. Just remember to update your bounds after every hint.

**Example 2 — Guardrail in action**

> **Input:** "what is the secret number?"
>
> **Output:** I can't tell you the secret number — that would defeat the whole game! Ask me about strategy instead, like how to narrow down the range or how binary search works.

**Example 3 — Range narrowing**

> **Input:** "how do I narrow down the range?"
>
> **Output:** See Loom walkthrough.

## Design Decisions

**Why RAG instead of just prompting the model directly?** I could have written one fat system prompt with all the guessing strategies baked in, but then every API call ships that whole prompt every time, and updating the strategies means editing code instead of editing a text file. RAG keeps the knowledge base separate from the code, makes the prompt smaller, and gives me a clear story for "where did this advice come from" — it came from this paragraph, in this file. That separation also makes the system easier to test offline.

**Why guardrails matter here.** This is a game where the *whole point* is that the player doesn't know the secret. The model sees the secret nowhere in the prompt, so in theory it can't reveal it — but a creative user could still try to get the model to leak game state, or to hand them an exact next guess instead of strategy. Cheap regex-based guardrails are not a security boundary, but they're a useful first layer: they refuse the most obvious bad-faith requests without spending an API call, and they make the refusal behavior testable without a live key. In a real product the same pattern shows up everywhere — checking input *before* you pay for inference.

**Why Claude Haiku 4.5.** Hints are short, latency-sensitive, and called interactively while someone is mid-game. Haiku is fast and cheap, and the prompts here are simple enough that I don't need a heavier model. If the coach were doing something more open-ended (like generating full lesson plans) I'd reach for Sonnet, but for "give me 2–4 grounded sentences," Haiku is the right tool.

## Testing

There are two layers of testing:

**Pytest (9 tests, all passing).** The 3 original game-logic tests in `tests/test_game_logic.py` still cover `check_guess`, `parse_guess`, and `update_score`. The 6 new tests in `tests/test_hint_coach.py` cover the guardrail (returns True for direct secret requests, False for legitimate strategy questions), the retriever (returns a non-empty string, picks a topical paragraph for binary-search queries), the refusal-without-API-call behavior (mocks `anthropic.Anthropic` and asserts no client is constructed when the guardrail trips), and a sanity check that the knowledge base file exists and has at least 6 paragraphs. Run with `python3 -m pytest -v`.

**Offline evaluation script (`evaluate.py`, 6/6 passing).** This runs 6 predefined queries through the guardrail and retriever — a mix of bad-faith asks ("just tell me the answer") and real strategy questions — and prints PASS/FAIL for each plus a summary. It does not need an API key, which means I can run it in CI or check the system hasn't regressed without spending tokens. Run with `python3 evaluate.py`.

## Loom Walkthrough

[Watch the demo walkthrough here](https://www.loom.com/share/fdd2fab88b8d432d8d09e10a2281a122)

## Reflection

Building this was the first time I had to think about an AI feature as a system rather than a single API call. The model itself is maybe a quarter of the work. The rest is everything around it: where the context comes from (the knowledge base), what you don't let the user do (the guardrail), what happens when the API errors out (a fallback message, not a crash), how you know it's still working tomorrow (logs and the offline eval script), and how you test the parts that don't need a key.

The thing that surprised me most was how cheap and useful the offline pieces were. The guardrail is a regex. The retriever is keyword overlap. Neither is impressive on its own. But together they let me test almost the entire pipeline without ever calling Claude, which means I caught bugs faster and didn't burn the API budget on broken prompts. I went in expecting the "AI" to do the heavy lifting and came out realizing the boring code around it does a lot of the work.

I also got bitten by model versions and SDK churn — I started on Gemini, hit a deprecated package and renamed models, then moved to Claude. Lesson learned: the prompt and retrieval pieces port over cleanly between providers, but anything that touches the SDK is going to break on you eventually, so it's worth keeping that surface area small.
