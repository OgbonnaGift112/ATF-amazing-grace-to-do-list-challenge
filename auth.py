import os
import streamlit as st
from dotenv import load_dotenv
from supabase import create_client, Client

load_dotenv()

def get_supabase() -> Client:
    url = os.getenv("SUPABASE_URL") or st.secrets.get("SUPABASE_URL", "")
    key = os.getenv("SUPABASE_KEY") or st.secrets.get("SUPABASE_KEY", "")
    if not url or not key:
        st.error("Missing SUPABASE_URL or SUPABASE_KEY in environment/secrets.")
        st.stop()
    return create_client(url, key)

def get_current_user():
    """Returns active authenticated user dict {'id': ..., 'email': ..., 'access_token': ...} or None."""
    return st.session_state.get("user")

def render_auth_screen():
    """Renders Sign In / Sign Up tabs backed by Supabase Auth (bcrypt password hashing)."""
    st.subheader("Sign In or Create an Account")
    tab_login, tab_signup = st.tabs(["Log In", "Sign Up"])

    with tab_login:
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_pass")
        if st.button("Log In", type="primary", use_container_width=True):
            if not email or not password:
                st.error("Please enter both email and password.")
            else:
                try:
                    sb = get_supabase()
                    res = sb.auth.sign_in_with_password({"email": email.strip(), "password": password})
                    if res.user and res.session:
                        st.session_state["user"] = {
                            "id": res.user.id,
                            "email": res.user.email,
                            "access_token": res.session.access_token,
                        }
                        st.rerun()
                except Exception as exc:
                    st.error(f"Login failed: {exc}")

    with tab_signup:
        new_email = st.text_input("Email", key="signup_email")
        new_pass = st.text_input("Password (minimum 6 characters)", type="password", key="signup_pass")
        if st.button("Create Account", use_container_width=True):
            if not new_email or len(new_pass) < 6:
                st.error("Enter a valid email and a password with at least 6 characters.")
            else:
                try:
                    sb = get_supabase()
                    res = sb.auth.sign_up({"email": new_email.strip(), "password": new_pass})
                    if res.user:
                        st.success("Account created! Switch to the Log In tab to sign in.")
                except Exception as exc:
                    st.error(f"Sign up failed: {exc}")

def logout_user():
    """Signs out of Supabase and clears local session state."""
    try:
        get_supabase().auth.sign_out()
    except Exception:
        pass
    st.session_state.pop("user", None)
    st.rerun()
