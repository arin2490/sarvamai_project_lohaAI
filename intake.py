import streamlit as st
from document import format_documents_context
from opponent import build_character, next_question, summarise
from voice import listen, speak

MAX_QUESTIONS = 3


def render_setup(chat):
    chat.setdefault("notes", [])
    chat.setdefault("question", None)
    chat.setdefault("summary", None)
    docs = format_documents_context(chat["documents"])
    key = f"{chat['id']}_{len(chat['notes'])}"

    if chat["summary"] is None:
        if chat["question"]:
            text, sound = chat["question"]
            st.subheader(text)
            st.audio(sound, format="audio/wav", autoplay=True)
        else:
            st.subheader("What's going on?")
        st.caption("Provide some context, then press stop.")
        audio = st.audio_input("Your answer", key=f"setup_{key}")
        skip = bool(chat["notes"]) and st.button("That's enough, continue")
        only_docs = (not chat["notes"] and bool(docs)
                     and st.button("Start with my documents"))
        if not (audio or skip or only_docs):
            return

        with st.spinner("Working on it..."):
            if audio and not skip:
                said, chat["last_lang"] = listen(audio)
                asked = chat["question"][0] if chat["question"] else "What's going on?"
                chat["notes"].append(f"Q: {asked}\nA: {said}")
            elif only_docs:
                chat["notes"].append("See the attached documents.")
            situation = "\n".join(chat["notes"]) + "\n" + docs
            lang = chat["last_lang"]
            question = "DONE"
            if not skip and len(chat["notes"]) <= MAX_QUESTIONS:
                question = next_question(situation, lang)
            if "DONE" in question:
                chat["summary"] = summarise(situation, lang)
            else:
                chat["question"] = (question, speak(question, lang))
        st.rerun()

    else:
        st.subheader("Did we get this right?")
        st.markdown(chat["summary"])
        fix = st.audio_input("Record a correction (optional)", key=f"fix_{key}")
        if fix:
            with st.spinner("Updating..."):
                said, chat["last_lang"] = listen(fix)
                chat["notes"].append(f"Correction: {said}")
                chat["summary"] = summarise(
                    "\n".join(chat["notes"]) + "\n" + docs, chat["last_lang"])
            st.rerun()

        level = st.radio("How tough should they be?",
                         ["Easy", "Normal", "Hard"], index=1,
                         horizontal=True, key=f"level_{chat['id']}")
        ideal = st.text_input("Ideal outcome (optional)",
                              key=f"ideal_{chat['id']}")
        acceptable = st.text_input("Acceptable outcome (optional)",
                                   key=f"acceptable_{chat['id']}")
        walk_away = st.text_input("Walk-away limit (optional)",
                                  key=f"walkaway_{chat['id']}")
        if st.button("Yes, start", type="primary"):
            with st.spinner("Getting them ready..."):
                situation = "\n".join(chat["notes"]) + "\n" + docs
                chat["outcomes"] = {
                    k: v.strip()
                    for k, v in (
                        ("ideal", ideal),
                        ("acceptable", acceptable),
                        ("walk_away", walk_away),
                    )
                    if v.strip()
                }
                chat["character"] = build_character(situation, level)
                chat["title"] = chat["character"].get("role") or "New Session"
            st.rerun()