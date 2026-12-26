import base64
import streamlit as st
from sarvamai import SarvamAI

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = SarvamAI(api_subscription_key=st.secrets["SARVAM_API_KEY"])
    return _client


def listen(audio):
    """Recording -> (text, language)."""
    r = _get_client().speech_to_text.transcribe(
        file=audio, model="saaras:v3",
        mode="codemix", language_code="unknown")
    return r.transcript, r.language_code


def speak(text, language):
    """Text -> audio the browser can play."""
    supported = {f"{c}-IN" for c in "en hi bn ta te kn ml mr gu pa od".split()}
    if language not in supported:
        language = "en-IN"
    r = _get_client().text_to_speech.convert(
        text=text, model="bulbul:v3",
        language_code=language, speaker="shubh")
    return base64.b64decode(r.audios[0])

    
