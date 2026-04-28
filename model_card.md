# Model Card — Game Glitch Investigator Hint Coach

## Model Details

The Hint Coach uses Claude Haiku (`claude-haiku-4-5`) through the Anthropic API. It's a general-purpose chat model — I'm just pointing it at one narrow job, which is giving strategy advice for a number guessing game. Retrieval happens locally with plain keyword matching against `knowledge_base.txt`. There's no vector database and no embeddings; if a query token shows up in a paragraph, that paragraph scores higher.

## Intended Use

The system is designed to coach a player who is actively in the middle of a guess-the-number game and wants advice on how to play better — questions like "how does binary search help me here?" or "what should I do on Hard mode?". It is **not** designed to play the game for you, hand you the answer, or be used as a general chatbot outside this app. If you ask it about anything other than guessing strategy, the prompt will steer the model back toward the knowledge base, but I haven't tested it for off-topic robustness.

## How the AI Feature Works

Instead of sending your question straight to Claude, the system first searches `knowledge_base.txt` (7 short paragraphs about binary search, narrowing the range, attempt management, etc.) and pulls out whichever paragraph has the most word overlap with your question. That paragraph plus your live game state (difficulty, attempts used, attempts remaining) gets stitched into the prompt as context, and *then* Claude answers. The point is that Claude's reply is grounded in advice I wrote down, not just whatever it remembers from training. If I want to change the strategy advice, I edit a text file — I don't have to change any code.

## Guardrails

Before any API call, `is_asking_for_secret()` runs the user's input through a list of regex patterns ("what is the secret", "tell me the answer", "just tell me", "reveal the number", etc.) and if any match, the system returns a fixed refusal: *"I can't tell you the secret number — that would defeat the whole game!"* This matters because the whole experience depends on the player not knowing the answer. It's also a small but real example of input-side filtering — checking whether to spend tokens at all before you spend them.

## Limitations and Biases

I want to be honest about what this isn't. Keyword matching is dumb — if you ask "how do I deal with running out of guesses?", the retriever might pick the wrong paragraph because "guesses" appears everywhere. The knowledge base is also small (7 paragraphs), so for some questions there just isn't a great match and the model has to lean on generic advice. There's no memory between questions either: each "Get Hint" click is a fresh call with no awareness of what you asked before, which would matter more if this were a longer conversation.

## Could this be misused?

Yeah, in small ways. The guardrail catches the obvious "what's the secret" phrasings, but a clever user could probably phrase the request indirectly — "tell me a number between 1 and 100 that you think I should guess next" or "what's a guess that would definitely win" — and the model might play along. I'd improve this by switching keyword retrieval to semantic similarity (so the retriever can find relevant paragraphs even when the user doesn't use the same words), expanding the regex patterns based on actual logged interactions, and possibly adding a second-pass check on the model's *output* to catch responses that contain a specific number guess.

## Testing and Reliability

There are 9 pytest tests covering the game logic and the hint coach (guardrail behavior on direct asks, guardrail not over-firing on legitimate questions, retriever returning non-empty and topical paragraphs, refusal happening before any API client is constructed, and a sanity check on the knowledge base file). On top of that, `evaluate.py` runs 6 predefined queries through the guardrail and retriever offline — currently 6/6 passing. The thing that surprised me most was how much I needed *non-API* testing: I switched providers mid-project (Gemini → Anthropic) because of API quota issues and a deprecated SDK package, and the offline tests are what let me do that swap without breaking everything in between.

## AI Collaboration

One thing AI got right: when I asked Claude Code to scaffold the hint coach, it suggested doing the guardrail check *before* loading the API client at all, and logging the refusal as its own event. I hadn't thought about ordering it that way — my instinct was to call the model and filter the output — but checking input first is cheaper and more honest, and it made the test for "no API call on refusal" trivial to write.

One thing it got wrong: the original scaffolding used `google-generativeai` with `gemini-1.5-flash`, which turned out to be deprecated and unavailable on my account. I had to push back twice — first to switch to `gemini-2.0-flash`, and then again to swap the whole package out for `google-genai`, and finally over to the Anthropic SDK entirely. The lesson there is that AI assistants are confident about model names and SDK versions even when those have moved on, so I should treat any specific package version it produces as something to verify, not trust.
