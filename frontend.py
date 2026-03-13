import streamlit as st
import requests
import time

# --- CONFIGURATION ---
API_BASE_URL = "http://localhost:8000"

# --- PAGE SETUP & CUSTOM CSS ---
st.set_page_config(
    page_title="Virtuoso | Your AI Music Expert",
    page_icon="🎵",
    layout="centered"
)

# Custom CSS for a sleek, modern UI
st.markdown("""
<style>
    /* Main background and text */
    .stApp {
        background-color: #121212;
        color: #FFFFFF;
    }
    
    /* Spotify-inspired accent color for primary buttons */
    .stButton > button {
        background-color: #1DB954 !important;
        color: white !important;
        border-radius: 20px !important;
        border: none !important;
        padding: 10px 24px !important;
        font-weight: bold !important;
        transition: all 0.3s ease;
    }
    .stButton > button:hover {
        background-color: #1ed760 !important;
        transform: scale(1.02);
    }

    /* Chat input styling */
    .stChatInputContainer {
        border-radius: 20px !important;
        border: 1px solid #333 !important;
    }

    /* Headers */
    h1, h2, h3 {
        font-family: 'Helvetica Neue', sans-serif;
        color: #FFFFFF;
    }
    .subtitle {
        color: #B3B3B3;
        font-size: 1.1rem;
        margin-bottom: 2rem;
    }
</style>
""", unsafe_allow_html=True)

# --- SESSION STATE INITIALIZATION ---
if "logged_in" not in st.session_state:
    st.session_state.logged_in = False
if "username" not in st.session_state:
    st.session_state.username = ""
if "messages" not in st.session_state:
    st.session_state.messages = [{"role": "assistant", "content": "Hello! I'm Virtuoso, your world-class music agent. Ask me about a song, artist, or lyrics!"}]

# --- FUNCTIONS ---
def register_user(username, password):
    try:
        response = requests.post(f"{API_BASE_URL}/register", json={"username": username, "password": password})
        if response.status_code == 200:
            st.success("Registration successful! You can now log in.")
        elif response.status_code == 400:
            st.error("Username already exists. Try a different one or log in.")
        else:
            st.error(f"Error: {response.text}")
    except Exception as e:
        st.error(f"Failed to connect to backend: {e}")

def send_message(message):
    try:
        payload = {"message": message}
        # Hit the /{username}/chat endpoint you built in FastAPI
        res = requests.post(f"{API_BASE_URL}/{st.session_state.username}/chat", json=payload)
        if res.status_code == 200:
            return res.json().get("response")
        else:
            return f"Error from server: {res.status_code} - {res.text}"
    except Exception as e:
        return f"Could not connect to the backend. Is FastAPI running? Details: {e}"


# --- UI: LOGIN / REGISTRATION ---
if not st.session_state.logged_in:
    st.markdown("<h1 style='text-align: center; font-size: 3.5rem; margin-bottom: 0;'>🎵 Virtuoso</h1>", unsafe_allow_html=True)
    st.markdown("<p style='text-align: center;' class='subtitle'>Your AI-powered music expert, powered by Agno & Spotify.</p>", unsafe_allow_html=True)
    
    st.write("---")
    
    tab1, tab2 = st.tabs(["Login", "Register"])
    
    with tab1:
        st.subheader("Welcome Back")
        # Note: Since your backend lacks a /login endpoint, we simulate login by 
        # just setting the username to access the /{username}/chat endpoint later.
        login_user = st.text_input("Username", key="login_user")
        login_pass = st.text_input("Password", type="password", key="login_pass")
        
        if st.button("Log In", use_container_width=True):
            if login_user:
                st.session_state.logged_in = True
                st.session_state.username = login_user
                st.rerun()
            else:
                st.warning("Please enter a username.")

    with tab2:
        st.subheader("Create an Account")
        reg_user = st.text_input("Choose a Username", key="reg_user")
        reg_pass = st.text_input("Choose a Password", type="password", key="reg_pass")
        
        if st.button("Register", use_container_width=True):
            if reg_user and reg_pass:
                with st.spinner("Registering..."):
                    register_user(reg_user, reg_pass)
            else:
                st.warning("Please fill out both fields.")

# --- UI: CHAT INTERFACE ---
else:
    # Sidebar
    with st.sidebar:
        st.markdown(f"### 👤 Profile")
        st.write(f"Logged in as: **{st.session_state.username}**")
        st.write("---")
        st.markdown("### 🛠️ Capabilities")
        st.markdown("- Find specific songs\n- Search web for missing info\n- Fetch lyrics")
        
        if st.button("Log Out"):
            st.session_state.logged_in = False
            st.session_state.username = ""
            st.session_state.messages = [{"role": "assistant", "content": "Hello! I'm Virtuoso, your world-class music agent. Ask me about a song, artist, or lyrics!"}]
            st.rerun()

    # Main Chat Area
    st.markdown("<h2>🎧 Studio Chat</h2>", unsafe_allow_html=True)
    
    # Display chat messages from history
    for msg in st.session_state.messages:
        avatar = "🎵" if msg["role"] == "assistant" else "👤"
        with st.chat_message(msg["role"], avatar=avatar):
            st.markdown(msg["content"])

    # Accept user input
    if prompt := st.chat_input("Ask about a song, artist, or lyrics..."):
        # Add user message to chat state
        st.session_state.messages.append({"role": "user", "content": prompt})
        
        # Display user message in chat message container
        with st.chat_message("user", avatar="👤"):
            st.markdown(prompt)

        # Display assistant response
        with st.chat_message("assistant", avatar="🎵"):
            with st.spinner("Tuning the instruments and searching..."):
                # Call the FastAPI backend
                response_text = send_message(prompt)
                st.markdown(response_text)
                
        # Add assistant response to chat state
        st.session_state.messages.append({"role": "assistant", "content": response_text})