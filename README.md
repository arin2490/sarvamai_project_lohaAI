# Loha AI

**Loha AI** is a voice-first conversation rehearsal app powered by Streamlit and Sarvam AI (`saaras:v3` speech-to-text, `sarvam-105b` chat, and `bulbul:v3` text-to-speech). It helps you prepare for high-stakes conversations (negotiations, landlord disputes, salary talks, difficult feedback) by practicing against a realistic AI counterpart before the real conversation happens.

## What It Does

1. **Voice & Document Intake**
   - Describe your situation by voice (recordings over 28 seconds are automatically split into chunks and transcribed) and optionally attach reference documents (`.txt`, `.md`, `.csv`, `.json`, `.pdf`, `.docx`).
   - Answer up to three targeted follow-up questions, confirm the summary, choose opponent difficulty (`Easy`, `Normal`, `Hard`), and optionally set your **ideal outcome**, **acceptable outcome**, and **walk-away limit**.

2. **Live Role-Play & Suggested Replies**
   - Converse with an AI opponent tailored to your scenario in your own language, with spoken audio responses.
   - After each opponent turn, Loha AI generates **three suggested replies** (`firm`, `collaborative`, `risky`) in random order, grounded strictly in your context and documents. Tap a suggestion to send it and see its strategy type and reasoning, or reply by voice instead.

3. **Freeze & Coach Mode**
   - Pause the role-play at any time with **Freeze & Coach** to open a separate coaching panel.
   - Ask the coach (by text or voice) how to handle a specific claim or question based only on your context, documents, and transcript, then resume the rehearsal.

4. **Downloadable Preparation Report**
   - End any conversation at any point with **End conversation** to generate a downloadable Markdown (`.md`) report containing your context and targets, what was agreed vs. unresolved, the full speaker-labeled transcript, suggested replies shown per turn, and all coach advice.

5. **Multi-Session Workspace**
   - Manage multiple rehearsals from the sidebar, create new sessions, and rename or delete any chat at any time.

## How It Runs

- [`app.py`](app.py) — Streamlit UI, sidebar session management, chat loop, Freeze & Coach panel, and Markdown report builder.
- [`intake.py`](intake.py) — Voice/document intake flow, summary confirmation, difficulty, and optional outcome targets.
- [`opponent.py`](opponent.py) — Opponent persona generation, turn replies with validated/shuffled options, coach responses, and end-of-session summaries.
- [`voice.py`](voice.py) — Sarvam AI client setup (`SARVAM_API_KEY` from env or `st.secrets`), WAV chunking for >28s recordings, STT, and TTS.
- [`document.py`](document.py) — Text extraction and context formatting for uploaded documents.

## Deploying on Streamlit Community Cloud

1. Push this repository to GitHub (`.streamlit/secrets.toml` is ignored by `.gitignore` so your local key is never committed).
2. Go to [share.streamlit.io](https://share.streamlit.io), select your repository, and set **`app.py`** as the main file path.
3. Open **App Settings → Secrets** in Streamlit Cloud and add:
   ```toml
   SARVAM_API_KEY = "your-sarvam-api-key"
   ```
4. Deploy—anyone with the app URL can use Loha AI without needing their own API key: (https://sarvamaiprojectrehearsal-mjtjzpnvhmpdauhhtjtyz3.streamlit.app/)

## Running Locally

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```
2. Add your API key by copying `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml`:
   ```toml
   SARVAM_API_KEY = "your-sarvam-api-key"
   ```
   *(Or export it in your shell: `export SARVAM_API_KEY="your-sarvam-api-key"`.)*
3. Start the app:
   ```bash
   python3 -m streamlit run app.py
   ```
