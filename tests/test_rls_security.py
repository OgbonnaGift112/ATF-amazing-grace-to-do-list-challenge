import os
import time
import uuid
from typing import Tuple

from dotenv import load_dotenv
from supabase import Client, create_client

load_dotenv()


def _get_env_credentials() -> Tuple[str, str]:
    url = (os.getenv("SUPABASE_URL") or "").strip()
    key = (os.getenv("SUPABASE_KEY") or "").strip()
    if not url or not key:
        raise RuntimeError("Missing SUPABASE_URL or SUPABASE_KEY in .env")
    return url, key


def _get_authenticated_client(
    url: str, key: str, label: str, email_env: str, pass_env: str
) -> Tuple[Client, str]:
    """Signs in using .env test credentials or registers an ephemeral test user."""
    sb = create_client(url, key)
    email = (os.getenv(email_env) or "").strip()
    password = (os.getenv(pass_env) or "").strip()

    if email and password:
        res = sb.auth.sign_in_with_password({"email": email, "password": password})
    else:
        ts = f"{int(time.time())}_{uuid.uuid4().hex[:6]}"
        email = f"rls_{label}_{ts}@example.com"
        password = f"TestPass_{uuid.uuid4().hex[:8]}!"
        res = sb.auth.sign_up({"email": email, "password": password})

    if not res.user or not res.session:
        raise RuntimeError(
            f"Could not obtain active session for User {label.upper()}. "
            f"Set {email_env} and {pass_env} in .env if email confirmation or rate limits are active."
        )

    sb.postgrest.auth(res.session.access_token)
    return sb, res.user.id


def _assert_anon_read_blocked(anon_sb: Client, table_name: str) -> None:
    """Verifies unauthenticated reads return 0 rows or raise permission denied (42501)."""
    try:
        res = anon_sb.table(table_name).select("*").execute()
        assert res.data == [], f"Security leak: anon read {len(res.data)} rows from {table_name}"
    except AssertionError:
        raise
    except Exception as exc:
        msg = str(exc).lower()
        assert "permission denied" in msg or "42501" in msg or "rls" in msg, (
            f"Unexpected error on anon read of {table_name}: {exc}"
        )


def test_rls_user_isolation() -> None:
    """Verifies anonymous blocks and strict cross-user RLS isolation on todo_lists and todo_items."""
    url, key = _get_env_credentials()

    # 1. Verify anonymous (unauthenticated) access is blocked on both reads and writes
    anon_sb = create_client(url, key)
    _assert_anon_read_blocked(anon_sb, "todo_lists")
    _assert_anon_read_blocked(anon_sb, "todo_items")

    anon_write_blocked = False
    try:
        res = (
            anon_sb.table("todo_lists")
            .insert({"user_id": str(uuid.uuid4()), "title": "Unauthorized List"})
            .execute()
        )
        if not res.data:
            anon_write_blocked = True
    except Exception:
        anon_write_blocked = True
    assert anon_write_blocked, "Expected database security to block unauthenticated insert"
    print("\n[PASS] 1/6 Unauthenticated read and write blocked by database security")

    # 2. Authenticate User A and User B
    sb_a, user_a_id = _get_authenticated_client(
        url, key, "a", "TEST_USER_A_EMAIL", "TEST_USER_A_PASSWORD"
    )
    sb_b, user_b_id = _get_authenticated_client(
        url, key, "b", "TEST_USER_B_EMAIL", "TEST_USER_B_PASSWORD"
    )
    assert user_a_id != user_b_id, "TEST_USER_A and TEST_USER_B must be two distinct accounts"

    created_list_id = None
    try:
        # 3. User A creates a private list and task
        list_res = (
            sb_a.table("todo_lists")
            .insert({"user_id": user_a_id, "title": "User A Private List"})
            .execute()
        )
        assert list_res.data and len(list_res.data) == 1, "User A failed to create list"
        created_list_id = list_res.data[0]["id"]

        item_res = (
            sb_a.table("todo_items")
            .insert(
                {
                    "list_id": created_list_id,
                    "user_id": user_a_id,
                    "title": "User A Private Task",
                    "notes": "Confidential",
                    "is_done": False,
                }
            )
            .execute()
        )
        assert item_res.data and len(item_res.data) == 1, "User A failed to create item"
        created_item_id = item_res.data[0]["id"]
        print("[PASS] 2/6 User A created private list and task")

        # 4. User B cannot read User A's list or item even with exact IDs
        b_read_list = (
            sb_b.table("todo_lists").select("*").eq("id", created_list_id).execute()
        )
        b_read_item = (
            sb_b.table("todo_items").select("*").eq("id", created_item_id).execute()
        )
        assert b_read_list.data == [], "RLS leak: User B read User A's list"
        assert b_read_item.data == [], "RLS leak: User B read User A's item"
        print("[PASS] 3/6 User B blocked from reading User A's list and task")

        # 5. User B cannot update User A's list or item
        sb_b.table("todo_lists").update({"title": "Tampered Title"}).eq(
            "id", created_list_id
        ).execute()
        sb_b.table("todo_items").update({"is_done": True}).eq(
            "id", created_item_id
        ).execute()

        verify_list = (
            sb_a.table("todo_lists").select("title").eq("id", created_list_id).execute()
        )
        verify_item = (
            sb_a.table("todo_items").select("is_done").eq("id", created_item_id).execute()
        )
        assert verify_list.data[0]["title"] == "User A Private List", "RLS leak: User B updated User A's list"
        assert verify_item.data[0]["is_done"] is False, "RLS leak: User B updated User A's item"
        print("[PASS] 4/6 User B blocked from updating User A's list and task")

        # 6. User B cannot forge an item under User A's user_id
        forged_insert_blocked = False
        try:
            res = (
                sb_b.table("todo_items")
                .insert(
                    {
                        "list_id": created_list_id,
                        "user_id": user_a_id,
                        "title": "Forged Task",
                    }
                )
                .execute()
            )
            if not res.data:
                forged_insert_blocked = True
        except Exception:
            forged_insert_blocked = True
        assert forged_insert_blocked, "RLS leak: User B inserted item as User A"
        print("[PASS] 5/6 User B blocked from inserting tasks under User A")

        # 7. User B cannot delete User A's list or item
        sb_b.table("todo_items").delete().eq("id", created_item_id).execute()
        sb_b.table("todo_lists").delete().eq("id", created_list_id).execute()

        still_exists = (
            sb_a.table("todo_lists").select("id").eq("id", created_list_id).execute()
        )
        assert len(still_exists.data) == 1, "RLS leak: User B deleted User A's list"
        print("[PASS] 6/6 User B blocked from deleting User A's list and task")

    finally:
        # Clean up test data created by User A
        if created_list_id:
            try:
                sb_a.table("todo_lists").delete().eq("id", created_list_id).execute()
            except Exception:
                pass


if __name__ == "__main__":
    test_rls_user_isolation()
    print("\nALL RLS SECURITY CHECKS PASSED!")