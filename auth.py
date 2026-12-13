import os
import time
from typing import Any, Dict, Optional

import streamlit as st
from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()


def _get_secret(key: str) -> str:
    """Safely reads a config value from environment variables or Streamlit secrets."""
    env_val = os.getenv(key)
    if env_val:
        return env_val.strip()
    try:
        secret_val = st.secrets.get(key, "")
        return str(secret_val).strip() if secret_val else ""
    except Exception:
        return ""


def _format_auth_error(exc: Exception, context: str = "auth") -> str:
    """Maps raw Supabase Auth exceptions to clean, user-friendly error messages."""
    msg = str(exc).lower()
    if "invalid login credentials" in msg or "invalid_credentials" in msg:
        return "Invalid email or password. Please try again."
    if "email not confirmed" in msg:
        return "Please confirm your email address before logging in."
    if "user already registered" in msg or "already exists" in msg:
        return "An account with this email already exists. Please log in instead."
    if "password" in msg and ("6" in msg or "weak" in msg or "short" in msg):
        return "Password must be at least 6 characters long."
    if "invalid email" in msg or "unable to validate email" in msg:
        return "Please enter a valid email address."
    if "rate limit" in msg or "too many requests" in msg:
        return "Too many attempts. Please wait a moment and try again."
    return f"{'Login' if context == 'login' else 'Sign up'} failed. Please check your details and try again."


def _is_valid_email(email: str) -> bool:
    """Performs basic format validation on email addresses."""
    cleaned = email.strip()
    if "@" not in cleaned or cleaned.startswith("@") or cleaned.endswith("@"):
        return False
    domain = cleaned.split("@")[-1]
    return "." in domain and not domain.startswith(".") and not domain.endswith(".")


def get_supabase() -> Client:
    """Creates and returns a Supabase client configured from env or Streamlit secrets."""
    url = _get_secret("SUPABASE_URL")
    key = _get_secret("SUPABASE_KEY")
    if not url or not key:
        st.error("Application configuration error: missing SUPABASE_URL or SUPABASE_KEY.")
        st.stop()
    return create_client(url, key)


def get_current_user() -> Optional[Dict[str, Any]]:
    """Returns active authenticated user dict or refreshes/clears an expired session."""
    user = st.session_state.get("user")
    if not user or not isinstance(user, dict):
        return None

    expires_at = user.get("expires_at")
    refresh_token = user.get("refresh_token")

    # Refresh token automatically if within 60 seconds of expiration
    if expires_at and refresh_token and time.time() >= (float(expires_at) - 60):
        try:
            sb = get_supabase()
            res = sb.auth.refresh_session(refresh_token)
            if res.user and res.session:
                refreshed_user = {
                    "id": res.user.id,
                    "email": res.user.email,
                    "access_token": res.session.access_token,
                    "refresh_token": res.session.refresh_token,
                    "expires_at": res.session.expires_at,
                }
                st.session_state["user"] = refreshed_user
                return refreshed_user
        except Exception:
            st.session_state.pop("user", None)
            return None

    return user


def render_auth_screen() -> None:
    """Renders Log In and Sign Up tabs backed by Supabase Auth."""
    st.subheader("Sign In or Create an Account")
    tab_login, tab_signup = st.tabs(["Log In", "Sign Up"])

    with tab_login:
        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_pass")
        if st.button("Log In", type="primary", use_container_width=True):
            clean_email = (email or "").strip()
            if not clean_email or not password:
                st.error("Please enter both your email and password.")
            elif not _is_valid_email(clean_email):
                st.error("Please enter a valid email address.")
            else:
                try:
                    sb = get_supabase()
                    res = sb.auth.sign_in_with_password(
                        {"email": clean_email, "password": password}
                    )
                    if res.user and res.session:
                        st.session_state["user"] = {
                            "id": res.user.id,
                            "email": res.user.email,
                            "access_token": res.session.access_token,
                            "refresh_token": res.session.refresh_token,
                            "expires_at": res.session.expires_at,
                        }
                        st.rerun()
                    else:
                        st.error("Unable to start session. Please verify your email or credentials.")
                except Exception as exc:
                    st.error(_format_auth_error(exc, context="login"))

    with tab_signup:
        new_email = st.text_input("Email", key="signup_email")
        new_pass = st.text_input(
            "Password (minimum 6 characters)", type="password", key="signup_pass"
        )
        if st.button("Create Account", use_container_width=True):
            clean_new_email = (new_email or "").strip()
            if not clean_new_email or not new_pass:
                st.error("Please enter an email address and password.")
            elif not _is_valid_email(clean_new_email):
                st.error("Please enter a valid email address.")
            elif len(new_pass) < 6:
                st.error("Password must be at least 6 characters long.")
            else:
                try:
                    sb = get_supabase()
                    res = sb.auth.sign_up(
                        {"email": clean_new_email, "password": new_pass}
                    )
                    # Supabase returns empty identities when email already exists (with confirm enabled)
                    identities = getattr(res.user, "identities", None) if res.user else None
                    if res.user and identities is not None and len(identities) == 0:
                        st.error("An account with this email already exists. Please log in instead.")
                    elif res.user and res.session:
                        st.session_state["user"] = {
                            "id": res.user.id,
                            "email": res.user.email,
                            "access_token": res.session.access_token,
                            "refresh_token": res.session.refresh_token,
                            "expires_at": res.session.expires_at,
                        }
                        st.rerun()
                    elif res.user:
                        st.success("Account created! Switch to the Log In tab to sign in.")
                    else:
                        st.error("Could not create account. Please try again.")
                except Exception as exc:
                    st.error(_format_auth_error(exc, context="signup"))


def logout_user() -> None:
    """Signs out of Supabase Auth and clears all local session state."""
    user = st.session_state.get("user")
    try:
        sb = get_supabase()
        if isinstance(user, dict) and user.get("access_token") and user.get("refresh_token"):
            sb.auth.set_session(user["access_token"], user["refresh_token"])
        sb.auth.sign_out()
    except Exception:
        pass

    for key in ("user", "selected_list_id", "active_list_id"):
        st.session_state.pop(key, None)
    st.rerun()