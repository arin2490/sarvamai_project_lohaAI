# Loha AI

Voice-first AI rehearsal app for preparing and practicing difficult conversations.

## Setup & Run Locally

1. Install dependencies:
   ```bash
   pip install -r requirements.txt
   ```

2. Add your Sarvam API key using either method:
   - **Secrets file:** Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and replace the placeholder with your `SARVAM_API_KEY`.
   - **Environment variable:**
     ```bash
     export SARVAM_API_KEY="your-sarvam-api-key"
     ```

3. Start the app:
   ```bash
   streamlit run app.py
   ```

## Sharing / Deploying Without Exposing Your Key

- `.streamlit/secrets.toml` is listed in `.gitignore`, so your API key is never committed to Git.
- To let someone else use the app **with your key** without seeing it, deploy `app.py` to [Streamlit Community Cloud](https://share.streamlit.io) and add `SARVAM_API_KEY = "your-sarvam-api-key"` under **App Settings → Secrets**.
- If someone clones the repository directly, they can run it by adding their own `SARVAM_API_KEY` via `.streamlit/secrets.toml` or an environment variable.
