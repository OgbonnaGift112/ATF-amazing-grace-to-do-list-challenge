from typing import Dict, List
from auth import get_supabase

def _authed_client(access_token: str):
    sb = get_supabase()
    sb.postgrest.auth(access_token)
    return sb

def get_user_lists(user: dict) -> List[Dict]:
    sb = _authed_client(user["access_token"])
    res = sb.table("todo_lists").select("*").eq("user_id", user["id"]).order("created_at").execute()
    return res.data or []

def create_list(user: dict, title: str) -> Dict:
    sb = _authed_client(user["access_token"])
    res = sb.table("todo_lists").insert({"user_id": user["id"], "title": title.strip()}).execute()
    return res.data[0]

def rename_list(user: dict, list_id: str, new_title: str) -> None:
    sb = _authed_client(user["access_token"])
    sb.table("todo_lists").update({"title": new_title.strip()}).eq("id", list_id).eq("user_id", user["id"]).execute()

def delete_list(user: dict, list_id: str) -> None:
    sb = _authed_client(user["access_token"])
    sb.table("todo_lists").delete().eq("id", list_id).eq("user_id", user["id"]).execute()

def get_list_items(user: dict, list_id: str) -> List[Dict]:
    sb = _authed_client(user["access_token"])
    res = sb.table("todo_items").select("*").eq("list_id", list_id).eq("user_id", user["id"]).order("created_at").execute()
    return res.data or []

def add_item(user: dict, list_id: str, title: str, notes: str = "") -> Dict:
    sb = _authed_client(user["access_token"])
    res = sb.table("todo_items").insert({
        "user_id": user["id"],
        "list_id": list_id,
        "title": title.strip(),
        "notes": notes.strip(),
        "is_done": False,
    }).execute()
    return res.data[0]

def update_item(user: dict, item_id: str, title: str, notes: str) -> None:
    sb = _authed_client(user["access_token"])
    sb.table("todo_items").update({"title": title.strip(), "notes": notes.strip()}).eq("id", item_id).eq("user_id", user["id"]).execute()

def toggle_item_done(user: dict, item_id: str, is_done: bool) -> None:
    sb = _authed_client(user["access_token"])
    sb.table("todo_items").update({"is_done": is_done}).eq("id", item_id).eq("user_id", user["id"]).execute()

def delete_item(user: dict, item_id: str) -> None:
    sb = _authed_client(user["access_token"])
    sb.table("todo_items").delete().eq("id", item_id).eq("user_id", user["id"]).execute()
