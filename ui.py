import os
from uuid import uuid4

import requests
import streamlit as st

st.set_page_config(page_title="Chat – Magias Harry Potter", page_icon=":sparkles:")
st.title("Chat – Assistente de Magias")

# Para este projeto usamos o endpoint principal /v1/query
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000/v1/query")

st.caption("Converse com o agente RAG sobre magias de Harry Potter.")

if "chat" not in st.session_state:
    st.session_state.chat = []
if "session_id" not in st.session_state:
    st.session_state.session_id = str(uuid4())

for role, msg in st.session_state.chat:
    with st.chat_message(role):
        st.markdown(msg)

prompt = st.chat_input("Digite sua pergunta")
if prompt:
    st.session_state.chat.append(("user", prompt))
    with st.chat_message("user"):
        st.markdown(prompt)

    with st.chat_message("assistant"):
        with st.spinner("Consultando API..."):
            payload = {
                "question": prompt,
                "session_id": st.session_state.session_id,
            }
            try:
                r = requests.post(API_URL, json=payload, timeout=30)
                r.raise_for_status()
                data = r.json()
                answer = data.get("answer") or data.get("message", "")
                sources = data.get("sources", [])
            except requests.RequestException as e:
                answer = f"Erro: {e}"
                sources = []
            st.markdown(answer)
            if sources:
                st.caption("Fontes:")
                for source in sources:
                    title = source.get("title") or "Fonte"
                    st.markdown(f"- {title}")
