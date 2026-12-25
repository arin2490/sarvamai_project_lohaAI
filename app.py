import streamlit as st
from voice import listen, speak

st.title("Rehearsal")
audio = st.audio_input("What's going on?")
if audio:
    text, lang = listen(audio)
    st.write(text)
    st.audio(speak(text, lang), format="audio/wav", autoplay=True)