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
    """Apply responsive layout styles that automatically adapt to Light, Dark, and System themes."""
    st.markdown(
        """
        <style>
        /* ---------- LAYOUT & SPACING ---------- */
        .main .block-container {
            max-width: 1140px;
            padding: 1.5rem 2rem 3.5rem;
        }
        h1, h2, h3 {
            color: var(--text-color);
            font-weight: 700;
            letter-spacing: -0.4px;
        }

        /* ---------- COMPACT HERO BAR ---------- */
        .hero-card {
            background: var(--secondary-background-color);
            border: 1px solid color-mix(in srgb, var(--text-color) 14%, transparent);
            border-radius: 14px;
            padding: 18px 22px;
            margin-bottom: 18px;
        }
        .brand-pill {
            display: inline-block;
            background: color-mix(in srgb, var(--primary-color) 15%, transparent);
            color: var(--primary-color);
            border: 1px solid color-mix(in srgb, var(--primary-color) 35%, transparent);
            font-size: 11px;
            font-weight: 700;
            letter-spacing: 1.1px;
            text-transform: uppercase;
            padding: 3px 10px;
            border-radius: 999px;
            margin-bottom: 6px;
        }
        .dashboard-title {
            margin: 0;
            color: var(--text-color);
            font-size: 26px;
            font-weight: 800;
            letter-spacing: -0.6px;
        }
        .dashboard-subtitle {
            margin-top: 3px;
            color: color-mix(in srgb, var(--text-color) 72%, transparent);
            font-size: 13.5px;
        }

        /* ---------- METRICS ---------- */
        [data-testid="stMetric"] {
            padding: 16px 20px;
            background: var(--secondary-background-color);
            border: 1px solid color-mix(in srgb, var(--text-color) 14%, transparent);
            border-radius: 12px;
        }
        [data-testid="stMetricLabel"] {
            font-size: 13px;
            font-weight: 600;
        }
        [data-testid="stMetricValue"] {
            font-size: 28px;
            font-weight: 800;
        }

        /* ---------- LIST PANELS ---------- */
        [data-testid="stExpander"] {
            margin-bottom: 14px;
            background: var(--secondary-background-color);
            border: 1px solid color-mix(in srgb, var(--text-color) 14%, transparent);
            border-radius: 12px;
        }
        [data-testid="stExpander"] summary {
            font-weight: 650;
        }
        [data-testid="stCheckbox"] { padding-top: 5px; }

        /* ---------- SECTION & TASK TEXT ---------- */
        .section-title {
            margin-top: 12px;
            margin-bottom: 2px;
            color: var(--text-color);
            font-size: 19px;
            font-weight: 750;
        }
        .section-subtitle {
            margin-bottom: 14px;
            color: color-mix(in srgb, var(--text-color) 68%, transparent);
            font-size: 13px;
        }
        .task-title {
            padding-top: 7px;
            color: var(--text-color);
            font-size: 14.5px;
            font-weight: 600;
        }
        .completed-task {
            padding-top: 7px;
            color: color-mix(in srgb, var(--text-color) 45%, transparent);
            text-decoration: line-through;
        }
        .empty-state {
            padding: 36px 20px;
            background: var(--secondary-background-color);
            border: 1px dashed color-mix(in srgb, var(--text-color) 28%, transparent);
            border-radius: 14px;
            text-align: center;
        }
        .empty-state h3 {
            margin-bottom: 6px;
            color: var(--text-color);
            font-size: 18px;
        }
        .empty-state p {
            margin-bottom: 0;
            color: color-mix(in srgb, var(--text-color) 70%, transparent);
            font-size: 13.5px;
        }
        .progress-label {
            margin-top: 8px;
            margin-bottom: 5px;
            color: color-mix(in srgb, var(--text-color) 75%, transparent);
            font-size: 12.5px;
            font-weight: 600;
        }

        /* ---------- RESPONSIVE ---------- */
        @media (max-width: 768px) {
            .main .block-container { padding: 1rem 1rem 2.5rem; }
            .dashboard-title { font-size: 22px; }
            [data-testid="stMetric"] { padding: 12px 14px; }
            [data-testid="stMetricValue"] { font-size: 22px; }
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


def render_header(user):
    """Render a compact, unified dark-mode header with user info and Log Out."""
    from auth import logout_user

    email = escape(user.get("email", "there"))
    title_col, action_col = st.columns([5, 1.2], vertical_alignment="center")

    with title_col:
        st.markdown(
            f"""
            <div class="hero-card">
                <span class="brand-pill">✅ Team Amazing Grace • Stage 4</span>
                <div class="dashboard-title">My Workspace</div>
                <div class="dashboard-subtitle">Signed in as <strong>{email}</strong> — manage your lists and daily tasks.</div>
            </div>
            """,
            unsafe_allow_html=True,
        )

    with action_col:
        if st.button("Log Out", use_container_width=True):
            logout_user()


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

    if cancel_clicked:
        st.session_state.pop("editing_item", None)
        st.rerun()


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

# ---------------------------------------------------------------------------
# DASHBOARD ENTRY POINT
# ---------------------------------------------------------------------------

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
    all_items = [item for items in items_by_list.values() for item in items]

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


def render_todo_dashboard(user: dict):
    """Render the complete dashboard for the authenticated user."""
    render_styles()
    render_header(user)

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