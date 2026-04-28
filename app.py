import random
import streamlit as st
from dotenv import load_dotenv

load_dotenv()

from logic_utils import (
    check_guess,
    get_range_for_difficulty,
    parse_guess,
    update_score,
)
from hint_coach import get_hint

st.set_page_config(page_title="Glitchy Guesser", page_icon="🎮")

st.title("🎮 Game Glitch Investigator")
st.caption("An AI-generated guessing game. Something is off.")

st.sidebar.header("Settings")

difficulty = st.sidebar.selectbox(
    "Difficulty",
    ["Easy", "Normal", "Hard"],
    index=1,
)

attempt_limit_map = {
    "Easy": 6,
    "Normal": 8,
    "Hard": 5,
}
attempt_limit = attempt_limit_map[difficulty]

low, high = get_range_for_difficulty(difficulty)

st.sidebar.caption(f"Range: {low} to {high}")
st.sidebar.caption(f"Attempts allowed: {attempt_limit}")

if "difficulty" not in st.session_state:
    st.session_state.difficulty = difficulty

if "secret" not in st.session_state or st.session_state.difficulty != difficulty:
    st.session_state.difficulty = difficulty
    st.session_state.secret = random.randint(low, high)
    st.session_state.attempts = 0
    st.session_state.score = 0
    st.session_state.status = "playing"
    st.session_state.history = []

if "attempts" not in st.session_state:
    st.session_state.attempts = 0

if "score" not in st.session_state:
    st.session_state.score = 0

if "status" not in st.session_state:
    st.session_state.status = "playing"

if "history" not in st.session_state:
    st.session_state.history = []

st.subheader("Make a guess")

st.info(
    f"Guess a number between {low} and {high}. "
    f"Attempts left: {attempt_limit - st.session_state.attempts}"
)

attempts_used = min(st.session_state.attempts, attempt_limit)
st.progress(
    attempts_used / attempt_limit,
    text=f"Attempts used: {attempts_used}/{attempt_limit}",
)

st.markdown("**Guess History**")
if st.session_state.history:
    st.caption("  •  ".join(str(guess) for guess in st.session_state.history))
else:
    st.caption("No guesses yet.")

with st.expander("Developer Debug Info"):
    st.write("Secret:", st.session_state.secret)
    st.write("Attempts:", st.session_state.attempts)
    st.write("Score:", st.session_state.score)
    st.write("Difficulty:", difficulty)
    st.write("History:", st.session_state.history)

raw_guess = st.text_input(
    "Enter your guess:",
    key=f"guess_input_{difficulty}"
)

col1, col2, col3 = st.columns(3)
with col1:
    submit = st.button("Submit Guess 🚀")
with col2:
    new_game = st.button("New Game 🔁")
with col3:
    show_hint = st.checkbox("Show hint", value=True)

if new_game:
    st.session_state.secret = random.randint(low, high)
    st.session_state.attempts = 0
    st.session_state.score = 0
    st.session_state.status = "playing"
    st.session_state.history = []
    st.rerun()

if st.session_state.status != "playing":
    if st.session_state.status == "won":
        st.success("🎉 You won!")
        score_col, secret_col = st.columns(2)
        with score_col:
            st.metric("Final Score", st.session_state.score)
        with secret_col:
            st.metric("Secret Number", st.session_state.secret)
        st.info("Start a new game to play again.")
    else:
        st.error("💥 Game over")
        score_col, secret_col = st.columns(2)
        with score_col:
            st.metric("Final Score", st.session_state.score)
        with secret_col:
            st.metric("Secret Number", st.session_state.secret)
        st.info("Start a new game to try again.")
    st.stop()

if submit:
    st.session_state.attempts += 1

    ok, guess_int, err = parse_guess(raw_guess)

    if not ok:
        st.session_state.history.append(raw_guess)
        st.error(err)
    else:
        st.session_state.history.append(guess_int)

        outcome = check_guess(guess_int, st.session_state.secret)
        hint_message = {
            "Win": "🎉 Correct!",
            "Too High": "📉 Go LOWER!",
            "Too Low": "📈 Go HIGHER!",
        }[outcome]

        if show_hint:
            st.warning(hint_message)

        st.session_state.score = update_score(
            current_score=st.session_state.score,
            outcome=outcome,
            attempt_number=st.session_state.attempts,
        )

        if outcome == "Win":
            st.balloons()
            st.session_state.status = "won"
            st.success(
                f"You won! The secret was {st.session_state.secret}. "
                f"Final score: {st.session_state.score}"
            )
        else:
            if st.session_state.attempts >= attempt_limit:
                st.session_state.status = "lost"
                st.error(
                    f"Out of attempts! "
                    f"The secret was {st.session_state.secret}. "
                    f"Score: {st.session_state.score}"
                )

st.divider()

st.subheader("🤖 Hint Coach")
st.caption("Ask the AI coach for strategy advice. It won't reveal the secret.")

hint_query = st.text_input(
    "Ask the hint coach for strategy advice...",
    key="hint_query_input",
)

if st.button("Get Hint"):
    if not hint_query.strip():
        st.warning("Type a question for the hint coach first.")
    else:
        game_context = {
            "difficulty": difficulty,
            "attempts_used": st.session_state.attempts,
            "attempts_remaining": attempt_limit - st.session_state.attempts,
        }
        with st.spinner("Coach is thinking..."):
            response = get_hint(hint_query, game_context)
        st.info(response)

st.divider()
st.caption("Built by an AI that claims this code is production-ready.")
