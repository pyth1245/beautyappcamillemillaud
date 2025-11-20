"""
NEOMA Beauty Contest – Commit & Reveal (Streamlit App)

Paste this file into Anaconda/Spyder as app.py (or any name you like).
To run with Streamlit:

    pip install streamlit requests
    streamlit run app.py

This app is self-contained: no other files are needed.
"""

import hashlib
from datetime import datetime, timezone

import requests
import streamlit as st


# -------------------------------------------------------------------
# CONFIGURATION
# -------------------------------------------------------------------

# Google Apps Script endpoint used for the game
API_URL = (
    "https://script.google.com/macros/s/"
    "AKfycbyNZNOE1DYNbd4GbGTISJsGrnJ4PYCuip0yjSw3Lr8KkD6-kadKI9mfpKNfiAHEWb0Osw"
    "/exec"
)

# Game timing in UTC (adapt if your teacher gives different dates)
COMMIT_DEADLINE_UTC = datetime(2025, 11, 30, 22, 59, 59, tzinfo=timezone.utc)
REVEAL_OPEN_UTC = datetime(2025, 10, 21, 22, 0, 0, tzinfo=timezone.utc)


# -------------------------------------------------------------------
# HELPER FUNCTIONS
# -------------------------------------------------------------------
def sha256_hex(text):
    """Return the SHA-256 hex digest of the given text."""
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def now_utc():
    """Return current time in UTC (timezone-aware)."""
    return datetime.now(timezone.utc)


def format_time_delta(target, now):
    """Return a human-readable difference between two datetimes."""
    delta = target - now
    total_seconds = int(delta.total_seconds())
    if total_seconds <= 0:
        return "0 seconds"

    days = total_seconds // 86400
    hours = (total_seconds % 86400) // 3600
    minutes = (total_seconds % 3600) // 60
    seconds = total_seconds % 60

    parts = []
    if days:
        parts.append(f"{days} day{'s' if days != 1 else ''}")
    if hours:
        parts.append(f"{hours} hour{'s' if hours != 1 else ''}")
    if minutes:
        parts.append(f"{minutes} minute{'s' if minutes != 1 else ''}")
    if seconds or not parts:
        parts.append(f"{seconds} second{'s' if seconds != 1 else ''}")
    return ", ".join(parts)


def post_to_api(payload):
    """
    Send JSON payload to API_URL.

    Returns (status_code, response_text).
    If error, returns (None, error_message).
    """
    try:
        resp = requests.post(API_URL, json=payload, timeout=15)
        return resp.status_code, resp.text
    except Exception as exc:
        return None, f"Network error while contacting server: {exc}"


# -------------------------------------------------------------------
# STREAMLIT PAGE CONFIG
# -------------------------------------------------------------------
st.set_page_config(
    page_title="NEOMA Beauty Contest – Commit & Reveal",
    page_icon="🎯",
    layout="centered",
)

# -------------------------------------------------------------------
# SIDEBAR
# -------------------------------------------------------------------
with st.sidebar:
    st.title("🎯 Beauty Contest")
    st.markdown(
        """
**Commit–Reveal Protocol**

1. **Commit phase**
   - Enter your **University ID**, **guess (0–100)**, and a secret **nonce**.
   - The app computes a hash and sends only the hash to the server.

2. **Reveal phase**
   - Re-enter the **same ID**, **guess**, and **nonce**.
   - The server checks that this matches your original commit.

⚠️ **Keep your nonce safe.**  
If you lose or change it, you cannot reveal correctly.
"""
    )

    st.markdown("---")
    st.markdown(f"**API endpoint:**  \n`{API_URL}`")

    now = now_utc()
    st.markdown("### Timing (UTC)")
    st.write(f"- Commit deadline: `{COMMIT_DEADLINE_UTC}`")
    if now < COMMIT_DEADLINE_UTC:
        st.info(f"⏳ Time left to commit: {format_time_delta(COMMIT_DEADLINE_UTC, now)}")
    else:
        st.error("⛔ Commit window is closed.")

    st.write(f"- Reveal opens: `{REVEAL_OPEN_UTC}`")
    if now < REVEAL_OPEN_UTC:
        st.warning(
            f"🔒 Reveal not open yet. Opens in: {format_time_delta(REVEAL_OPEN_UTC, now)}"
        )
    else:
        st.success("✅ Reveal window is open.")

    st.markdown("---")
    st.caption("Single-file Streamlit app – no external imports needed.")


# -------------------------------------------------------------------
# MAIN PAGE
# -------------------------------------------------------------------
st.title("NEOMA Beauty Contest – Commit & Reveal")

st.write(
    """
Use the **Commit** tab during the commit phase, and the **Reveal** tab once
the reveal phase is open.
"""
)

tab_commit, tab_reveal = st.tabs(["🔐 Commit", "📤 Reveal"])

# -------------------------------------------------------------------
# COMMIT TAB
# -------------------------------------------------------------------
with tab_commit:
    st.subheader("🔐 Commit Phase")

    now = now_utc()
    if now > COMMIT_DEADLINE_UTC:
        st.error(
            "The commit window is **closed**. You cannot submit new commits anymore."
        )
    else:
        st.success(
            f"Commit window is **OPEN** until `{COMMIT_DEADLINE_UTC}` (UTC).\n\n"
            f"Time left: {format_time_delta(COMMIT_DEADLINE_UTC, now)}"
        )

        st.markdown(
            """
Please enter:

- Your **University ID** (NEOMA ID)  
- Your **guess** (between 0 and 100)  
- A secret **nonce** (any random text you will remember)
"""
        )

        uni_id_commit = st.text_input("University ID", key="commit_id")
        guess_commit = st.number_input(
            "Your guess (0–100)",
            min_value=0,
            max_value=100,
            step=1,
            key="commit_guess",
        )
        nonce_commit = st.text_input(
            "Secret nonce (keep this safe!)",
            type="password",
            key="commit_nonce",
        )

        # Live preview of preimage and hash
        if uni_id_commit and nonce_commit:
            preimage_preview = (
                f"{uni_id_commit.strip()}|{int(guess_commit)}|{nonce_commit.strip()}"
            )
            hash_preview = sha256_hex(preimage_preview)
            with st.expander("Preview of your commit (local only)"):
                st.code(f"Preimage: {preimage_preview}", language="text")
                st.code(f"SHA-256 hash: {hash_preview}", language="text")
        else:
            st.info("Fill in University ID and nonce to preview your commit.")

        if st.button("Submit Commit", type="primary"):
            if not uni_id_commit.strip():
                st.error("University ID is required.")
            elif not nonce_commit.strip():
                st.error("Nonce cannot be empty.")
            else:
                preimage = (
                    f"{uni_id_commit.strip()}|{int(guess_commit)}|{nonce_commit.strip()}"
                )
                commit_hash = sha256_hex(preimage)

                payload = {
                    "kind": "commit",
                    "uni_id": uni_id_commit.strip(),
                    "commit": commit_hash,
                }

                status_code, response_text = post_to_api(payload)

                st.markdown("### ✅ Commit generated locally")
                st.code(f"Preimage: {preimage}", language="text")
                st.code(f"Commit hash (SHA-256): {commit_hash}", language="text")

                if status_code is None:
                    st.error(response_text)
                else:
                    st.markdown("### 🌐 Server response")
                    st.write(f"HTTP status code: `{status_code}`")
                    st.code(response_text, language="text")

                st.session_state["last_commit_preimage"] = preimage
                st.session_state["last_commit_hash"] = commit_hash


# -------------------------------------------------------------------
# REVEAL TAB
# -------------------------------------------------------------------
with tab_reveal:
    st.subheader("📤 Reveal Phase")

    now = now_utc()
    if now < REVEAL_OPEN_UTC:
        st.error(
            "The reveal window is **not open yet**.\n\n"
            f"It will open at `{REVEAL_OPEN_UTC}` (UTC)."
        )
    else:
        st.success("Reveal window is **OPEN**. You may reveal your guess now.")

        st.markdown(
            """
To reveal successfully, you must re-enter the **exact same**:

- University ID  
- Guess (0–100)  
- Secret nonce  

that you used during the commit phase.
"""
        )

        uni_id_reveal = st.text_input("University ID", key="reveal_id")
        guess_reveal = st.number_input(
            "Your original guess (0–100)",
            min_value=0,
            max_value=100,
            step=1,
            key="reveal_guess",
        )
        nonce_reveal = st.text_input(
            "Your original secret nonce",
            type="password",
            key="reveal_nonce",
        )

        if st.button("Submit Reveal", type="primary"):
            if not uni_id_reveal.strip():
                st.error("University ID is required.")
            elif not nonce_reveal.strip():
                st.error("Nonce cannot be empty.")
            else:
                payload = {
                    "kind": "reveal",
                    "uni_id": uni_id_reveal.strip(),
                    "number": int(guess_reveal),
                    "nonce": nonce_reveal.strip(),
                }

                status_code, response_text = post_to_api(payload)

                if status_code is None:
                    st.error(response_text)
                else:
                    st.markdown("### 🌐 Server response")
                    st.write(f"HTTP status code: `{status_code}`")
                    st.code(response_text, language="text")

                # Show local recomputation for understanding
                preimage = (
                    f"{uni_id_reveal.strip()}|{int(guess_reveal)}|{nonce_reveal.strip()}"
                )
                st.markdown("### 🔍 Local recomputation")
                st.code(f"Preimage: {preimage}", language="text")
                st.code(f"SHA-256 hash: {sha256_hex(preimage)}", language="text")
