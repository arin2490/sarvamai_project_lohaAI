import json
import streamlit as st
from sarvamai import SarvamAI

_client = None


def _get_client():
    global _client
    if _client is None:
        _client = SarvamAI(api_subscription_key=st.secrets["SARVAM_API_KEY"])
    return _client


def reply(character, history, said, docs_context=""):
    conceded = character.setdefault("conceded", [])
    system = (
        f"Play this person in a spoken argument: {json.dumps(character)}. "
        "Answer in the user's language, two short sentences at most. "
        "Give ground only if the user meets a condition in concedes_if. "
        'Your whole output must be JSON: {"line": "...", "met": "condition or empty"}')
    if docs_context:
        system += f"\n\nReference documents:\n{docs_context}"
    turns = history + [("user", said)]
    transcript = "\n".join(f"{who}: {text}" for who, text in turns)
    raw = _ask(system, f"Conversation so far:\n{transcript}\n\nReturn the JSON.")

    try:
        data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
        line, met = data["line"], data.get("met", "")
    except (ValueError, KeyError):
        line, met = raw, ""

    if met and met not in conceded:
        conceded.append(met)
    return line, character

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