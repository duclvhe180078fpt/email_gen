import streamlit as st
import time
import openai
from openai.types.chat import ChatCompletionMessageParam
from typing import cast

# Fetch API credentials from Streamlit Secrets with local fallbacks
api_key = st.secrets.get("OPENAI_API_KEY", "sk-bD-s4c7jWMx_He_LAbh89Q")
base_url = st.secrets.get("OPENAI_BASE_URL", "https://aiportalapi.stu-platform.live/jpe")
deployment_name = st.secrets.get("OPENAI_MODEL", "GPT-4o-mini")

client = openai.OpenAI(
    base_url=base_url,
    api_key=api_key
)

# --- MOCK AGENT FUNCTION ---
# Replace this with your actual agent logic (e.g., OpenAI, LangChain, CrewAI)
def run_ai_agent(user_prompt: str) -> str:
    cleaned_prompt = user_prompt.strip()
    if cleaned_prompt.startswith('/generate'):
        instruction = cleaned_prompt[len('/generate'):].strip()
        if not instruction:
            return "Please provide instructions after `/generate` (e.g., `/generate pitch our product to a client`)."
        sys_prompt = """You are a helpful assistant specialized in writing professional emails from scratch based on the provided instructions. 
        For details that's not known, simply keep it blank as a fill-in later."""
        prompt_content = f"Write an email based on the following instructions:\n{instruction}"
    elif cleaned_prompt.startswith('/reply'):
        email_content = cleaned_prompt[len('/reply'):].strip()
        if not email_content:
            return "Please provide the email content after `/reply` to draft a response."
        sys_prompt = """You are a helpful assistant specialized in drafting professional reply emails. 
        For details that's not known, simply keep it blank as a fill-in later."""
        prompt_content = f"Draft a response to the following email:\n{email_content}"
    else:
        # Default behavior: treat as a reply request
        sys_prompt = """You are a helpful assistant specialized in drafting professional reply emails. 
        For details that's not known, simply keep it blank as a fill-in later."""
        prompt_content = f"Draft a response to the following email:\n{cleaned_prompt}"

    response = client.chat.completions.create(
        model=deployment_name,
        messages=cast(list[ChatCompletionMessageParam], cast(object, [
            {"role": "system", "content": sys_prompt},
            {"role": "user", "content": prompt_content}
        ]))
    )
 
    summary = response.choices[0].message.content.strip()
    return summary

# --- STREAMLIT UI CONFIGURATION ---
st.set_page_config(page_title="AI Agent Interface", page_icon="🤖", layout="centered")
st.title("🤖 AI Agent Assistant")
st.write("I will help you draft and reply to emails efficiently.")
st.markdown("""
**Available Commands:**
* `/generate <instructions>` - Generate a new email from scratch.
* `/reply <email_content>` - Draft a reply to the incoming email (default if no command is specified).
""")

# --- CHAT HISTORY MANAGEMENT ---
# Initialize chat history in session state so it persists across refreshes
if "messages" not in st.session_state:
    st.session_state.messages = [
        {"role": "assistant", "content": "Hello! How can I help you today?"}
    ]

# Display historical messages from session state
for message in st.session_state.messages:
    with st.chat_message(message["role"]):
        st.markdown(message["content"])

# --- USER INPUT & AGENT EXECUTION ---
# React to user input
if user_input := st.chat_input("Type /generate [prompt] or /reply [email], or start typing directly..."):
    
    # 1. Display user message in chat message container
    with st.chat_message("user"):
        st.markdown(user_input)
        
    # 2. Add user message to chat history
    st.session_state.messages.append({"role": "user", "content": user_input})

    # 3. Generate agent response with a status indicator/spinner
    with st.chat_message("assistant"):
        with st.spinner("Agent is thinking and executing tasks..."):
            agent_response = run_ai_agent(user_input)
            st.markdown(agent_response)
            
    # 4. Add assistant response to chat history
    st.session_state.messages.append({"role": "assistant", "content": agent_response})
