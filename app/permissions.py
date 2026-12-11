"""Единственное место, где описаны правила доступа."""
PUBLIC_TAG = "public"
ROLES = ("admin", "editor", "reader")


def can_read(user: dict | None, tags: list[str]) -> bool:
    if user is None:
        return False
    if user["role"] in ("admin", "editor"):
        return True
    return PUBLIC_TAG in tags  # reader


def can_write(user: dict | None) -> bool:
    return user is not None and user["role"] in ("admin", "editor")


def can_export(user: dict | None) -> bool:
    return is_admin(user)


def is_admin(user: dict | None) -> bool:
    return user is not None and user["role"] == "admin"
