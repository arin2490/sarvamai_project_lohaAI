import json
import streamlit as st
from sarvamai import SarvamAI

client = SarvamAI(api_subscription_key=st.secrets["SARVAM_API_KEY"])

def reply(character, history, said):
    conceded = character.setdefault("conceded", [])
    prompt = (f"Play this person in a spoken argument: {json.dumps(character)}. "
              "Answer in the user's language, two short sentences at most. "
              "Give ground only if the user meets a condition in concedes_if. "
              'Return only JSON: {"line": "...", "met": "condition or empty"}')
    messages = [{"role": "system", "content": prompt}]
    messages += [{"role": w, "content": t} for w, t in history]
    messages.append({"role": "user", "content": said})
    r = client.chat.completions(model="sarvam-105b", messages=messages)
    raw = r.choices[0].message.content
    data = json.loads(raw[raw.find("{"):raw.rfind("}") + 1])
    if data["met"] and data["met"] not in conceded:
        conceded.append(data["met"])
    return data["line"], character

def build_character(situation):
    """User's description -> opponent's character sheet."""
    prompt = ("The user describes a hard conversation they must have. "
              "Return only JSON describing the other person, with keys "
              "role, goal, position, tactics, concedes_if, leverage "
              "(facts that help the user).")
    r = client.chat.completions(
        model="sarvam-105b",
        messages=[{"role": "system", "content": prompt},
                  {"role": "user", "content": situation}])
    raw = r.choices[0].message.content
    return json.loads(raw[raw.find("{"):raw.rfind("}") + 1])

if __name__ == "__main__":
    print(build_character("My landlord won't return my deposit."))