import base64
import streamlit as st
from sarvamai import SarvamAI

client = SarvamAI(api_subscription_key=st.secrets["SARVAM_API_KEY"])

def listen(audio):
    """Recording -> (text, language)."""
    r = client.speech_to_text.transcribe(
        file=audio, model="saaras:v3",
        mode="codemix", language_code="unknown")
    return r.transcript, r.language_code

def speak(text, language):
    """Text -> audio the browser can play."""
    r = client.text_to_speech.convert(
        text=text, model="bulbul:v3",
        language_code=language, speaker="shubh")
    return base64.b64decode(r.audios[0])

    
