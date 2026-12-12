import streamlit as st
from auth import get_current_user, render_auth_screen, logout_user
from ui import render_todo_dashboard

st.set_page_config(page_title="Amazing Grace | Multi-User To-Do App", page_icon="✅", layout="wide")

st.title("✅ Team Amazing Grace — Multi-User To-Do App")
st.caption("ATF AI Challenge • Stage 4 Warmup Exercise")

user = get_current_user()

if not user:
    render_auth_screen()
else:
    col1, col2 = st.columns([5, 1])
    with col1:
        st.write(f"Signed in: **{user['email']}**")
    with col2:
        if st.button("Log Out", use_container_width=True):
            logout_user()
    st.divider()
    render_todo_dashboard(user)
