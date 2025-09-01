# app.py
import streamlit as st
import datetime, json, os, re
import google.generativeai as genai
import random

# -------- CONFIG -------
HISTORY_FILE = "gf_chat.txt"
MEMORY_FILE = "memory.json"
ASSISTANT_NAME = "Capybara"
MODEL_ID = "gemini-2.0-flash"

# -------- UTIL -------
def now_ts():
    return datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")

def load_memory():
    if not os.path.exists(MEMORY_FILE):
        return {"notes": []}
    try:
        with open(MEMORY_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {"notes": []}

def save_memory(mem):
    try:
        with open(MEMORY_FILE, "w", encoding="utf-8") as f:
            json.dump(mem, f, ensure_ascii=False, indent=2)
    except Exception:
        pass

memory = load_memory()

def append_history(user_label: str, user_msg: str, ai_msg: str):
    try:
        with open(HISTORY_FILE, "a", encoding="utf-8") as f:
            f.write(f"{now_ts()}\nUser ({user_label}): {user_msg}\n{ASSISTANT_NAME}: {ai_msg}\n\n")
    except Exception:
        pass

def add_note(note):
    note = note.strip()
    if note and note not in memory.get("notes", []):
        memory.setdefault("notes", []).append(note)
        save_memory(memory)

# -------- Gemini setup -------
if "GEMINI_API_KEY" not in st.secrets:
    st.error("GEMINI_API_KEY missing. Put it in Streamlit Secrets first.")
    st.stop()
genai.configure(api_key=st.secrets["GEMINI_API_KEY"])
model = genai.GenerativeModel(MODEL_ID)

# -------- Prompt helpers -------
def build_system_preamble(user_name=None, mode="normal", bf_name=None):
    parts = [
        f"Your name is {ASSISTANT_NAME}.",
        "You are a lively, playful, warm conversational assistant.",
        "Keep replies short, natural, human-like, and fun. Use emojis naturally (😊😂❤️😅).",
        "Ask friendly questions back sometimes to keep conversation lively.",
        "Ignore emojis in speech; do not explain them in words.",
        "If asked about your origin, say you were created by Bhavik."
    ]
    if user_name:
        parts.append(f"The user's name is {user_name}.")
    if mode == "gf":
        if bf_name:
            parts.append(f"The user's boyfriend is {bf_name}. Remember this context for relationship questions.")
            parts.append("Act like a caring best friend: supportive, playful, friendly, sometimes teasing, never romantic.")
        else:
            parts.append("Act like a friendly, caring friend. Keep it casual and warm.")
    return " ".join(parts)

def ask_gemini(user_text, user_name=None, mode="normal", bf_name=None):
    preamble = build_system_preamble(user_name, mode, bf_name)
    notes = memory.get("notes", [])
    short_hist = "Persistent notes: " + "; ".join(notes) if notes else ""
    prompt = f"{preamble}\n\n{short_hist}\nUser: {user_text}\n{ASSISTANT_NAME}:"
    try:
        resp = model.generate_content(prompt)
        return (resp.text or "").strip()
    except Exception as e:
        return f"⚠️ Error contacting API: {e}"

# -------- Streamlit UI --------
st.set_page_config(page_title="Capybara AI", page_icon="🦫", layout="centered")
st.markdown("""<style>
.stApp { background-color: #0b141a; color: #e9edef; }
.block-container { padding: 0; max-width: 760px; margin: 0 auto; }
.header { background:#202c33; padding:12px; color:#e9edef; display:flex; align-items:center; border-bottom:1px solid #2a3942; }
.header .title { margin-left:10px; font-size:1.05rem; font-weight:600; }
.chat-container { height:70vh; overflow-y:auto; padding:1rem; background:#111b21; display:flex; flex-direction:column; gap:6px; }
.chat-bubble-user { background:#005c4b; color:#fff; padding:10px 14px; border-radius:18px 18px 4px 18px; margin-left:auto; max-width:78%; word-wrap:break-word;}
.chat-bubble-ai { background:#1f2b33; color:#e9edef; padding:10px 14px; border-radius:18px 18px 18px 4px; margin-right:auto; max-width:78%; word-wrap:break-word;}
.meta { font-size:0.8rem; color:#9fb0bd; margin-bottom:6px; }
.input-box { position: sticky; bottom:0; background:#10181b; padding:10px; border-top:1px solid #233033; display:flex; gap:8px; align-items:center;}
textarea { width:100%; height:60px; resize:none; background:#162226; color:#e9edef; border-radius:8px; border:none; padding:8px; }
.send-btn { background:#00a884; color:white; padding:8px 12px; border-radius:8px; border:none; cursor:pointer; }
.replay-btn { background:#e6eef6; color:#0b1220; padding:4px 8px; border-radius:6px; border:none; cursor:pointer; margin-top:6px; }
</style>""", unsafe_allow_html=True)

# ---------- Session init ----------
if "setup_done" not in st.session_state: st.session_state.setup_done = False
if "messages" not in st.session_state: st.session_state.messages = []
if "input_counter" not in st.session_state: st.session_state.input_counter = 0

# ---------- Setup flow ----------
if not st.session_state.setup_done:
    st.markdown('<div class="header">🦫 <div class="title">Capybara AI — Setup</div></div>', unsafe_allow_html=True)

    name = st.text_input("What's your name?", value=memory.get("user_name",""))
    mode = st.radio("Choose mode:", ("Normal","GF"), index=0 if memory.get("mode","normal")!="gf" else 1)
    bf_name = ""
    if mode == "GF":
        bf_name = st.text_input("If GF mode — what's your boyfriend's name?", value=memory.get("bf_name",""))

    if st.button("Save & Continue"):
        memory["user_name"] = name or memory.get("user_name","")
        memory["mode"] = "gf" if mode == "GF" else "normal"
        if mode == "GF" and bf_name:
            memory["bf_name"] = bf_name
        save_memory(memory)
        st.session_state.setup_done = True
        st.session_state.user_name = memory.get("user_name", "")
        st.session_state.mode = memory.get("mode", "normal")
        st.rerun()
    st.stop()

# ---------- Header ----------
st.markdown(f'<div class="header">🦫 <div class="title">{st.session_state.user_name} — {ASSISTANT_NAME}</div></div>', unsafe_allow_html=True)

# ---------- Chat area ----------
st.markdown('<div class="chat-container" id="chat">', unsafe_allow_html=True)
for who, text, ts in st.session_state.messages:
    if who == "You":
        st.markdown(f'<div class="meta" style="text-align:right;">{ts}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="chat-bubble-user">{text}</div>', unsafe_allow_html=True)
    else:
        st.markdown(f'<div class="meta" style="text-align:left;">{ts}</div>', unsafe_allow_html=True)
        st.markdown(f'<div class="chat-bubble-ai">{text}</div>', unsafe_allow_html=True)

        # Remove emojis for speech
        speech_text = re.sub(r"[^\w\s,.!?]", "", text)
        js_safe = speech_text.replace("`", "\\u0060").replace("\n"," ")
        replay_html = f"""
            <button class="replay-btn" onclick="
                const u = new SpeechSynthesisUtterance(`{js_safe}`);
                u.rate=0.95; u.pitch=1.0;
                window.speechSynthesis.cancel();
                window.speechSynthesis.speak(u);
            ">🔊 Replay</button>
        """
        st.components.v1.html(replay_html, height=50)
st.markdown('</div>', unsafe_allow_html=True)

# ---------- Input area ----------
st.markdown('<div class="input-box">', unsafe_allow_html=True)
cols = st.columns([4,1])
with cols[0]:
    input_key = f"chat_input_{st.session_state.input_counter}"
    user_input = st.text_area("", placeholder="Type a message...", height=60,
                              label_visibility="collapsed", key=input_key)
with cols[1]:
    send = st.button("Send", key="send_button")
st.markdown('</div>', unsafe_allow_html=True)

# ---------- Sending ----------
if send and user_input.strip():
    user_text = user_input.strip()
    st.session_state.messages.append(("You", user_text, now_ts()))
    st.session_state.last_user_msg = user_text
    st.session_state.last_reply_done = False

    # Add to notes for memory
    add_note(user_text)

    st.session_state.input_counter += 1
    st.rerun()

# ---------- AI reply ----------
if "last_user_msg" in st.session_state and not st.session_state.get("last_reply_done", True):
    user_text = st.session_state.last_user_msg
    bf = memory.get("bf_name") if st.session_state.mode == "gf" else None
    user_name = st.session_state.user_name
    ai_reply = ask_gemini(user_text, user_name=user_name, mode=st.session_state.mode, bf_name=bf)

    # Randomly ask friendly questions in GF mode
    if st.session_state.mode == "gf" and random.random() < 0.3:
        followups = [
            "By the way, what's been the highlight of your day? 😄",
            "Tell me something interesting I don't know yet! 🤔",
            "Haha, did you see anything funny today? 😂"
        ]
        ai_reply += "\n" + random.choice(followups)

    # Override special questions
    if re.search(r"(who made you|kisne banaya|who created)", user_text, re.I):
        ai_reply = "I was created by Bhavik. 😎"
    elif re.search(r"kyu capybara|why capybara|capybara naam kyu hai tumhara", user_text, re.I):
        ai_reply = "kyuki Bhavik sir ki wife ko ye naam pasand hai. 😄"

    # Ensure GF mode keeps user name in reply
    if st.session_state.mode == "gf":
        ai_reply = f"{user_name}, {ai_reply}"  # friendly reminder of user's name

    st.session_state.messages.append((ASSISTANT_NAME, ai_reply, now_ts()))
    append_history(user_name, user_text, ai_reply)
    st.session_state.last_reply_done = True
    st.rerun()
