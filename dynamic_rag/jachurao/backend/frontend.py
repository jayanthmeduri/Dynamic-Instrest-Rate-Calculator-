# streamlit_app.py
import streamlit as st
import requests

st.title("💬 Dynamic Interest Rate Assistant")

if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

user_input = st.text_input("Ask something about your interest rate:")

if user_input:
    st.session_state.chat_history.append(("user", user_input))

    # Send input to FastAPI backend
    response = requests.post("http://localhost:8000/calculate", json={"query": user_input})
    result = response.json()

    st.session_state.chat_history.append(("bot", f"Your calculated interest: {result['interest']}\n{result['feedback']}"))

# Display chat history
for role, message in st.session_state.chat_history:
    if role == "user":
        st.markdown(f"**You:** {message}")
    else:
        st.markdown(f"**Bot:** {message}")
