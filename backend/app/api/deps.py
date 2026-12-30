"""Shared helpers for routes."""

from fastapi import Header

def get_current_user(x_demo_user: str | None = Header(default=None)) -> str:
    """STAND-IN for real login. Returns the user's id. Replace with token checking later."""
    user_id = (x_demo_user or "").strip()
    return user_id if user_id else "demo"
