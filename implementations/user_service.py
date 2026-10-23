from user_base import UserBase
from implementations.storage import load, save, next_id
from implementations.common import parse_request, dump, required, bounded_text, now, find_by_id


class UserService(UserBase):
    def create_user(self, request: str) -> str:
        data = parse_request(request)
        name = bounded_text(data, "name", 64)
        display_name = bounded_text(data, "display_name", 64)
        users = load("users")
        if any(u["name"].casefold() == name.casefold() for u in users):
            raise ValueError("User name must be unique")
        record = {"id": next_id("users", users), "name": name,
                  "display_name": display_name, "creation_time": now()}
        users.append(record)
        save("users", users)
        return dump({"id": record["id"]})

    def list_users(self) -> str:
        return dump([{k: u[k] for k in ("name", "display_name", "creation_time")} for u in load("users")])

    def describe_user(self, request: str) -> str:
        data = parse_request(request)
        user = find_by_id(load("users"), required(data, "id"), "User")
        return dump({"name": user["name"], "description": user.get("description", user["display_name"]), "creation_time": user["creation_time"]})

    def update_user(self, request: str) -> str:
        data = parse_request(request)
        user_id = required(data, "id")
        changes = data.get("user")
        if not isinstance(changes, dict):
            raise ValueError("'user' must be an object")
        if "name" in changes:
            raise ValueError("User name cannot be updated")
        display_name = bounded_text(changes, "display_name", 128)
        users = load("users")
        user = find_by_id(users, user_id, "User")
        user["display_name"] = display_name
        save("users", users)
        return dump({"success": True})

    def get_user_teams(self, request: str) -> str:
        data = parse_request(request)
        user_id = required(data, "id")
        find_by_id(load("users"), user_id, "User")
        teams = [t for t in load("teams") if user_id in t.get("users", []) or t.get("admin") == user_id]
        return dump([{k: t[k] for k in ("name", "description", "creation_time")} for t in teams])
