import re
import uuid
import streamlit as st
from document import extract_text, format_documents_context
from opponent import build_character, coach_reply, reply, summarise_conversation
from voice import listen, speak
from intake import render_setup

st.set_page_config(page_title="Loha AI", page_icon="◆", layout="wide")


def _inject_styles():
    st.markdown(
        """
        <style>
        @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

        html, body, [class*="css"] {
            font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif;
            color: #1C1E21;
        }

        .stApp {
            background-color: #F7F6F2;
        }

        section[data-testid="stSidebar"] {
            background-color: #EFECE6;
            border-right: 1px solid #E2DDD3;
        }

        .block-container {
            max-width: 820px;
            padding-top: 2.2rem;
            padding-bottom: 3rem;
        }

        .loha-brand {
            display: flex;
            align-items: center;
            gap: 0.65rem;
            margin-bottom: 0.25rem;
        }

        .loha-mark {
            width: 12px;
            height: 28px;
            border-radius: 4px;
            background: #C85A32;
            display: inline-block;
        }

        .loha-title {
            font-size: 2rem;
            font-weight: 700;
            letter-spacing: -0.03em;
            color: #1C1E21;
            margin: 0;
            line-height: 1.1;
        }

        .loha-subtitle {
            font-size: 0.92rem;
            color: #636871;
            margin: 0 0 1.25rem 0;
        }

        .stButton > button {
            border-radius: 10px;
            font-weight: 500;
            transition: all 0.15s ease;
        }

        .stButton > button[kind="secondary"] {
            background-color: #FFFFFF;
            border: 1px solid #DED9CE;
            color: #1C1E21;
        }

        .stButton > button[kind="secondary"]:hover {
            background-color: #F2EFE9;
            border-color: #C85A32;
            color: #1C1E21;
        }

        .stButton > button[kind="primary"] {
            background-color: #C85A32;
            border: 1px solid #C85A32;
            color: #FFFFFF;
        }

        .stButton > button[kind="primary"]:hover {
            background-color: #B04A25;
            border-color: #B04A25;
        }

        div[data-testid="stChatMessage"] {
            background-color: #FFFFFF;
            border: 1px solid #E6E1D8;
            border-radius: 14px;
            padding: 0.9rem 1.1rem;
            margin-bottom: 0.75rem;
            box-shadow: 0 1px 2px rgba(28, 30, 33, 0.04);
        }

        .stTextInput input, .stAudioInput {
            border-radius: 10px;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def _new_chat():
    return {
        "id": uuid.uuid4().hex[:8],
        "title": "New Session",
        "character": None,
        "history": [],
        "documents": [],
        "voice": None,
        "last_lang": "en-IN",
        "prev_conceded": [],
        "uploader_nonce": 0,
        "outcomes": {},
        "options": [],
        "options_log": {},
        "choice_notes": {},
        "ended": False,
        "coaching": False,
        "coach_history": [],
        "coach_voice": None,
        "report_summary": None,
    }


def _init_state():
    s = st.session_state
    s.setdefault("chats", {})
    s.setdefault("chat_order", [])
    s.setdefault("active_chat_id", None)
    s.setdefault("editing_chat_id", None)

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
    s.editing_chat_id = None


def _delete_chat(chat_id):
    s = st.session_state
    s.chats.pop(chat_id, None)
    if chat_id in s.chat_order:
        s.chat_order.remove(chat_id)
    if s.editing_chat_id == chat_id:
        s.editing_chat_id = None
    if s.active_chat_id == chat_id:
        if s.chat_order:
            s.active_chat_id = s.chat_order[0]
        else:
            _create_chat()


def _render_sidebar():
    s = st.session_state
    with st.sidebar:
        st.markdown("### Loha AI")
        if st.button("+ New Session", use_container_width=True, type="primary"):
            _create_chat()
            st.rerun()

        st.divider()
        for cid in list(s.chat_order):
            chat = s.chats.get(cid)
            if not chat:
                continue
            is_active = cid == s.active_chat_id

            if s.editing_chat_id == cid:
                with st.form(key=f"rename_form_{cid}", border=False):
                    new_title = st.text_input(
                        "Chat name",
                        value=chat["title"],
                        key=f"rename_input_{cid}",
                        label_visibility="collapsed",
                    )
                    c_save, c_cancel = st.columns(2)
                    with c_save:
                        if st.form_submit_button("Save", use_container_width=True, type="primary"):
                            cleaned = new_title.strip()
                            if cleaned:
                                chat["title"] = cleaned
                            s.editing_chat_id = None
                            st.rerun()
                    with c_cancel:
                        if st.form_submit_button("Cancel", use_container_width=True):
                            s.editing_chat_id = None
                            st.rerun()
                continue

            title = chat["title"]
            if len(title) > 22:
                title = title[:19] + "..."

            col1, col2, col3 = st.columns([0.66, 0.17, 0.17])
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
                if st.button("✎", key=f"edit_{cid}", help="Rename chat"):
                    s.editing_chat_id = cid
                    st.rerun()
            with col3:
                if st.button("✕", key=f"delete_{cid}", help="Delete chat"):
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


def _context_args(chat):
    """Build document, user context, and outcome arguments for reply()."""
    docs_context = format_documents_context(chat["documents"])
    user_context = "\n".join(chat.get("notes", []))
    outcomes = chat.get("outcomes") or None
    return docs_context, user_context, outcomes


def _submit_user_turn(chat, said, lang=None, choice=None):
    """Process a user turn (voice or suggested option) and update chat state."""
    lang = lang or chat.get("last_lang", "en-IN")
    chat["last_lang"] = lang
    chat["prev_conceded"] = list(chat["character"].get("conceded", []))
    docs_context, user_context, outcomes = _context_args(chat)
    line, options, chat["character"] = reply(
        chat["character"],
        chat["history"],
        said,
        docs_context=docs_context,
        user_context=user_context,
        outcomes=outcomes,
    )
    if choice:
        user_idx = len(chat["history"])
        chat.setdefault("choice_notes", {})[user_idx] = {
            "type": choice["type"],
            "why": choice["why"],
        }
    chat["history"] += [("user", said), ("assistant", line)]
    assistant_idx = len(chat["history"]) - 1
    chat.setdefault("options_log", {})[assistant_idx] = options
    chat["options"] = options
    chat["voice"] = speak(line, lang)


def _retry_last_turn(chat):
    if len(chat["history"]) < 2 or chat["history"][-1][0] != "assistant":
        return
    chat["history"].pop()
    _, last_said = chat["history"][-1]
    chat["character"]["conceded"] = list(chat.get("prev_conceded", []))
    docs_context, user_context, outcomes = _context_args(chat)
    line, options, chat["character"] = reply(
        chat["character"],
        chat["history"][:-1],
        last_said,
        docs_context=docs_context,
        user_context=user_context,
        outcomes=outcomes,
    )
    chat["history"].append(("assistant", line))
    assistant_idx = len(chat["history"]) - 1
    chat.setdefault("options_log", {})[assistant_idx] = options
    chat["options"] = options
    chat["voice"] = speak(line, chat.get("last_lang", "en-IN"))


def _end_conversation(chat):
    """End the rehearsal and generate the outcome summary."""
    chat["ended"] = True
    chat["coaching"] = False
    chat["voice"] = None
    chat["coach_voice"] = None
    if chat.get("report_summary") is None:
        docs_context, user_context, outcomes = _context_args(chat)
        chat["report_summary"] = summarise_conversation(
            chat["character"],
            chat["history"],
            docs_context=docs_context,
            user_context=user_context,
            outcomes=outcomes,
        )


def _build_report_markdown(chat):
    """Build a downloadable Markdown report for the completed rehearsal."""
    role = (chat.get("character") or {}).get("role", "Opponent")
    difficulty = (chat.get("character") or {}).get("difficulty", "Normal")
    lines = [
        f"# Loha AI — Rehearsal Report: {chat.get('title', 'Session')}",
        "",
        f"- **Opponent:** {role} ({difficulty})",
        "",
        "## User Context",
    ]
    notes = chat.get("notes") or []
    if notes:
        lines.extend(f"- {n.replace(chr(10), ' | ')}" for n in notes)
    else:
        lines.append("- No spoken context recorded.")

    docs = chat.get("documents") or []
    if docs:
        lines.append(f"- **Documents:** {', '.join(d['name'] for d in docs)}")

    outcomes = chat.get("outcomes") or {}
    if outcomes:
        lines.append("")
        lines.append("### Targets & Limits")
        if outcomes.get("ideal"):
            lines.append(f"- **Ideal outcome:** {outcomes['ideal']}")
        if outcomes.get("acceptable"):
            lines.append(f"- **Acceptable outcome:** {outcomes['acceptable']}")
        if outcomes.get("walk_away"):
            lines.append(f"- **Walk-away limit:** {outcomes['walk_away']}")

    lines.extend(["", "## Conversation Summary", chat.get("report_summary") or "No summary available."])

    lines.extend(["", "## Full Transcript & Suggested Replies"])
    history = chat.get("history") or []
    choice_notes = chat.get("choice_notes") or {}
    options_log = chat.get("options_log") or {}
    if not history:
        lines.append("_No conversation turns recorded._")
    else:
        for idx, (who, text) in enumerate(history):
            speaker = "User" if who == "user" else role
            lines.append(f"**{speaker}:** {text}")
            if who == "user" and idx in choice_notes:
                note = choice_notes[idx]
                lines.append(f"  - *Selected option ({note['type']}):* {note['why']}")
            if who == "assistant" and options_log.get(idx):
                lines.append("  - *Suggested replies shown:*")
                for opt in options_log[idx]:
                    lines.append(f"    - **[{opt['type']}]** {opt['text']} — _{opt['why']}_")
            lines.append("")

    lines.extend(["## Coach Advice"])
    coach_history = chat.get("coach_history") or []
    if not coach_history:
        lines.append("_No Freeze & Coach sessions used._")
    else:
        for i, (q, a) in enumerate(coach_history, 1):
            lines.append(f"### Question {i}")
            lines.append(f"**You:** {q}")
            lines.append(f"**Coach:** {a}")
            lines.append("")

    return "\n".join(lines).strip() + "\n"


def _render_coach_panel(chat):
    """Render the Freeze & Coach panel while the role-play is paused."""
    with st.container(border=True):
        c1, c2 = st.columns([0.72, 0.28])
        with c1:
            st.subheader("Coach Mode (Rehearsal Paused)")
            st.caption("Ask how to handle a question or point. Role-play stays paused until you resume.")
        with c2:
            if st.button("▶ Resume rehearsal", key=f"resume_{chat['id']}", use_container_width=True, type="primary"):
                chat["coaching"] = False
                chat["coach_voice"] = None
                st.rerun()

        for q, a in chat.setdefault("coach_history", []):
            with st.chat_message("user"):
                st.write(q)
            with st.chat_message("assistant"):
                st.write(a)

        if chat.get("coach_voice"):
            st.audio(chat["coach_voice"], format="audio/wav", autoplay=True)

        with st.form(key=f"coach_form_{chat['id']}", clear_on_submit=True):
            question = st.text_input(
                "Ask the coach",
                placeholder="e.g., How should I respond to their claim without giving up my deposit?",
                label_visibility="collapsed",
            )
            ask_submitted = st.form_submit_button("Ask Coach", type="primary")

        coach_audio = st.audio_input(
            "Or ask by voice",
            key=f"coach_audio_{chat['id']}_{len(chat['coach_history'])}",
        )

        if ask_submitted and question.strip():
            q_text = question.strip()
            with st.spinner("Coach is thinking..."):
                docs_context, user_context, outcomes = _context_args(chat)
                advice = coach_reply(
                    chat["character"],
                    chat["history"],
                    q_text,
                    docs_context=docs_context,
                    user_context=user_context,
                    outcomes=outcomes,
                )
                chat["coach_history"].append((q_text, advice))
                chat["coach_voice"] = speak(advice, chat.get("last_lang", "en-IN"))
            st.rerun()
        elif coach_audio:
            with st.spinner("Coach is listening..."):
                q_text, lang = listen(coach_audio)
                docs_context, user_context, outcomes = _context_args(chat)
                advice = coach_reply(
                    chat["character"],
                    chat["history"],
                    q_text,
                    docs_context=docs_context,
                    user_context=user_context,
                    outcomes=outcomes,
                )
                chat["coach_history"].append((q_text, advice))
                chat["coach_voice"] = speak(advice, lang)
            st.rerun()


def _render_ended_report(chat):
    """Render the end-of-conversation summary and downloadable report."""
    st.success("Conversation ended. Your preparation report is ready.")
    report_md = _build_report_markdown(chat)
    safe_name = re.sub(r"[^a-zA-Z0-9_-]+", "_", chat.get("title", "rehearsal")).strip("_") or "rehearsal"

    st.download_button(
        "⬇ Download Report (.md)",
        data=report_md,
        file_name=f"loha_ai_{safe_name}_report.md",
        mime="text/markdown",
        type="primary",
        use_container_width=True,
    )

    with st.container(border=True):
        st.markdown(chat.get("report_summary") or "")

    with st.expander("Preview full report"):
        st.markdown(report_md)


_inject_styles()
_init_state()
_render_sidebar()

chat = st.session_state.chats[st.session_state.active_chat_id]
st.markdown(
    """
    <div class="loha-brand">
        <span class="loha-mark"></span>
        <h1 class="loha-title">Loha AI</h1>
    </div>
    <p class="loha-subtitle">Practice high-stakes conversations before they happen.</p>
    """,
    unsafe_allow_html=True,
)

if chat["character"] is None:
    _render_document_controls(chat)
    render_setup(chat)
else:
    st.caption(f"You're facing: {chat['character'].get('role', 'Opponent')}")

    if chat.get("ended"):
        _render_ended_report(chat)
    else:
        ctrl1, ctrl2, ctrl3 = st.columns([0.44, 0.28, 0.28])
        with ctrl1:
            _render_document_controls(chat)
        with ctrl2:
            if not chat.get("coaching"):
                if st.button("⏸ Freeze & Coach", key=f"freeze_{chat['id']}", use_container_width=True):
                    chat["coaching"] = True
                    chat["voice"] = None
                    st.rerun()
        with ctrl3:
            if st.button("⏹ End conversation", key=f"end_{chat['id']}", use_container_width=True):
                with st.spinner("Preparing your report..."):
                    _end_conversation(chat)
                st.rerun()

        if chat.get("coaching"):
            _render_coach_panel(chat)

        choice_notes = chat.setdefault("choice_notes", {})
        for idx, (who, line) in enumerate(chat["history"]):
            with st.chat_message(who):
                st.write(line)
                if who == "user" and idx in choice_notes:
                    note = choice_notes[idx]
                    st.caption(f"Type: **{note['type']}** — {note['why']}")

        if not chat.get("coaching"):
            if chat["voice"]:
                st.audio(chat["voice"], format="audio/wav", autoplay=True)

            if len(chat["history"]) >= 2 and chat["history"][-1][0] == "assistant":
                if st.button("🔄 Retry", key=f"retry_{chat['id']}_{len(chat['history'])}"):
                    _retry_last_turn(chat)
                    st.rerun()

            options = chat.setdefault("options", [])
            if options:
                st.caption("Suggested replies:")
                for i, opt in enumerate(options):
                    if st.button(
                        opt["text"],
                        key=f"opt_{chat['id']}_{len(chat['history'])}_{i}",
                        use_container_width=True,
                    ):
                        with st.spinner("They're thinking..."):
                            _submit_user_turn(chat, opt["text"], choice=opt)
                        st.rerun()

            audio = st.audio_input(
                "Your turn", key=f"turn_{chat['id']}_{len(chat['history'])}"
            )
            if audio:
                with st.spinner("They're thinking..."):
                    said, lang = listen(audio)
                    _submit_user_turn(chat, said, lang=lang)
                st.rerun()