import streamlit as st
from database import (
    get_user_lists, create_list, rename_list, delete_list,
    get_list_items, add_item, update_item, toggle_item_done, delete_item,
)

def render_todo_dashboard(user: dict):
    """Responsive multi-list To-Do workspace (Ikenna Davidson — UI Lead)."""
    st.info(f"Signed in as **{user['email']}** — Ikenna will polish the list cards, rename/delete confirmation, and item editor here.")
    # Starter working preview so the app runs immediately:
    with st.form("new_list_form", clear_on_submit=True):
        cols = st.columns([4, 1])
        list_name = cols[0].text_input("New To-Do List Name", placeholder="e.g., ATF Stage 4 Checklist")
        if cols[1].form_submit_button("Create List", use_container_width=True) and list_name.strip():
            create_list(user, list_name)
            st.rerun()

    lists = get_user_lists(user)
    if not lists:
        st.caption("No lists yet. Create your first list above!")
        return

    for lst in lists:
        items = get_list_items(user, lst["id"])
        open_count = sum(1 for i in items if not i["is_done"])
        with st.expander(f"📋 {lst['title']} — ({open_count} open / {len(items)} total)", expanded=True):
            # Add task form
            with st.form(f"add_item_{lst['id']}", clear_on_submit=True):
                c1, c2, c3 = st.columns([3, 3, 1])
                t_title = c1.text_input("Task title", key=f"t_{lst['id']}")
                t_notes = c2.text_input("Notes (optional)", key=f"n_{lst['id']}")
                if c3.form_submit_button("Add") and t_title.strip():
                    add_item(user, lst["id"], t_title, t_notes)
                    st.rerun()

            # Render items
            for item in items:
                ic1, ic2, ic3 = st.columns([0.6, 5, 0.8])
                checked = ic1.checkbox("Done", value=item["is_done"], key=f"chk_{item['id']}", label_visibility="collapsed")
                if checked != item["is_done"]:
                    toggle_item_done(user, item["id"], checked)
                    st.rerun()
                label = f"~~{item['title']}~~" if item["is_done"] else f"**{item['title']}**"
                if item.get("notes"):
                    label += f" — _{item['notes']}_"
                ic2.markdown(label)
                if ic3.button("🗑️", key=f"del_{item['id']}"):
                    delete_item(user, item["id"])
                    st.rerun()

            # Delete list with explicit confirmation
            st.divider()
            confirm_del = st.checkbox(f"Confirm delete '{lst['title']}'", key=f"conf_{lst['id']}")
            if st.button("Delete List", key=f"dellst_{lst['id']}", disabled=not confirm_del):
                delete_list(user, lst["id"])
                st.rerun()
