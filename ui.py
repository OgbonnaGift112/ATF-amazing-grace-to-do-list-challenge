"""Dashboard UI for Team Amazing Grace's multi-user to-do application."""

from html import escape

import streamlit as st

from database import (
    add_item,
    create_list,
    delete_item,
    delete_list,
    get_list_items,
    get_user_lists,
    rename_list,
    toggle_item_done,
    update_item,
)


# ---------------------------------------------------------------------------
# DESIGN
# ---------------------------------------------------------------------------

def render_styles():
    """Apply the dashboard's shared visual styles."""
    st.markdown(
        """
        <style>
        /* ---------- PAGE ---------- */
        .stApp {
            background: #F3F5F8;
            color: #263445;
            font-family: Inter, -apple-system, BlinkMacSystemFont, sans-serif;
        }

        .main .block-container {
            max-width: 1180px;
            padding: 2rem 2.5rem 4rem;
        }

        h1, h2, h3 {
            color: #263445;
            font-weight: 700;
            letter-spacing: -0.5px;
        }

        p { color: #536273; }

        /* ---------- SIDEBAR ---------- */
        [data-testid="stSidebar"] {
            background: #FFFFFF;
            border-right: 1px solid #DCE2E9;
        }

        [data-testid="stSidebar"] > div:first-child {
            padding-top: 2rem;
        }

        /* ---------- INPUTS ---------- */
        [data-testid="stTextInput"] {
            max-width: 680px;
        }

        .stTextInput input {
            width: 100%;
            min-height: 44px;
            color: #263445 !important;
            background: #FFFFFF !important;
            border: 1px solid #C8D1DC !important;
            border-radius: 8px !important;
            font-size: 14px;
        }

        .stTextInput input::placeholder {
            color: #667789 !important;
            opacity: 1 !important;
        }

        .stTextInput input:focus {
            border-color: #526B87 !important;
            box-shadow: 0 0 0 1px #526B87 !important;
        }

        /* Labels and helper text need enough contrast too. */
        [data-testid="stTextInput"] label,
        [data-testid="stCheckbox"] label,
        [data-testid="stCaptionContainer"] {
            color: #536273 !important;
        }

        /* ---------- BUTTONS ---------- */
        .stButton > button,
        .stFormSubmitButton > button {
            min-height: 40px;
            color: #263445 !important;
            background: #FFFFFF !important;
            border: 1px solid #C8D1DC !important;
            border-radius: 8px !important;
            font-weight: 650 !important;
            transition: background 0.2s ease, border-color 0.2s ease;
        }

        .stButton > button:hover,
        .stFormSubmitButton > button:hover {
            color: #24364A !important;
            background: #E9EEF4 !important;
            border-color: #8294A8 !important;
        }

        /* Primary actions use a calm, darker blue instead of a bright accent. */
        .stButton > button[kind="primary"],
        .stFormSubmitButton > button[kind="primary"] {
            color: #FFFFFF !important;
            background: #405873 !important;
            border-color: #405873 !important;
        }

        .stButton > button[kind="primary"]:hover,
        .stFormSubmitButton > button[kind="primary"]:hover {
            color: #FFFFFF !important;
            background: #30465F !important;
            border-color: #30465F !important;
        }

        /* ---------- METRICS ---------- */
        [data-testid="stMetric"] {
            padding: 20px;
            background: #FFFFFF;
            border: 1px solid #DCE2E9;
            border-radius: 12px;
            box-shadow: 0 2px 7px rgba(28, 43, 59, 0.035);
        }

        [data-testid="stMetricLabel"] {
            color: #536273 !important;
            font-size: 13px;
            font-weight: 600;
        }

        [data-testid="stMetricValue"] {
            color: #263445 !important;
            font-size: 28px;
            font-weight: 750;
        }

        /* ---------- LIST PANELS ---------- */
        [data-testid="stExpander"] {
            margin-bottom: 12px;
            overflow: hidden;
            background: #FFFFFF;
            border: 1px solid #DCE2E9;
            border-radius: 12px;
        }

        [data-testid="stExpander"] summary {
            color: #263445;
            font-weight: 650;
        }

        [data-testid="stCheckbox"] { padding-top: 5px; }

        hr { border-color: #DCE2E9; }

        /* ---------- DASHBOARD TEXT ---------- */
        .brand-label {
            margin-bottom: 8px;
            color: #526B87;
            font-size: 12px;
            font-weight: 750;
            letter-spacing: 1.3px;
            text-transform: uppercase;
        }

        .dashboard-title {
            margin-bottom: 5px;
            color: #263445;
            font-size: 33px;
            font-weight: 800;
            letter-spacing: -1.2px;
        }

        .dashboard-subtitle {
            margin-bottom: 25px;
            color: #536273;
            font-size: 14px;
        }

        .section-title {
            margin-top: 15px;
            margin-bottom: 5px;
            color: #263445;
            font-size: 20px;
            font-weight: 750;
        }

        .section-subtitle {
            margin-bottom: 18px;
            color: #667789;
            font-size: 13px;
        }

        .task-title {
            padding-top: 7px;
            color: #334456;
            font-size: 14px;
            font-weight: 650;
        }

        .completed-task {
            color: #788695;
            text-decoration: line-through;
        }

        .empty-state {
            padding: 35px 20px;
            background: #FFFFFF;
            border: 1px dashed #AEBAC7;
            border-radius: 13px;
            text-align: center;
        }

        .empty-state h3 {
            margin-bottom: 7px;
            color: #263445;
            font-size: 18px;
        }

        .empty-state p {
            margin-bottom: 0;
            color: #536273;
            font-size: 13px;
        }

        .progress-label {
            margin-bottom: 5px;
            color: #536273;
            font-size: 12px;
            font-weight: 650;
        }

        /* ---------- RESPONSIVE ---------- */
        @media (max-width: 768px) {
            .main .block-container {
                padding: 1.2rem 1rem 3rem;
            }

            [data-testid="stTextInput"] {
                max-width: 100%;
            }

            .dashboard-title { font-size: 27px; }
            [data-testid="stMetric"] { padding: 13px; }
            [data-testid="stMetricValue"] { font-size: 22px; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# SHARED DISPLAY COMPONENTS
# ---------------------------------------------------------------------------

def render_header(user):
    """Show the workspace heading and signed-in user's email."""
    email = escape(user.get("email", "there"))

    st.markdown(
        '<div class="brand-label">TEAM AMAZING GRACE</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="dashboard-title">My Workspace</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        f'<div class="dashboard-subtitle">Welcome back, {email}. '
        "Here's what's happening with your tasks.</div>",
        unsafe_allow_html=True,
    )


def render_empty_state():
    """Show guidance when the user has not created any lists."""
    st.markdown(
        """
        <div class="empty-state">
            <h3>Nothing here yet</h3>
            <p>Create your first list and start organising your work.</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_statistics(items_by_list):
    """Calculate and display task totals and overall completion."""
    all_items = []

    for items in items_by_list.values():
        all_items.extend(items)

    total = len(all_items)
    completed = sum(item["is_done"] for item in all_items)
    pending = total - completed
    completion_rate = round(completed / total * 100) if total else 0

    metric_columns = st.columns(3)

    metric_columns[0].metric("Total Tasks", total)
    metric_columns[1].metric("Completed", completed)
    metric_columns[2].metric("Pending", pending)

    st.markdown(
        f'<div class="progress-label">Overall completion · '
        f'{completion_rate}%</div>',
        unsafe_allow_html=True,
    )
    st.progress(completion_rate / 100)


# ---------------------------------------------------------------------------
# LIST CREATION
# ---------------------------------------------------------------------------

def render_create_list(user):
    """Render the form used to create a new task list."""
    with st.expander("＋ Create a new list", expanded=False):
        with st.form("create_list_form", clear_on_submit=True):
            title = st.text_input(
                "List name",
                placeholder="e.g. Project Tasks, Personal Goals...",
            )
            submitted = st.form_submit_button(
                "Create List",
                type="primary",
                use_container_width=True,
            )

        if not submitted:
            return

        if not title.strip():
            st.warning("Please enter a list name.")
            return

        try:
            create_list(user, title)
            st.success("Your list has been created!")
            st.rerun()
        except Exception as error:
            st.error(f"Could not create list: {error}")


# ---------------------------------------------------------------------------
# TASK ACTIONS
# ---------------------------------------------------------------------------

def render_task_editor(user, item):
    """Show the inline form for editing a task."""
    item_id = item["id"]

    with st.form(f"edit_form_{item_id}"):
        new_title = st.text_input("Task title", value=item["title"])
        new_notes = st.text_input(
            "Notes",
            value=item.get("notes", ""),
        )
        save_col, cancel_col = st.columns(2)

        with save_col:
            save_clicked = st.form_submit_button(
                "Save Changes",
                use_container_width=True,
            )

        with cancel_col:
            cancel_clicked = st.form_submit_button(
                "Cancel",
                use_container_width=True,
            )

    if save_clicked:
        if not new_title.strip():
            st.warning("Task title cannot be empty.")
            return

        try:
            update_item(user, item_id, new_title, new_notes)
            st.session_state.pop("editing_item", None)
            st.success("Task updated successfully!")
            st.rerun()
        except Exception as error:
            st.error(f"Could not update task: {error}")


def render_task_delete_confirmation(user, item_id):
    """Ask for confirmation before deleting a task."""
    st.warning("Are you sure you want to delete this task?")
    yes_col, no_col = st.columns(2)

    with yes_col:
        if st.button(
            "Yes, delete",
            key=f"confirm_delete_{item_id}",
            use_container_width=True,
        ):
            try:
                delete_item(user, item_id)
                st.session_state.pop("delete_item", None)
                st.success("Task deleted successfully!")
                st.rerun()
            except Exception as error:
                st.error(f"Could not delete task: {error}")
            except Exception as error:
                st.error(f"Could not delete task: {error}")

    with no_col:
        if st.button(
            "Cancel",
            key=f"cancel_delete_{item_id}",
            use_container_width=True,
        ):
            st.session_state.pop("delete_item", None)
            st.rerun()


def render_task(user, item):
    """Render one task row and its available actions."""
    item_id = item["id"]
    checkbox_col, title_col, edit_col, delete_col = st.columns(
        [0.55, 5, 0.65, 0.65]
    )

    with checkbox_col:
        checked = st.checkbox(
            "Completed",
            value=item["is_done"],
            key=f"done_{item_id}",
            label_visibility="collapsed",
        )

    if checked != item["is_done"]:
        try:
            toggle_item_done(user, item_id, checked)
            st.rerun()
        except Exception as error:
            st.error(f"Could not update task status: {error}")

    with title_col:
        title_class = "completed-task" if item["is_done"] else "task-title"
        st.markdown(
            f'<div class="{title_class}">{escape(item["title"])}</div>',
            unsafe_allow_html=True,
        )

        if item.get("notes"):
            st.caption(item["notes"])

    with edit_col:
        if st.button("✏️", key=f"edit_{item_id}"):
            st.session_state["editing_item"] = item_id
            st.rerun()

    with delete_col:
        if st.button("🗑", key=f"delete_{item_id}"):
            st.session_state["delete_item"] = item_id
            st.rerun()

    if st.session_state.get("editing_item") == item_id:
        render_task_editor(user, item)

    if st.session_state.get("delete_item") == item_id:
        render_task_delete_confirmation(user, item_id)


def render_add_task_form(user, list_id):
    """Render the form for adding a task to a specific list."""
    with st.form(f"add_task_{list_id}", clear_on_submit=True):
        title_col, button_col = st.columns([4, 1])

        with title_col:
            title = st.text_input(
                "Task title",
                placeholder="What needs to get done?",
                label_visibility="collapsed",
            )
            notes = st.text_input(
                "Notes (optional)",
                placeholder="Add a description...",
                label_visibility="collapsed",
            )

        with button_col:
            submitted = st.form_submit_button(
                "＋ Add",
                use_container_width=True,
            )

    if not submitted:
        return

    if not title.strip():
        st.warning("Enter a task title first.")
        return

    try:
        add_item(user, list_id, title, notes)
        st.success("Task added successfully!")
        st.rerun()
    except Exception as error:
        st.error(f"Could not add task: {error}")


# ---------------------------------------------------------------------------
# LIST ACTIONS AND DISPLAY
# ---------------------------------------------------------------------------

def render_list_settings(user, todo_list):
    """Render rename and delete controls for a task list."""
    list_id = todo_list["id"]

    with st.popover("⚙️ List settings"):
        with st.form(f"rename_{list_id}"):
            new_title = st.text_input(
                "Rename list",
                value=todo_list["title"],
            )
            rename_clicked = st.form_submit_button("Save new name")

        if rename_clicked:
            if not new_title.strip():
                st.warning("List name cannot be empty.")
            else:
                try:
                    rename_list(user, list_id, new_title)
                    st.success("List renamed successfully!")
                    st.rerun()
                except Exception as error:
                    st.error(f"Could not rename list: {error}")

        confirmed = st.checkbox(
            "I understand that deleting this list removes its tasks.",
            key=f"confirm_list_{list_id}",
        )

        if st.button(
            "Delete this list",
            key=f"delete_list_{list_id}",
            disabled=not confirmed,
            type="secondary",
        ):
            try:
                delete_list(user, list_id)
                st.success("List deleted successfully!")
                st.rerun()
            except Exception as error:
                st.error(f"Could not delete list: {error}")


def render_list(user, todo_list, items):
    """Render a list, its progress, tasks, and list controls."""
    list_id = todo_list["id"]

    total = len(items)
    completed = sum(item["is_done"] for item in items)
    pending = total - completed
    percentage = round(completed / total * 100) if total else 0

    with st.expander(
        f"📋  {escape(todo_list['title'])}  ·  {completed}/{total} completed",
        expanded=True,
    ):
        summary_col, progress_col = st.columns(2)

        summary_col.caption(f"{pending} tasks remaining")
        progress_col.caption(f"{percentage}% complete")
        st.progress(percentage / 100)
        st.divider()

        render_add_task_form(user, list_id)
        st.divider()

        if not items:
            st.caption("No tasks in this list yet. Add your first task above.")
        else:
            for item in items:
                render_task(user, item)

        st.divider()
        render_list_settings(user, todo_list)


# ---------------------------------------------------------------------------
# DASHBOARD ENTRY POINT
# ---------------------------------------------------------------------------

def render_todo_dashboard(user: dict):
    """Render the complete dashboard for the authenticated user."""
    render_styles()
    render_header(user)
    st.divider()

    try:
        lists = get_user_lists(user)

        items_by_list = {
            todo_list["id"]: get_list_items(user, todo_list["id"])
            for todo_list in lists
        }

    except Exception as error:
        st.error(f"Unable to load your workspace: {error}")
        return

    render_statistics(items_by_list)

    st.write("")
    render_create_list(user)

    st.markdown(
        '<div class="section-title">Your Lists</div>',
        unsafe_allow_html=True,
    )
    st.markdown(
        '<div class="section-subtitle">'
        "Manage your tasks and keep everything organised."
        "</div>",
        unsafe_allow_html=True,
    )

    if not lists:
        render_empty_state()
        return

    for todo_list in lists:
        render_list(
            user,
            todo_list,
            items_by_list[todo_list["id"]],
        )