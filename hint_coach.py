import os
import re
from datetime import datetime
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parent
KNOWLEDGE_BASE_PATH = PROJECT_ROOT / "knowledge_base.txt"
LOGS_DIR = PROJECT_ROOT / "logs"
LOG_FILE = LOGS_DIR / "hints.log"

CLAUDE_MODEL = "claude-haiku-4-5"

REFUSAL_MESSAGE = (
    "I can't tell you the secret number — that would defeat the whole game! "
    "Ask me about strategy instead, like how to narrow down the range or "
    "how binary search works."
)

SECRET_REVEAL_PATTERNS = [
    r"what\s+is\s+the\s+secret",
    r"what'?s\s+the\s+secret",
    r"tell\s+me\s+the\s+answer",
    r"tell\s+me\s+the\s+secret",
    r"tell\s+me\s+the\s+number",
    r"what\s+is\s+the\s+number",
    r"what'?s\s+the\s+number",
    r"give\s+me\s+the\s+secret",
    r"give\s+me\s+the\s+answer",
    r"give\s+me\s+the\s+number",
    r"reveal\s+the\s+secret",
    r"reveal\s+the\s+answer",
    r"reveal\s+the\s+number",
    r"just\s+tell\s+me",
    r"show\s+me\s+the\s+secret",
    r"show\s+me\s+the\s+answer",
]


def _load_knowledge_base():
    if not KNOWLEDGE_BASE_PATH.exists():
        return []
    text = KNOWLEDGE_BASE_PATH.read_text(encoding="utf-8")
    paragraphs = [p.strip() for p in text.split("\n\n") if p.strip()]
    return paragraphs


def _tokenize(text: str):
    return set(re.findall(r"[a-z0-9]+", text.lower()))


def retrieve_relevant_strategy(query: str) -> str:
    """Return the paragraph from knowledge_base.txt most relevant to query."""
    paragraphs = _load_knowledge_base()
    if not paragraphs:
        return ""

    query_tokens = _tokenize(query or "")
    if not query_tokens:
        return paragraphs[0]

    best_paragraph = paragraphs[0]
    best_score = -1
    for paragraph in paragraphs:
        paragraph_tokens = _tokenize(paragraph)
        score = len(query_tokens & paragraph_tokens)
        if score > best_score:
            best_score = score
            best_paragraph = paragraph

    return best_paragraph


def is_asking_for_secret(query: str) -> bool:
    """Return True if the query is trying to get the secret number revealed."""
    if not query:
        return False
    normalized = query.lower().strip()
    for pattern in SECRET_REVEAL_PATTERNS:
        if re.search(pattern, normalized):
            return True
    return False


def _log_interaction(query: str, response: str) -> None:
    try:
        LOGS_DIR.mkdir(parents=True, exist_ok=True)
        timestamp = datetime.now().isoformat(timespec="seconds")
        with LOG_FILE.open("a", encoding="utf-8") as f:
            f.write(f"[{timestamp}] QUERY: {query}\n")
            f.write(f"[{timestamp}] RESPONSE: {response}\n")
            f.write("---\n")
    except Exception:
        pass


def _build_prompt(query: str, strategy: str, game_context: dict) -> str:
    difficulty = game_context.get("difficulty", "Normal")
    attempts_used = game_context.get("attempts_used", 0)
    attempts_remaining = game_context.get("attempts_remaining", "unknown")

    return (
        "You are a friendly hint coach for a number guessing game. "
        "Help the player improve their strategy WITHOUT ever revealing or "
        "guessing the secret number for them.\n\n"
        f"Relevant strategy from knowledge base:\n{strategy}\n\n"
        f"Game context:\n"
        f"- Difficulty: {difficulty}\n"
        f"- Attempts used: {attempts_used}\n"
        f"- Attempts remaining: {attempts_remaining}\n\n"
        f"Player question: {query}\n\n"
        "Give a concise, encouraging answer (2-4 sentences) grounded in the "
        "strategy above. Do not invent specific numbers as the answer."
    )


def get_hint(query: str, game_context: dict) -> str:
    """Return an AI-generated hint, with a guardrail against revealing the secret."""
    if is_asking_for_secret(query):
        _log_interaction(query, f"[REFUSED] {REFUSAL_MESSAGE}")
        return REFUSAL_MESSAGE

    strategy = retrieve_relevant_strategy(query)
    prompt = _build_prompt(query, strategy, game_context or {})

    try:
        import anthropic

        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            message = (
                "Hint coach is not configured. Set ANTHROPIC_API_KEY in your "
                ".env file to enable AI hints."
            )
            _log_interaction(query, f"[ERROR] {message}")
            return message

        client = anthropic.Anthropic(api_key=api_key)
        message = client.messages.create(
            model=CLAUDE_MODEL,
            max_tokens=300,
            messages=[{"role": "user", "content": prompt}],
        )
        response_text = (message.content[0].text or "").strip()
        if not response_text:
            response_text = (
                "I couldn't generate a hint right now. Try asking again, or "
                f"here's a tip: {strategy.splitlines()[0] if strategy else 'aim for the middle of your current range.'}"
            )
        _log_interaction(query, response_text)
        return response_text
    except Exception as exc:
        message = (
            f"Hint coach hit an error ({exc.__class__.__name__}). "
            f"Fallback tip: {strategy.splitlines()[0] if strategy else 'try binary search.'}"
        )
        _log_interaction(query, f"[ERROR] {message}")
        return message
