import os
import time
from datetime import datetime, timedelta
from typing import Any, Dict, Optional

import streamlit as st
from dotenv import load_dotenv
from supabase import Client, create_client

try:
    from supabase import ClientOptions
except ImportError:
    try:
        from supabase.lib.client_options import ClientOptions
    except ImportError:
        ClientOptions = None

try:
    import extra_streamlit_components as stx
except ImportError:
    stx = None

try:
    from streamlit.runtime.scriptrunner import get_script_run_ctx
except ImportError:
    get_script_run_ctx = None

load_dotenv()

COOKIE_REFRESH_KEY = "sb_refresh_token"


@st.cache_resource
def _shared_pkce_storage_dict() -> Dict[str, str]:
    """Server-wide shared dictionary so PKCE code_verifier persists across tabs and reruns."""
    return {}


class _SharedAuthStorage:
    """Supabase-compatible storage adapter backed by Streamlit's shared cache_resource."""

    def get_item(self, key: str) -> Optional[str]:
        return _shared_pkce_storage_dict().get(key)

    def set_item(self, key: str, value: str) -> None:
        _shared_pkce_storage_dict()[key] = value

    def remove_item(self, key: str) -> None:
        _shared_pkce_storage_dict().pop(key, None)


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


def _get_cookie_manager():
    """
    Ensures stx.CookieManager is instantiated at most ONCE per Streamlit script run
    to prevent StreamlitDuplicateElementKey errors across get_current_user() and callbacks.
    """
    if stx is None:
        return None

    run_id = None
    if get_script_run_ctx is not None:
        ctx = get_script_run_ctx()
        run_id = id(ctx) if ctx is not None else None

    if run_id is not None and st.session_state.get("_cm_last_run_id") == run_id:
        return st.session_state.get("_cm_instance")

    cm = stx.CookieManager(key="auth_cookie_manager")
    if run_id is not None:
        st.session_state["_cm_last_run_id"] = run_id
        st.session_state["_cm_instance"] = cm
    return cm


def _format_auth_error(exc: Exception, context: str = "auth") -> str:
    """Maps raw Supabase Auth exceptions to clear, accurate user-facing messages."""
    raw = str(exc).strip()
    msg = raw.lower()

    if "getaddrinfo failed" in msg or "11001" in msg or "connecterror" in msg or "name or service not known" in msg:
        return "Network connection error: unable to reach Supabase. Check your internet connection and try again."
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
    if "security purposes" in msg or "only request this after" in msg:
        return "Please wait 60 seconds before requesting another email."
    if "rate limit" in msg or "too many requests" in msg or "429" in msg:
        return "Supabase email limit reached (2 emails/hour on Free plan). Please wait and try again later."
    if "error sending recovery email" in msg or "smtp" in msg:
        return "Supabase could not send the recovery email. Verify Email provider settings in Supabase."
    if "code verifier" in msg or "code_verifier" in msg:
        return "Reset session expired or server restarted. Please request a fresh reset link below."
    if ("expired" in msg or "otp_expired" in msg) and context == "reset":
        return "Your password reset link has expired or was already used. Please request a new link."
    if context == "reset":
        return f"Password reset error: {raw}"
    return f"{'Login' if context == 'login' else 'Sign up'} failed. Please check your details and try again."


def _is_valid_email(email: str) -> bool:
    """Performs basic format validation on email addresses."""
    cleaned = email.strip()
    if "@" not in cleaned or cleaned.startswith("@") or cleaned.endswith("@"):
        return False
    domain = cleaned.split("@")[-1]
    return "." in domain and not domain.startswith(".") and not domain.endswith(".")


def _build_user_dict(user_obj: Any, session_obj: Any) -> Dict[str, Any]:
    """Builds a normalized session user dictionary from Supabase user and session objects."""
    return {
        "id": user_obj.id,
        "email": user_obj.email,
        "access_token": session_obj.access_token,
        "refresh_token": session_obj.refresh_token,
        "expires_at": session_obj.expires_at,
    }


def _is_recovery_flow_active() -> bool:
    """Returns True when the URL or session state indicates an active password reset link."""
    if st.session_state.get("_recovery_session_ready"):
        return True
    for param in ("code", "error", "error_description"):
        if st.query_params.get(param):
            return True
    return False


def get_supabase() -> Client:
    """Creates and returns a Supabase client configured with PKCE flow and shared storage."""
    url = _get_secret("SUPABASE_URL")
    key = _get_secret("SUPABASE_KEY")
    if not url or not key:
        st.error("Application configuration error: missing SUPABASE_URL or SUPABASE_KEY.")
        st.stop()

    shared_storage = _SharedAuthStorage()
    if ClientOptions is not None:
        try:
            sb = create_client(
                url, key, options=ClientOptions(flow_type="pkce", storage=shared_storage)
            )
        except TypeError:
            sb = create_client(url, key, options=ClientOptions(flow_type="pkce"))
    else:
        sb = create_client(url, key)

    if hasattr(sb, "auth") and hasattr(sb.auth, "_storage"):
        sb.auth._storage = shared_storage

    return sb


def get_current_user() -> Optional[Dict[str, Any]]:
    """
    Returns active authenticated user dict, syncs/clears browser cookies across page
    reloads (F5), refreshes expiring JWT sessions, and yields during password recovery.
    """
    if _is_recovery_flow_active():
        return None

    cm = _get_cookie_manager()

    cookies: Dict[str, Any] = {}
    if cm is not None:
        try:
            cookies = cm.get_all() or {}
        except Exception:
            cookies = {}

    if st.session_state.pop("_pending_cookie_clear", False):
        if cm is not None:
            try:
                cm.delete(COOKIE_REFRESH_KEY)
            except Exception:
                pass
        return None

    user = st.session_state.get("user")

    if isinstance(user, dict) and st.session_state.pop("_pending_cookie_sync", False):
        if cm is not None and user.get("refresh_token"):
            try:
                cm.set(
                    COOKIE_REFRESH_KEY,
                    user["refresh_token"],
                    expires_at=datetime.now() + timedelta(days=7),
                )
            except Exception:
                pass

    if not user or not isinstance(user, dict):
        saved_refresh = cookies.get(COOKIE_REFRESH_KEY)
        if saved_refresh:
            try:
                sb = get_supabase()
                res = sb.auth.refresh_session(saved_refresh)
                if res.user and res.session:
                    restored = _build_user_dict(res.user, res.session)
                    st.session_state["user"] = restored
                    if cm is not None:
                        try:
                            cm.set(
                                COOKIE_REFRESH_KEY,
                                restored["refresh_token"],
                                expires_at=datetime.now() + timedelta(days=7),
                            )
                        except Exception:
                            pass
                    return restored
            except Exception:
                if cm is not None:
                    try:
                        cm.delete(COOKIE_REFRESH_KEY)
                    except Exception:
                        pass
        return None

    expires_at = user.get("expires_at")
    refresh_token = user.get("refresh_token")
    if expires_at and refresh_token and time.time() >= (float(expires_at) - 60):
        try:
            sb = get_supabase()
            res = sb.auth.refresh_session(refresh_token)
            if res.user and res.session:
                refreshed = _build_user_dict(res.user, res.session)
                st.session_state["user"] = refreshed
                if cm is not None:
                    try:
                        cm.set(
                            COOKIE_REFRESH_KEY,
                            refreshed["refresh_token"],
                            expires_at=datetime.now() + timedelta(days=7),
                        )
                    except Exception:
                        pass
                return refreshed
        except Exception:
            st.session_state.pop("user", None)
            if cm is not None:
                try:
                    cm.delete(COOKIE_REFRESH_KEY)
                except Exception:
                    pass
            return None

    return user


def _render_password_recovery_completion() -> bool:
    """
    Completes PKCE password recovery when returning from a Supabase reset link (`?code=...`),
    or surfaces expired-link errors cleanly. Returns True while recovery form is active.
    """
    raw_err = st.query_params.get("error_description") or st.query_params.get("error")
    err_msg = raw_err[0] if isinstance(raw_err, list) and raw_err else raw_err
    if err_msg:
        st.session_state["_recovery_error_msg"] = (
            f"Password reset link error: {str(err_msg).replace('+', ' ')}. "
            "Please request a new reset link below."
        )
        st.query_params.clear()
        return False

    raw_code = st.query_params.get("code")
    auth_code = raw_code[0] if isinstance(raw_code, list) and raw_code else raw_code

    if not auth_code and not st.session_state.get("_recovery_session_ready"):
        return False

    if auth_code and not st.session_state.get("_recovery_session_ready"):
        try:
            sb = get_supabase()
            shared_store = _shared_pkce_storage_dict()
            raw_verifier = next(
                (v for k, v in shared_store.items() if "verifier" in str(k).lower() and v),
                None,
            )

            exchange_params: Dict[str, str] = {"auth_code": str(auth_code)}
            if raw_verifier:
                # Strip supabase-py's '/PASSWORD_RECOVERY' suffix so SHA-256 matches code_challenge
                clean_verifier = str(raw_verifier).split("/PASSWORD_RECOVERY")[0]
                exchange_params["code_verifier"] = clean_verifier

            res = sb.auth.exchange_code_for_session(exchange_params)
            if res.user and res.session:
                st.session_state["_recovery_tokens"] = {
                    "access_token": res.session.access_token,
                    "refresh_token": res.session.refresh_token,
                }
                st.session_state["_recovery_session_ready"] = True
                st.session_state.pop("_recovery_error_msg", None)
                shared_store.clear()
                st.query_params.clear()
        except Exception as exc:
            st.session_state["_recovery_error_msg"] = _format_auth_error(exc, context="reset")
            st.query_params.clear()
            return False

    st.subheader("Set a New Password")

    new_pw = st.text_input(
        "New Password (minimum 6 characters)", type="password", key="recovery_new_pw"
    )
    confirm_pw = st.text_input(
        "Confirm New Password", type="password", key="recovery_confirm_pw"
    )

    col1, col2 = st.columns(2)
    with col1:
        if st.button("Update Password", type="primary", use_container_width=True):
            if not new_pw or len(new_pw) < 6:
                st.error("Password must be at least 6 characters long.")
            elif new_pw != confirm_pw:
                st.error("Passwords do not match.")
            else:
                try:
                    tokens = st.session_state.get("_recovery_tokens", {})
                    sb = get_supabase()
                    if tokens.get("access_token") and tokens.get("refresh_token"):
                        sb.auth.set_session(tokens["access_token"], tokens["refresh_token"])
                    res = sb.auth.update_user({"password": new_pw})
                    if res.user:
                        st.session_state.pop("_recovery_tokens", None)
                        st.session_state.pop("_recovery_session_ready", None)
                        st.session_state["_reset_success_msg"] = (
                            "Password updated successfully! Switch to the Log In tab to sign in."
                        )
                        st.rerun()
                except Exception as exc:
                    st.error(_format_auth_error(exc, context="reset"))
    with col2:
        if st.button("Cancel", use_container_width=True):
            st.session_state.pop("_recovery_tokens", None)
            st.session_state.pop("_recovery_session_ready", None)
            st.rerun()

    return True


def render_auth_screen() -> None:
    """Renders Log In, Sign Up, and Reset Password tabs backed by Supabase Auth."""
    if _render_password_recovery_completion():
        return

    if st.session_state.get("_recovery_error_msg"):
        st.error(st.session_state.pop("_recovery_error_msg"))

    st.subheader("Sign In or Create an Account")
    tab_login, tab_signup, tab_reset = st.tabs(["Log In", "Sign Up", "Reset Password"])

    with tab_login:
        if st.session_state.get("_reset_success_msg"):
            st.success(st.session_state["_reset_success_msg"])

        email = st.text_input("Email", key="login_email")
        password = st.text_input("Password", type="password", key="login_pass")
        if st.button("Log In", type="primary", use_container_width=True):
            st.session_state.pop("_reset_success_msg", None)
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
                        st.session_state["user"] = _build_user_dict(res.user, res.session)
                        st.session_state["_pending_cookie_sync"] = True
                        st.rerun()
                    else:
                        st.error("Unable to start session. Please verify your credentials.")
                except Exception as exc:
                    st.error(_format_auth_error(exc, context="login"))

    with tab_signup:
        new_email = st.text_input("Email", key="signup_email")
        new_pass = st.text_input(
            "Password (minimum 6 characters)", type="password", key="signup_pass"
        )
        if st.button("Create Account", use_container_width=True):
            st.session_state.pop("_reset_success_msg", None)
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
                    identities = getattr(res.user, "identities", None) if res.user else None
                    if res.user and identities is not None and len(identities) == 0:
                        st.error("An account with this email already exists. Please log in instead.")
                    elif res.user and res.session:
                        st.session_state["user"] = _build_user_dict(res.user, res.session)
                        st.session_state["_pending_cookie_sync"] = True
                        st.rerun()
                    elif res.user:
                        st.success("Account created! Switch to the Log In tab to sign in.")
                    else:
                        st.error("Could not create account. Please try again.")
                except Exception as exc:
                    st.error(_format_auth_error(exc, context="signup"))

    with tab_reset:
        st.caption("Enter your registered email address to receive a password reset link.")
        reset_email = st.text_input("Registered Email", key="reset_email")
        if st.button("Send Reset Link", use_container_width=True):
            st.session_state.pop("_reset_success_msg", None)
            clean_reset = (reset_email or "").strip()
            if not clean_reset:
                st.error("Please enter your email address.")
            elif not _is_valid_email(clean_reset):
                st.error("Please enter a valid email address.")
            else:
                try:
                    _shared_pkce_storage_dict().clear()
                    sb = get_supabase()
                    configured_url = _get_secret("APP_URL")
                    redirect_url = (
                        configured_url.rstrip("/")
                        if configured_url and "your-app-name" not in configured_url
                        else "http://localhost:8501"
                    )
                    sb.auth.reset_password_for_email(
                        clean_reset, {"redirect_to": redirect_url}
                    )
                    st.session_state["_reset_success_msg"] = (
                        "Reset link sent! Delete older reset emails, open the newest email "
                        "from Supabase Auth, and click the link promptly."
                    )
                except Exception as exc:
                    st.error(_format_auth_error(exc, context="reset"))

        if st.session_state.get("_reset_success_msg"):
            st.success(st.session_state["_reset_success_msg"])


def logout_user() -> None:
    """Signs out of Supabase Auth, clears local session state, and schedules cookie removal."""
    user = st.session_state.get("user")
    try:
        sb = get_supabase()
        if isinstance(user, dict) and user.get("access_token") and user.get("refresh_token"):
            sb.auth.set_session(user["access_token"], user["refresh_token"])
        sb.auth.sign_out()
    except Exception:
        pass

    for key in (
        "user",
        "selected_list_id",
        "active_list_id",
        "_pending_cookie_sync",
        "_recovery_tokens",
        "_recovery_session_ready",
        "_reset_success_msg",
        "_recovery_error_msg",
    ):
        st.session_state.pop(key, None)

    st.session_state["_pending_cookie_clear"] = True
    st.rerun()