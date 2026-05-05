import streamlit as st
import os
from dotenv import load_dotenv
from langgraph.checkpoint.memory import InMemorySaver
from main import execute_query

load_dotenv()


SERVER_HOSTNAME = os.getenv("SERVER_HOSTNAME")
HTTP_PATH = os.getenv("HTTP_PATH")
ACCESS_TOKEN = os.getenv("ACCESS_TOKEN")

st.set_page_config(page_title = 'GENAI - DATA ANALYST',page_icon='🤖')

st.title("GENAI - SQL AGENT")


if 'history' not in st.session_state:
    st.session_state.history = []
    st.session_state.memory = InMemorySaver()
    
for msg in st.session_state.history:
    role = msg['role']
    content = msg['content']
    st.chat_message(role).markdown(content)

prompt = st.chat_input("Ask your queries:")

if prompt:
    st.chat_message('user').markdown(prompt)
    st.session_state.history.append({'role':'user','content':prompt})
    with st.chat_message('ai'):
        with st.spinner("Processing..."):
            res = execute_query(SERVER_HOSTNAME,HTTP_PATH,ACCESS_TOKEN,prompt)
            st.markdown(res)
            st.session_state.history.append({'role':'ai','content':res})