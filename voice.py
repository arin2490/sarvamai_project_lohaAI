import base64
import os
import streamlit as st
from sarvamai import SarvamAI

_client = None


def get_client():
    """Return a cached SarvamAI client using env var or st.secrets."""
    global _client
    if _client is None:
        api_key = os.environ.get("SARVAM_API_KEY") or st.secrets["SARVAM_API_KEY"]
        _client = SarvamAI(api_subscription_key=api_key)
    return _client


def listen(audio):
    """Recording -> (text, language)."""
    r = get_client().speech_to_text.transcribe(
        file=audio, model="saaras:v3",
        mode="codemix", language_code="unknown")
    return r.transcript, r.language_code


def speak(text, language):
    """Text -> audio the browser can play."""
    supported = {f"{c}-IN" for c in "en hi bn ta te kn ml mr gu pa od".split()}
    if language not in supported:
        language = "en-IN"
    r = get_client().text_to_speech.convert(
        text=text, model="bulbul:v3",
        language_code=language, speaker="shubh")
    return base64.b64decode(r.audios[0])

    
