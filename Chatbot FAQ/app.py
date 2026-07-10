import streamlit as st
import time
from datetime import datetime
from chatbot.chatbot import get_response

st.set_page_config(
    page_title="TechBot — Support Assistant",
    page_icon="🤖",
    layout="centered"
)

# ── Theme toggle ─────────────────────────────────────────────
if "dark_mode" not in st.session_state:
    st.session_state.dark_mode = True
if "messages" not in st.session_state:
    st.session_state.messages = []

# ── Theme variables ──────────────────────────────────────────
if st.session_state.dark_mode:
    BG          = "#0f1117"
    SIDEBAR_BG  = "#161b27"
    CARD_BG     = "#1e2535"
    USER_BUBBLE = "linear-gradient(135deg, #4f8bf9, #6a5acd)"
    BOT_BUBBLE  = "#1e2535"
    USER_TEXT   = "#ffffff"
    BOT_TEXT    = "#e2e8f0"
    BORDER      = "#2d3748"
    MUTED       = "#64748b"
    ACCENT      = "#4f8bf9"
    HEADER_TEXT = "#f1f5f9"
    INPUT_BG    = "#1e2535"
    INPUT_TEXT  = "#e2e8f0"
    TAG_BG      = "#0d2137"
    TAG_TEXT    = "#60a5fa"
    AI_TAG_BG   = "#1a1040"
    AI_TAG_TEXT = "#a78bfa"
    TOGGLE_ICON = "☀️"
    TOGGLE_LABEL= "Light Mode"
else:
    BG          = "#f8faff"
    SIDEBAR_BG  = "#ffffff"
    CARD_BG     = "#ffffff"
    USER_BUBBLE = "linear-gradient(135deg, #4f8bf9, #6a5acd)"
    BOT_BUBBLE  = "#f1f5f9"
    USER_TEXT   = "#ffffff"
    BOT_TEXT    = "#1e293b"
    BORDER      = "#e2e8f0"
    MUTED       = "#94a3b8"
    ACCENT      = "#4f8bf9"
    HEADER_TEXT = "#1e293b"
    INPUT_BG    = "#ffffff"
    INPUT_TEXT  = "#1e293b"
    TAG_BG      = "#dbeafe"
    TAG_TEXT    = "#1d4ed8"
    AI_TAG_BG   = "#ede9fe"
    AI_TAG_TEXT = "#6d28d9"
    TOGGLE_ICON = "🌙"
    TOGGLE_LABEL= "Dark Mode"

# ── CSS ──────────────────────────────────────────────────────
st.markdown(f"""
<style>
  @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&family=JetBrains+Mono:wght@400;500&display=swap');

  html, body, [class*="css"] {{
      font-family: 'Plus Jakarta Sans', sans-serif;
      background-color: {BG} !important;
  }}

  .stApp {{
      background-color: {BG} !important;
  }}

  /* Hide default streamlit chrome */
  #MainMenu, footer, header {{ visibility: hidden; }}
  .block-container {{ padding: 0 1rem 6rem 1rem !important; max-width: 780px; }}

  /* ── Header ── */
  .chat-header {{
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 20px 8px 12px 8px;
      border-bottom: 1px solid {BORDER};
      margin-bottom: 20px;
      position: sticky;
      top: 0;
      background: {BG};
      z-index: 100;
  }}
  .header-left {{
      display: flex;
      align-items: center;
      gap: 12px;
  }}
  .bot-logo {{
      width: 46px;
      height: 46px;
      background: linear-gradient(135deg, #4f8bf9, #6a5acd);
      border-radius: 14px;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 22px;
      box-shadow: 0 4px 15px rgba(79,139,249,0.35);
  }}
  .header-title {{
      font-size: 18px;
      font-weight: 700;
      color: {HEADER_TEXT};
      line-height: 1.2;
  }}
  .header-subtitle {{
      font-size: 12px;
      color: {MUTED};
      font-weight: 400;
  }}
  .online-dot {{
      width: 8px;
      height: 8px;
      background: #22c55e;
      border-radius: 50%;
      display: inline-block;
      margin-right: 4px;
      animation: pulse-dot 2s infinite;
  }}
  @keyframes pulse-dot {{
      0%, 100% {{ opacity: 1; transform: scale(1); }}
      50% {{ opacity: 0.6; transform: scale(0.85); }}
  }}

  /* ── Messages ── */
  .msg-wrapper {{ margin-bottom: 18px; }}

  .user-row {{
      display: flex;
      justify-content: flex-end;
      align-items: flex-end;
      gap: 10px;
  }}
  .bot-row {{
      display: flex;
      justify-content: flex-start;
      align-items: flex-end;
      gap: 10px;
  }}

  .avatar {{
      width: 34px;
      height: 34px;
      border-radius: 50%;
      display: flex;
      align-items: center;
      justify-content: center;
      font-size: 16px;
      flex-shrink: 0;
  }}
  .user-avatar {{
      background: linear-gradient(135deg, #4f8bf9, #6a5acd);
      box-shadow: 0 2px 10px rgba(79,139,249,0.3);
  }}
  .bot-avatar {{
      background: linear-gradient(135deg, #1e2535, #2d3748);
      border: 1px solid {BORDER};
  }}

  .user-bubble {{
      background: {USER_BUBBLE};
      color: {USER_TEXT};
      padding: 12px 16px;
      border-radius: 20px 20px 5px 20px;
      max-width: 68%;
      font-size: 14.5px;
      line-height: 1.6;
      box-shadow: 0 4px 15px rgba(79,139,249,0.25);
      word-wrap: break-word;
  }}
  .bot-bubble {{
      background: {BOT_BUBBLE};
      color: {BOT_TEXT};
      padding: 12px 16px;
      border-radius: 20px 20px 20px 5px;
      max-width: 68%;
      font-size: 14.5px;
      line-height: 1.6;
      border: 1px solid {BORDER};
      word-wrap: break-word;
  }}

  .timestamp {{
      font-size: 10.5px;
      color: {MUTED};
      margin-top: 5px;
      font-family: 'JetBrains Mono', monospace;
  }}
  .user-ts {{ text-align: right; padding-right: 44px; }}
  .bot-ts  {{ text-align: left;  padding-left: 44px; }}

  .source-tag {{
      display: inline-flex;
      align-items: center;
      gap: 4px;
      font-size: 10.5px;
      font-weight: 600;
      padding: 3px 10px;
      border-radius: 20px;
      margin-top: 6px;
      letter-spacing: 0.3px;
  }}
  .faq-tag {{
      background: {TAG_BG};
      color: {TAG_TEXT};
      border: 1px solid {TAG_TEXT}33;
  }}
  .invalid-tag {{
      background: #2d0f0f;
      color: #f87171;
      border: 1px solid #f8717133;
  }}
  /* ── Typing animation ── */
  .typing-bubble {{
      background: {BOT_BUBBLE};
      border: 1px solid {BORDER};
      padding: 14px 18px;
      border-radius: 20px 20px 20px 5px;
      display: inline-flex;
      align-items: center;
      gap: 5px;
  }}
  .dot {{
      width: 7px;
      height: 7px;
      background: {MUTED};
      border-radius: 50%;
      animation: typing 1.4s infinite;
  }}
  .dot:nth-child(2) {{ animation-delay: 0.2s; }}
  .dot:nth-child(3) {{ animation-delay: 0.4s; }}
  @keyframes typing {{
      0%, 60%, 100% {{ transform: translateY(0); opacity: 0.4; }}
      30% {{ transform: translateY(-6px); opacity: 1; }}
  }}

  /* ── Welcome card ── */
  .welcome-card {{
      background: {CARD_BG};
      border: 1px solid {BORDER};
      border-radius: 20px;
      padding: 28px 24px;
      text-align: center;
      margin: 20px 0 30px 0;
  }}
  .welcome-icon {{ font-size: 44px; margin-bottom: 12px; }}
  .welcome-title {{
      font-size: 20px;
      font-weight: 700;
      color: {HEADER_TEXT};
      margin-bottom: 8px;
  }}
  .welcome-text {{
      font-size: 14px;
      color: {MUTED};
      line-height: 1.6;
  }}

  /* Suggestion chips */
  .chips {{
      display: flex;
      flex-wrap: wrap;
      gap: 8px;
      justify-content: center;
      margin-top: 18px;
  }}
  .chip {{
      background: {TAG_BG};
      color: {TAG_TEXT};
      border: 1px solid {TAG_TEXT}44;
      padding: 6px 14px;
      border-radius: 20px;
      font-size: 12.5px;
      font-weight: 500;
      cursor: pointer;
  }}

  /* ── Input area ── */
  .stChatInput > div {{
      background: {INPUT_BG} !important;
      border: 1.5px solid {BORDER} !important;
      border-radius: 16px !important;
      color: {INPUT_TEXT} !important;
  }}
  .stChatInput > div:focus-within {{
      border-color: {ACCENT} !important;
      box-shadow: 0 0 0 3px {ACCENT}22 !important;
  }}

  /* ── Toggle button ── */
  .stButton > button {{
      background: {CARD_BG} !important;
      color: {HEADER_TEXT} !important;
      border: 1px solid {BORDER} !important;
      border-radius: 12px !important;
      font-size: 13px !important;
      font-weight: 500 !important;
      padding: 6px 14px !important;
      font-family: 'Plus Jakarta Sans', sans-serif !important;
  }}
  .stButton > button:hover {{
      border-color: {ACCENT} !important;
      color: {ACCENT} !important;
  }}

  /* Divider */
  hr {{ border-color: {BORDER} !important; }}
</style>
""", unsafe_allow_html=True)


# ── Helper: render a message ─────────────────────────────────
def render_message(role, content, timestamp, score=None, source=None):
    if role == "user":
        st.markdown(f"""
        <div class="msg-wrapper">
          <div class="user-row">
            <div class="user-bubble">{content}</div>
            <div class="avatar user-avatar">👤</div>
          </div>
          <div class="timestamp user-ts">{timestamp}</div>
        </div>
        """, unsafe_allow_html=True)
    else:
        if source == "faq" and score is not None:
            tag = f'<span class="source-tag faq-tag">✦ FAQ Match &nbsp;·&nbsp; {round(score*100)}% confidence</span>'
        elif source == "claude":
            tag = '<span class="source-tag ai-tag">✦ AI Answer</span>'
        elif source == "invalid":
            tag = '<span class="source-tag invalid-tag">✦ Out of Scope</span>'
        else:
            tag = ""

        st.markdown(f"""
        <div class="msg-wrapper">
          <div class="bot-row">
            <div class="avatar bot-avatar">🤖</div>
            <div>
              <div class="bot-bubble">{content}</div>
              {tag}
            </div>
          </div>
          <div class="timestamp bot-ts">{timestamp}</div>
        </div>
        """, unsafe_allow_html=True)


# ── Header ───────────────────────────────────────────────────
col1, col2 = st.columns([5, 1])
with col1:
    st.markdown(f"""
    <div class="chat-header">
      <div class="header-left">
        <div class="bot-logo">🤖</div>
        <div>
          <div class="header-title">TechBot</div>
          <div class="header-subtitle">
            <span class="online-dot"></span>Online · Tech Support Assistant
          </div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)
with col2:
    st.markdown("<div style='padding-top:20px'></div>", unsafe_allow_html=True)
    if st.button(f"{TOGGLE_ICON} {TOGGLE_LABEL}"):
        st.session_state.dark_mode = not st.session_state.dark_mode
        st.rerun()

# ── Welcome card (only when no messages) ────────────────────
if not st.session_state.messages:
    st.markdown(f"""
    <div class="welcome-card">
      <div class="welcome-icon">💬</div>
      <div class="welcome-title">How can I help you today?</div>
      <div class="welcome-text">
        I can answer questions about your device, software, connectivity,<br>
        warranty, and more. Try asking something below!
      </div>
      <div class="chips">
        <span class="chip">🔋 Battery issues</span>
        <span class="chip">📶 WiFi problems</span>
        <span class="chip">🔄 Software update</span>
        <span class="chip">🔒 Reset password</span>
        <span class="chip">📷 Camera not working</span>
      </div>
    </div>
    """, unsafe_allow_html=True)

# ── Chat history ─────────────────────────────────────────────
for msg in st.session_state.messages:
    render_message(
        msg["role"], msg["content"], msg["timestamp"],
        msg.get("score"), msg.get("source")
    )

# ── Input ────────────────────────────────────────────────────
user_input = st.chat_input("Ask me anything about your device...")

if user_input:
    now = datetime.now().strftime("%I:%M %p")

    render_message("user", user_input, now)
    st.session_state.messages.append({
        "role": "user", "content": user_input, "timestamp": now
    })

    # Typing animation
    placeholder = st.empty()
    placeholder.markdown(f"""
    <div class="msg-wrapper">
      <div class="bot-row">
        <div class="avatar bot-avatar">🤖</div>
        <div class="typing-bubble">
          <div class="dot"></div>
          <div class="dot"></div>
          <div class="dot"></div>
        </div>
      </div>
    </div>
    """, unsafe_allow_html=True)
    time.sleep(1.2)
    placeholder.empty()

    # Get response
    response, score, source = get_response(user_input)
    render_message("assistant", response, now, score, source)
    st.session_state.messages.append({
        "role": "assistant", "content": response,
        "timestamp": now, "score": score, "source": source
    })