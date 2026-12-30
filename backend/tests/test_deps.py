# tests/test_deps.py (new file)
from app.api.deps import get_current_user


def test_get_current_user_defaults_to_demo():
    assert get_current_user(None) == "demo"
    assert get_current_user("   ") == "demo"


def test_get_current_user_trims_the_name():
    assert get_current_user("  alice ") == "alice"