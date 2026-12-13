from typing import Any, Dict, List, Optional
from supabase import Client
from auth import get_supabase


def _require_user(user: Optional[Dict[str, Any]]) -> Dict[str, str]:
    """Validates that a signed-in user session with id and access_token is present."""
    if not user or not isinstance(user, dict):
        raise PermissionError("You must be logged in to access your lists.")
    user_id = str(user.get("id", "")).strip()
    access_token = str(user.get("access_token", "")).strip()
    if not user_id or not access_token:
        raise PermissionError("Invalid or expired session. Please log in again.")
    return {"id": user_id, "access_token": access_token}


def _authed_client(access_token: str) -> Client:
    """Returns a Supabase client authenticated with the signed-in user's JWT."""
    sb = get_supabase()
    sb.postgrest.auth(access_token)
    return sb


def _verify_list_owner(sb: Client, user_id: str, list_id: str) -> None:
    """Ensures the target list exists and belongs to the signed-in user."""
    clean_list_id = str(list_id or "").strip()
    if not clean_list_id:
        raise ValueError("A valid list ID is required.")
    res = (
        sb.table("todo_lists")
        .select("id")
        .eq("id", clean_list_id)
        .eq("user_id", user_id)
        .execute()
    )
    if not res.data:
        raise PermissionError("List not found or you do not have permission to access it.")


def get_user_lists(user: Dict[str, Any]) -> List[Dict[str, Any]]:
    """Fetches all to-do lists owned by the signed-in user."""
    session = _require_user(user)
    sb = _authed_client(session["access_token"])
    res = (
        sb.table("todo_lists")
        .select("*")
        .eq("user_id", session["id"])
        .order("created_at")
        .execute()
    )
    return res.data or []


def create_list(user: Dict[str, Any], title: str) -> Dict[str, Any]:
    """Creates a new named to-do list scoped to the signed-in user."""
    session = _require_user(user)
    clean_title = (title or "").strip()
    if not clean_title:
        raise ValueError("List name cannot be empty.")

    sb = _authed_client(session["access_token"])
    res = (
        sb.table("todo_lists")
        .insert({"user_id": session["id"], "title": clean_title})
        .execute()
    )
    if not res.data:
        raise RuntimeError("Failed to create list.")
    return res.data[0]


def rename_list(user: Dict[str, Any], list_id: str, new_title: str) -> None:
    """Renames a list only if it belongs to the signed-in user."""
    session = _require_user(user)
    clean_title = (new_title or "").strip()
    if not clean_title:
        raise ValueError("New list name cannot be empty.")

    sb = _authed_client(session["access_token"])
    _verify_list_owner(sb, session["id"], list_id)
    (
        sb.table("todo_lists")
        .update({"title": clean_title})
        .eq("id", list_id)
        .eq("user_id", session["id"])
        .execute()
    )


def delete_list(user: Dict[str, Any], list_id: str) -> None:
    """Deletes a user's list and its child items safely."""
    session = _require_user(user)
    sb = _authed_client(session["access_token"])
    _verify_list_owner(sb, session["id"], list_id)

    # Delete child items first in case ON DELETE CASCADE is not set in Postgres
    (
        sb.table("todo_items")
        .delete()
        .eq("list_id", list_id)
        .eq("user_id", session["id"])
        .execute()
    )
    (
        sb.table("todo_lists")
        .delete()
        .eq("id", list_id)
        .eq("user_id", session["id"])
        .execute()
    )


def get_list_items(user: Dict[str, Any], list_id: str) -> List[Dict[str, Any]]:
    """Fetches all items in a list owned by the signed-in user."""
    session = _require_user(user)
    sb = _authed_client(session["access_token"])
    _verify_list_owner(sb, session["id"], list_id)

    res = (
        sb.table("todo_items")
        .select("*")
        .eq("list_id", list_id)
        .eq("user_id", session["id"])
        .order("created_at")
        .execute()
    )
    return res.data or []


def get_open_item_count(user: Dict[str, Any], list_id: str) -> int:
    """Returns the count of open (not done) items in a user's list."""
    items = get_list_items(user, list_id)
    return sum(1 for item in items if not item.get("is_done", False))


def add_item(
    user: Dict[str, Any], list_id: str, title: str, notes: str = ""
) -> Dict[str, Any]:
    """Adds a new to-do item to a list owned by the signed-in user."""
    session = _require_user(user)
    clean_title = (title or "").strip()
    if not clean_title:
        raise ValueError("Task title cannot be empty.")

    sb = _authed_client(session["access_token"])
    _verify_list_owner(sb, session["id"], list_id)

    res = (
        sb.table("todo_items")
        .insert(
            {
                "user_id": session["id"],
                "list_id": list_id,
                "title": clean_title,
                "notes": (notes or "").strip(),
                "is_done": False,
            }
        )
        .execute()
    )
    if not res.data:
        raise RuntimeError("Failed to add task.")
    return res.data[0]


def update_item(
    user: Dict[str, Any], item_id: str, title: str, notes: str = ""
) -> None:
    """Updates an item's title and notes only if owned by the signed-in user."""
    session = _require_user(user)
    clean_title = (title or "").strip()
    if not clean_title:
        raise ValueError("Task title cannot be empty.")

    sb = _authed_client(session["access_token"])
    (
        sb.table("todo_items")
        .update({"title": clean_title, "notes": (notes or "").strip()})
        .eq("id", item_id)
        .eq("user_id", session["id"])
        .execute()
    )


def toggle_item_done(user: Dict[str, Any], item_id: str, is_done: bool) -> None:
    """Toggles completion status on a task owned by the signed-in user."""
    session = _require_user(user)
    sb = _authed_client(session["access_token"])
    (
        sb.table("todo_items")
        .update({"is_done": bool(is_done)})
        .eq("id", item_id)
        .eq("user_id", session["id"])
        .execute()
    )


def delete_item(user: Dict[str, Any], item_id: str) -> None:
    """Deletes a task only if owned by the signed-in user."""
    session = _require_user(user)
    sb = _authed_client(session["access_token"])
    (
        sb.table("todo_items")
        .delete()
        .eq("id", item_id)
        .eq("user_id", session["id"])
        .execute()
    )