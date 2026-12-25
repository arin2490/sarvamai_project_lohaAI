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
    prompt = (f"Play this person in a spoken argument: {json.dumps(character)}. "
              "Answer in the user's language, two short sentences at most. "
              "Give ground only if the user meets a condition in concedes_if. "
              'Return only JSON: {"line": "...", "met": "condition or empty"}')
    if docs_context:
        prompt += f"\n\nReference documents provided for context:\n{docs_context}"
    messages = [{"role": "system", "content": prompt}]
    messages += [{"role": w, "content": t} for w, t in history]
    messages.append({"role": "user", "content": said})
    r = _get_client().chat.completions(model="sarvam-105b", messages=messages)
    raw = r.choices[0].message.content
    data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
    met = data.get("met", "")
    if met and met not in conceded:
        conceded.append(met)
    return data["line"], character


def build_character(situation, docs_context=""):
    """User's description (+ optional documents) -> opponent's character sheet."""
    prompt = ("The user describes a hard conversation they must have. "
              "Return only JSON describing the other person, with keys "
              "role, goal, position, tactics, concedes_if, leverage "
              "(facts that help the user).")
    user_content = situation.strip() if situation else ""
    if docs_context:
        if user_content:
            user_content += f"\n\nReference documents:\n{docs_context}"
        else:
            user_content = f"Reference documents:\n{docs_context}"
    r = _get_client().chat.completions(
        model="sarvam-105b",
        messages=[{"role": "system", "content": prompt},
                  {"role": "user", "content": user_content}])
    raw = r.choices[0].message.content
    return json.loads(raw[raw.find("{"):raw.rfind("}") + 1])

if __name__ == "__main__":
    print(build_character("My landlord won't return my deposit."))