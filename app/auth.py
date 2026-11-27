import streamlit as st
import hashlib
import time

# Helper to hash passwords
def hash_password(password):
    return hashlib.sha256(str.encode(password)).hexdigest()

def init_auth(db_session, User_Model):
    st.set_page_config(page_title="Smart Support Routing Engine", page_icon="📥", layout="wide")

    # Initialize session state keys
    if "authenticated" not in st.session_state:
        st.session_state.authenticated = False
        st.session_state.username = None
        st.session_state.role = None

    # Dynamic Background 
    if not st.session_state.authenticated:
        st.markdown("""
            <style>
            .block-container { 
                padding-top: 2rem; 
                padding-bottom: 1rem; 
                padding-left: 4rem; 
                padding-right: 4rem; 
                max-width: 100%; 
            }
            
            .stApp {
                background-image: linear-gradient(rgba(15, 14, 23, 0.75), rgba(15, 14, 23, 0.75)), 
                                  url('https://images.pexels.com/photos/8264/pexels-photo.jpg') !important;
                background-size: cover !important;
                background-position: center !important;
                background-attachment: fixed !important;
            }
            
            [data-testid="stHeader"] {
                background-color: rgba(0,0,0,0);
            }
            
            /* Left Column Panel (Glassmorphism Deep Purple Form) */
            [data-testid="stColumn"]:nth-child(4) {
                background-color: rgba(94, 97, 98, 0.45) !important;
                backdrop-filter: blur(12px);
                -webkit-backdrop-filter: blur(12px);
                padding: 50px 60px !important;
                border-radius: 10px 10px 10px 10px;
                border: 1px solid rgba(255, 255, 255, 0.1);
                border-right: none;
                box-shadow: -5px 5px 25px rgba(0,0,0,0.3);
                min-height: 550px;
            }
            
            .login-header {
                font-family: 'Inter', sans-serif;
                color: #ffffff !important;
                text-align: left;
                font-weight: 700;
                font-size: 2.2rem;
                margin-top: 20px;
                margin-bottom: 5px;
            }
            
            .login-subtitle {
                color: #d1c7ff !important;
                text-align: left;
                font-size: 14px;
                margin-bottom: 40px;
            }
            
            label[data-testid="stWidgetLabel"] p {
                color: #ffffff !important;
                font-weight: 500;
            }
            
            div[data-baseweb="input"] {
                background-color: rgba(255, 255, 255, 0.1) !important;
                border: 1px solid rgba(255, 255, 255, 0.2) !important;
                border-radius: 6px !important;
            }
            div[data-baseweb="input"] input {
                color: white !important;
            }

            div.stFormSubmitButton > button:first-child {
                background-color: #6c5ce7 !important;
                color: white !important;
                border: 1px solid rgba(255,255,255,0.2) !important;
                padding: 12px 20px !important;
                border-radius: 6px !important;
                font-weight: 600 !important;
                letter-spacing: 0.5px;
                transition: all 0.3s ease;
                margin-top: 15px;
            }
            div.stFormSubmitButton > button:first-child:hover {
                background-color: #5b4cdb !important;
                box-shadow: 0 4px 15px rgba(108, 92, 231, 0.5);
            }            
            </style>
        """, unsafe_allow_html=True)
        
        # Login Interface Layout
        st.markdown("<div style='padding-top: 10vh;'></div>", unsafe_allow_html=True)
        col_space1, col_left, col_mid, col_right, col_space2 = st.columns([1, 4.5, 0.1, 4.5, 1])

        with col_right:
            st.markdown('<h1 class="login-header">📥 Login</h1>', unsafe_allow_html=True)
            st.markdown('<p class="login-subtitle">AI Email Routing System Management Portal</p>', unsafe_allow_html=True)
                       
            with st.form("login_form", border=False):
                username = st.text_input("Username", placeholder="Enter username")
                password = st.text_input("Password", type="password", placeholder="••••••••")
                submit_button = st.form_submit_button("LOGIN", type="primary", use_container_width=True)

            if submit_button:
                if not username or not password:
                    st.warning("Please fill out both fields.")
                else:
                    with st.spinner("Authenticating securely..."):
                        time.sleep(1) 
                                        
                    user = db_session.query(User_Model).filter_by(username=username).first()
                    if user and user.password_hash == hash_password(password):
                        st.session_state.authenticated = True
                        st.session_state.username = user.username
                        st.session_state.role = user.role
                        st.toast(f"Welcome back, {user.username}!", icon="🎉")
                        time.sleep(0.5)
                        st.rerun()
                    else:
                        st.error("Invalid username or password.")  
                                        
    else:
        # DASHBOARD PAGE: Force clean black background if logged in
        st.markdown("""
            <style>
            .stApp {
                background-image: none !important;
                background-color: #000000 !important;
            }
            </style>
        """, unsafe_allow_html=True)
        return True

def logout():
    st.sidebar.button("Log Out", on_click=lambda: st.session_state.clear())