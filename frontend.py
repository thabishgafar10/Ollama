import streamlit as st
import requests

BASE_URL = "http://127.0.0.1:8000"

st.set_page_config(page_title="Ollama Chatbot", layout="wide")
st.title("💬 Ollama Chatbot")

# -------- Sidebar --------

st.sidebar.title("Chats")

if st.sidebar.button("➕ New Chat"):
    r = requests.post(f"{BASE_URL}/new-chat")
    st.session_state.chat_id = r.json()["chat_id"]
    st.session_state.messages = []

# load chats
chats = requests.get(f"{BASE_URL}/chats").json()

for chat in chats:
    if st.sidebar.button(f"Chat {chat[0]}", key=chat[0]):
        st.session_state.chat_id = chat[0]
        msgs = requests.get(f"{BASE_URL}/messages/{chat[0]}").json()
        st.session_state.messages = [
            {"role": r, "content": m} for r, m in msgs
        ]

# -------- Chat Area --------

if "chat_id" not in st.session_state:
    st.info("Create or select a chat")
    st.stop()

if "messages" not in st.session_state:
    st.session_state.messages = []

for msg in st.session_state.messages:
    with st.chat_message(msg["role"]):
        st.markdown(msg["content"])

with st.form("chat_form", clear_on_submit=True):
    user_input = st.text_input("Type a message")
    send = st.form_submit_button("Send")

if send and user_input:
    st.session_state.messages.append(
        {"role": "user", "content": user_input}
    )

    r = requests.post(
        f"{BASE_URL}/chat",
        json={
            "message": user_input,
            "chat_id": st.session_state.chat_id
        }
    )

    bot_reply = r.json()["response"]

    st.session_state.messages.append(
        {"role": "assistant", "content": bot_reply}
    )

    st.rerun()
