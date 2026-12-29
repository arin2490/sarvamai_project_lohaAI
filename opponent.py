import json
import random
from voice import get_client as _get_client

VALID_OPTION_TYPES = {"firm", "collaborative", "risky"}


def _parse_options(raw_options):
    """Validate and shuffle 3 suggested reply options; return [] if invalid."""
    if not isinstance(raw_options, list) or len(raw_options) != 3:
        return []
    parsed = []
    for item in raw_options:
        if not isinstance(item, dict):
            return []
        text = str(item.get("text", "")).strip()
        opt_type = str(item.get("type", "")).strip().lower()
        why = str(item.get("why", "")).strip()
        if not text or opt_type not in VALID_OPTION_TYPES or not why:
            return []
        parsed.append({"text": text, "type": opt_type, "why": why})
    random.shuffle(parsed)
    return parsed


def reply(character, history, said, docs_context="", user_context="", outcomes=None):
    """Generate the opponent's reply, concession state, and 3 suggested user options."""
    conceded = character.setdefault("conceded", [])
    system = (
        f"Play this person in a spoken argument: {json.dumps(character)}. "
        "Answer in the user's language, two short sentences at most. "
        "Give ground only if the user meets a condition in concedes_if. "
        "Also generate 3 suggested next replies for the user (one firm, one "
        "collaborative, one risky). Options must use ONLY facts from the user's "
        "context and reference documents—do not invent amounts, dates, or claims. "
        "Your whole output must be JSON: "
        '{"reply": "...", "met": "condition or empty", '
        '"options": [{"text": "...", "type": "firm|collaborative|risky", "why": "..."}]}'
    )
    if user_context:
        system += f"\n\nUser context:\n{user_context}"
    if outcomes:
        system += f"\n\nUser goals (for shaping options only, do not reveal): {json.dumps(outcomes)}"
    if docs_context:
        system += f"\n\nReference documents:\n{docs_context}"
    turns = history + [("user", said)]
    transcript = "\n".join(f"{who}: {text}" for who, text in turns)
    raw = _ask(system, f"Conversation so far:\n{transcript}\n\nReturn the JSON.")

    try:
        data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
        if not isinstance(data, dict) or "reply" not in data:
            raise ValueError("Missing reply")
        line = str(data["reply"])
        met = str(data.get("met", "") or "")
        options = _parse_options(data.get("options"))
    except (ValueError, KeyError, TypeError):
        line, met, options = raw, "", []

    if met and met not in conceded:
        conceded.append(met)
    return line, options, character


def coach_reply(character, history, question, docs_context="", user_context="", outcomes=None):
    """Speak as a coach advising the user without inventing facts or laws."""
    system = (
        "You are an objective conversation and negotiation coach. The role-play is paused. "
        "Advise the user on how to answer or handle their question based on the conversation so far. "
        "Be concise, practical, and direct (3-5 sentences). "
        "CRITICAL: Do NOT invent facts, amounts, dates, or laws. Only cite facts present in the "
        "user's context, reference documents, or conversation."
    )
    if character:
        system += f"\n\nOpponent profile: {json.dumps(character)}"
    if user_context:
        system += f"\n\nUser context:\n{user_context}"
    if outcomes:
        system += f"\n\nUser goals: {json.dumps(outcomes)}"
    if docs_context:
        system += f"\n\nReference documents:\n{docs_context}"

    transcript = "\n".join(f"{who}: {text}" for who, text in history) or "(No turns yet)"
    return _ask(
        system,
        f"Conversation so far:\n{transcript}\n\nUser's question for the coach:\n{question}",
    )


def summarise_conversation(character, history, docs_context="", user_context="", outcomes=None):
    """Summarise how the conversation ended, what was agreed, and what is unresolved."""
    if not history:
        return (
            "**How it ended:** Ended before any conversation turns took place.\n\n"
            "**What was agreed:** Nothing agreed yet.\n\n"
            "**What is unresolved:** All points in your scenario remain open."
        )

    system = (
        "Summarise this rehearsal conversation accurately in three short sections with bold headings: "
        "**How it ended:**, **What was agreed:**, and **What is unresolved:**. "
        "Use ONLY facts from the transcript, concessions, user context, and documents. "
        "Do NOT invent agreements, facts, or laws."
    )
    if user_context:
        system += f"\n\nUser context:\n{user_context}"
    if outcomes:
        system += f"\n\nUser goals: {json.dumps(outcomes)}"
    if docs_context:
        system += f"\n\nReference documents:\n{docs_context}"

    role = (character or {}).get("role", "Opponent")
    conceded = (character or {}).get("conceded", [])
    transcript = "\n".join(
        f"{'User' if who == 'user' else role}: {text}" for who, text in history
    )
    return _ask(
        system,
        f"Concessions recorded: {json.dumps(conceded)}\n\nTranscript:\n{transcript}",
    )

def _ask(system, user):
    r = _get_client().chat.completions(
        model="sarvam-105b",
        reasoning_effort=None,
        messages=[{"role": "system", "content": system},
                  {"role": "user", "content": user}])
    return r.choices[0].message.content.strip()


def next_question(situation, language):
    return _ask(
        "Someone is preparing for a hard conversation. Find the most important "
        "missing fact: who it is with, what happened (amounts, dates), what they "
        "want, or what proof they have. Ask one short question in everyday words, "
        f"in language {language}. Never repeat a question, even if they didn't "
        "know the answer. If nothing important is missing, reply only DONE.",
        situation)


def summarise(situation, language):
    return _ask(
        f"In language {language}, summarise this in up to four short bullet "
        "points addressed to the user. Add no facts they did not give.",
        situation)


def build_character(situation, difficulty="Normal"):
    raw = _ask(
        "Return only JSON describing the other person in this conversation, with "
        "keys role, goal, position, tactics, concedes_if, leverage. Do not invent "
        "amounts, dates or clauses. Leave out the user's private fallback or "
        f"minimum. Difficulty: {difficulty}.", situation)
    character = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
    character["difficulty"] = difficulty
    return character

if __name__ == "__main__":
    print(build_character("My landlord won't return my deposit."))