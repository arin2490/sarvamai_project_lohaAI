import streamlit as st
from voice import listen, speak
from opponent import build_character, reply

s = st.session_state
s.setdefault("character", None)
s.setdefault("history", [])
s.setdefault("voice", None)
st.title("Rehearsal")

if s.character is None:
    audio = st.audio_input("What's going on?")
    if audio:
        text, _ = listen(audio)
        s.character = build_character(text)
        st.rerun()
else:
    st.caption(f"You're facing: {s.character['role']}")
    for who, line in s.history:
        st.chat_message(who).write(line)
    if s.voice:
        st.audio(s.voice, format="audio/wav", autoplay=True)
    audio = st.audio_input("Your turn", key=f"turn{len(s.history)}")
    if audio:
        said, lang = listen(audio)
        line, s.character = reply(s.character, s.history, said)
        s.history += [("user", said), ("assistant", line)]
        s.voice = speak(line, lang)
        st.rerun()