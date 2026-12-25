import uuid
import streamlit as st
from document import extract_text, format_documents_context
from opponent import build_character, reply
from voice import listen, speak

st.set_page_config(page_title="Rehearsal", page_icon="🎙️", layout="wide")


def _new_chat():
    return {
        "id": uuid.uuid4().hex[:8],
        "title": "New Rehearsal",
        "character": None,
        "history": [],
        "documents": [],
        "voice": None,
        "last_lang": "en-IN",
        "prev_conceded": [],
        "uploader_nonce": 0,
    }


def _init_state():
    s = st.session_state
    s.setdefault("chats", {})
    s.setdefault("chat_order", [])
    s.setdefault("active_chat_id", None)

    if not s.chat_order or s.active_chat_id not in s.chats:
        chat = _new_chat()
        s.chats[chat["id"]] = chat
        s.chat_order.insert(0, chat["id"])
        s.active_chat_id = chat["id"]


def _create_chat():
    s = st.session_state
    chat = _new_chat()
    s.chats[chat["id"]] = chat
    s.chat_order.insert(0, chat["id"])
    s.active_chat_id = chat["id"]


def _delete_chat(chat_id):
    s = st.session_state
    s.chats.pop(chat_id, None)
    if chat_id in s.chat_order:
        s.chat_order.remove(chat_id)
    if s.active_chat_id == chat_id:
        if s.chat_order:
            s.active_chat_id = s.chat_order[0]
        else:
            _create_chat()


def _render_sidebar():
    s = st.session_state
    with st.sidebar:
        st.header("Chats")
        if st.button("+ New Rehearsal", use_container_width=True):
            _create_chat()
            st.rerun()

        st.divider()
        for cid in list(s.chat_order):
            chat = s.chats.get(cid)
            if not chat:
                continue
            is_active = cid == s.active_chat_id
            title = chat["title"]
            if len(title) > 28:
                title = title[:25] + "..."

            col1, col2 = st.columns([0.82, 0.18])
            with col1:
                if st.button(
                    title,
                    key=f"select_{cid}",
                    use_container_width=True,
                    type="primary" if is_active else "secondary",
                ):
                    if not is_active:
                        s.active_chat_id = cid
                        st.rerun()
            with col2:
                if st.button("🗑", key=f"delete_{cid}", help="Delete chat"):
                    _delete_chat(cid)
                    st.rerun()


def _render_document_controls(chat):
    with st.popover("📎 Add documents"):
        uploaded = st.file_uploader(
            "Upload documents to set context",
            type=["txt", "md", "csv", "json", "pdf", "docx"],
            accept_multiple_files=True,
            key=f"doc_upload_{chat['id']}_{chat['uploader_nonce']}",
        )
        if uploaded:
            added = False
            existing_names = {d["name"] for d in chat["documents"]}
            for f in uploaded:
                try:
                    text = extract_text(f)
                except Exception as exc:
                    st.error(f"Could not read {f.name}: {exc}")
                    continue
                if f.name in existing_names:
                    for d in chat["documents"]:
                        if d["name"] == f.name:
                            d["text"] = text
                else:
                    chat["documents"].append(
                        {"id": uuid.uuid4().hex[:8], "name": f.name, "text": text}
                    )
                    existing_names.add(f.name)
                added = True
            if added:
                chat["uploader_nonce"] += 1
                st.rerun()

        if chat["documents"]:
            st.caption("Attached to this chat:")
            for doc in list(chat["documents"]):
                c1, c2 = st.columns([0.82, 0.18])
                with c1:
                    st.write(f"📄 {doc['name']}")
                with c2:
                    if st.button(
                        "✕",
                        key=f"rm_doc_{chat['id']}_{doc['id']}",
                        help=f"Remove {doc['name']}",
                    ):
                        chat["documents"] = [
                            d for d in chat["documents"] if d["id"] != doc["id"]
                        ]
                        st.rerun()

    if chat["documents"]:
        names = ", ".join(d["name"] for d in chat["documents"])
        st.caption(f"Context documents ({len(chat['documents'])}): {names}")


def _retry_last_turn(chat):
    if len(chat["history"]) < 2 or chat["history"][-1][0] != "assistant":
        return
    chat["history"].pop()
    _, last_said = chat["history"][-1]
    chat["character"]["conceded"] = list(chat.get("prev_conceded", []))
    docs_context = format_documents_context(chat["documents"])
    line, chat["character"] = reply(
        chat["character"],
        chat["history"][:-1],
        last_said,
        docs_context=docs_context,
    )
    chat["history"].append(("assistant", line))
    chat["voice"] = speak(line, chat.get("last_lang", "en-IN"))


_init_state()
_render_sidebar()

chat = st.session_state.chats[st.session_state.active_chat_id]
st.title("Rehearsal")

if chat["character"] is None:
    st.caption(
        "Share your situation by voice and/or attach documents to set the context."
    )
    _render_document_controls(chat)
    audio = st.audio_input("What's going on?", key=f"setup_audio_{chat['id']}")
    if audio:
        text, lang = listen(audio)
        docs_context = format_documents_context(chat["documents"])
        chat["character"] = build_character(text, docs_context=docs_context)
        chat["last_lang"] = lang
        chat["title"] = chat["character"].get("role") or "Rehearsal"
        st.rerun()
    elif chat["documents"]:
        if st.button("Start with uploaded documents"):
            docs_context = format_documents_context(chat["documents"])
            chat["character"] = build_character("", docs_context=docs_context)
            chat["title"] = chat["character"].get("role") or "Rehearsal"
            st.rerun()
else:
    st.caption(f"You're facing: {chat['character'].get('role', 'Opponent')}")
    _render_document_controls(chat)

    for who, line in chat["history"]:
        st.chat_message(who).write(line)

    if chat["voice"]:
        st.audio(chat["voice"], format="audio/wav", autoplay=True)

    if len(chat["history"]) >= 2 and chat["history"][-1][0] == "assistant":
        if st.button("🔄 Retry", key=f"retry_{chat['id']}_{len(chat['history'])}"):
            _retry_last_turn(chat)
            st.rerun()

    audio = st.audio_input(
        "Your turn", key=f"turn_{chat['id']}_{len(chat['history'])}"
    )
    if audio:
        said, lang = listen(audio)
        chat["last_lang"] = lang
        chat["prev_conceded"] = list(chat["character"].get("conceded", []))
        docs_context = format_documents_context(chat["documents"])
        line, chat["character"] = reply(
            chat["character"],
            chat["history"],
            said,
            docs_context=docs_context,
        )
        chat["history"] += [("user", said), ("assistant", line)]
        chat["voice"] = speak(line, lang)
        st.rerun()