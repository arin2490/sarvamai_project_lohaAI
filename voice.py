import base64
import io
import os
import wave
import streamlit as st
from sarvamai import SarvamAI
from sarvamai.errors import BadRequestError

MAX_STT_SECONDS = 28
MIN_STT_SECONDS = 0.2

_client = None
_client_key = None


def get_client():
    """Return a cached SarvamAI client using env var or st.secrets."""
    global _client, _client_key
    api_key = os.environ.get("SARVAM_API_KEY", "").strip()
    if not api_key:
        try:
            api_key = str(st.secrets["SARVAM_API_KEY"]).strip()
        except Exception:
            st.error(
                "Missing `SARVAM_API_KEY`. On Streamlit Community Cloud, open "
                "**Manage app → Settings → Secrets** and add:\n\n"
                '```toml\nSARVAM_API_KEY = "your-sarvam-api-key"\n```'
            )
            st.stop()
    if _client is None or _client_key != api_key:
        _client = SarvamAI(api_subscription_key=api_key)
        _client_key = api_key
    return _client


def _wav_duration(raw_bytes):
    """Return WAV duration in seconds, or None if not a valid bounded WAV."""
    try:
        with wave.open(io.BytesIO(raw_bytes), "rb") as wf:
            framerate = wf.getframerate()
            nframes = wf.getnframes()
            if framerate <= 0 or nframes < 0 or nframes > framerate * 3600:
                return None
            return nframes / framerate
    except wave.Error:
        return None


def _split_wav_chunks(raw_bytes, max_seconds=MAX_STT_SECONDS):
    """Split WAV bytes into <= max_seconds chunks, or return None if not needed."""
    duration = _wav_duration(raw_bytes)
    if duration is None or duration <= max_seconds:
        return None
    try:
        with wave.open(io.BytesIO(raw_bytes), "rb") as wf:
            framerate = wf.getframerate()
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


def _transcribe_file(client, file_arg):
    """Call Sarvam STT and surface BadRequestError cleanly in the UI."""
    try:
        return client.speech_to_text.transcribe(
            file=file_arg, model="saaras:v3",
            mode="codemix", language_code="unknown")
    except BadRequestError as exc:
        msg = str(exc)
        if isinstance(getattr(exc, "body", None), dict):
            msg = exc.body.get("error", {}).get("message", msg)
        st.warning(f"Could not transcribe audio: {msg}. Please record again.")
        st.stop()


def listen(audio):
    """Recording -> (text, language)."""
    client = get_client()
    raw = audio.getvalue() if hasattr(audio, "getvalue") else None
    if raw is not None:
        duration = _wav_duration(raw)
        if len(raw) <= 44 or (duration is not None and duration < MIN_STT_SECONDS):
            st.warning("Recording was empty or too short. Please record again.")
            st.stop()

    chunks = _split_wav_chunks(raw) if raw else None
    if chunks:
        transcripts = []
        lang = "en-IN"
        for chunk in chunks:
            r = _transcribe_file(client, chunk)
            if r.transcript:
                transcripts.append(r.transcript.strip())
            if r.language_code and lang == "en-IN":
                lang = r.language_code
        return " ".join(transcripts), lang

    file_arg = (
        (getattr(audio, "name", None) or "audio.wav", raw, getattr(audio, "type", None) or "audio/wav")
        if raw is not None else audio
    )
    r = _transcribe_file(client, file_arg)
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

    
