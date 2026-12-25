import json
import streamlit as st
from sarvamai import SarvamAI

client = SarvamAI(api_subscription_key=st.secrets["SARVAM_API_KEY"])

def reply(character, history, said):
    """Placeholder until the real one."""
    return "We can't do that.", character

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

if name == "main":
    print(build_character("My landlord won't return my deposit."))
