import streamlit as st
from auth import get_current_user, render_auth_screen
from ui import render_todo_dashboard

st.set_page_config(
    page_title="Team Amazing Grace — Multi-User To-Do App",
    page_icon="✅",
    layout="wide",
)

user = get_current_user()
if not user:
    st.title("✅ Team Amazing Grace — Multi-User To-Do App")
    st.caption("ATF AI Challenge • Stage 4 Warmup Exercise")
    st.divider()
    render_auth_screen()
else:
    render_todo_dashboard(user)