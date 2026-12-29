import base64
import io
import os
import wave
import streamlit as st
from sarvamai import SarvamAI

MAX_STT_SECONDS = 28

_client = None
_client_key = None


def get_client():
    """Return a cached SarvamAI client using env var or st.secrets."""
    global _client, _client_key
    api_key = (os.environ.get("SARVAM_API_KEY") or st.secrets["SARVAM_API_KEY"]).strip()
    if _client is None or _client_key != api_key:
        _client = SarvamAI(api_subscription_key=api_key)
        _client_key = api_key
    return _client


def _split_wav_chunks(raw_bytes, max_seconds=MAX_STT_SECONDS):
    """Split WAV bytes into <= max_seconds chunks, or return None if not needed."""
    try:
        with wave.open(io.BytesIO(raw_bytes), "rb") as wf:
            framerate = wf.getframerate()
            nframes = wf.getnframes()
            if framerate <= 0 or nframes / framerate <= max_seconds:
                return None
            params = wf.getparams()
            chunk_frames = int(framerate * max_seconds)
            chunks = []
            while True:
                frames = wf.readframes(chunk_frames)
                if not frames:
                    break
                buf = io.BytesIO()
                with wave.open(buf, "wb") as out:
                    out.setparams(params)
                    out.writeframes(frames)
                chunks.append(("chunk.wav", buf.getvalue(), "audio/wav"))
            return chunks
    except wave.Error:
        return None


def listen(audio):
    """Recording -> (text, language)."""
    client = get_client()
    raw = audio.getvalue() if hasattr(audio, "getvalue") else None
    chunks = _split_wav_chunks(raw) if raw else None
    if chunks:
        transcripts = []
        lang = "en-IN"
        for chunk in chunks:
            r = client.speech_to_text.transcribe(
                file=chunk, model="saaras:v3",
                mode="codemix", language_code="unknown")
            if r.transcript:
                transcripts.append(r.transcript.strip())
            if r.language_code and lang == "en-IN":
                lang = r.language_code
        return " ".join(transcripts), lang

    r = client.speech_to_text.transcribe(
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

    
