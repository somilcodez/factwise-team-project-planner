from team_base import TeamBase
from implementations.storage import load, save, next_id
from implementations.common import parse_request, dump, required, bounded_text, now, find_by_id


class TeamService(TeamBase):
    def create_team(self, request: str) -> str:
        data = parse_request(request)
        name = bounded_text(data, "name", 64)
        description = bounded_text(data, "description", 128)
        admin = required(data, "admin")
        users = load("users")
        find_by_id(users, admin, "Administrator user")
        teams = load("teams")
        if any(t["name"].casefold() == name.casefold() for t in teams):
            raise ValueError("Team name must be unique")
        record = {"id": next_id("teams", teams), "name": name, "description": description,
                  "admin": admin, "users": [admin], "creation_time": now()}
        teams.append(record)
        save("teams", teams)
        return dump({"id": record["id"]})

    def list_teams(self) -> str:
        return dump([{k: t[k] for k in ("name", "description", "creation_time", "admin")} for t in load("teams")])

    def describe_team(self, request: str) -> str:
        data = parse_request(request)
        team = find_by_id(load("teams"), required(data, "id"), "Team")
        return dump({k: team[k] for k in ("name", "description", "creation_time", "admin")})

    def update_team(self, request: str) -> str:
        data = parse_request(request)
        team_id = required(data, "id")
        changes = data.get("team")
        if not isinstance(changes, dict):
            raise ValueError("'team' must be an object")
        teams = load("teams")
        team = find_by_id(teams, team_id, "Team")
        name = bounded_text(changes, "name", 64)
        description = bounded_text(changes, "description", 128)
        admin = required(changes, "admin")
        find_by_id(load("users"), admin, "Administrator user")
        if any(t["id"] != team_id and t["name"].casefold() == name.casefold() for t in teams):
            raise ValueError("Team name must be unique")
        team.update(name=name, description=description, admin=admin)
        if admin not in team["users"]:
            if len(team["users"]) >= 50:
                raise ValueError("A team cannot have more than 50 members")
            team["users"].append(admin)
        save("teams", teams)
        return dump({"success": True})

    def add_users_to_team(self, request: str):
        data = parse_request(request)
        team_id = required(data, "id")
        user_ids = data.get("users")
        if not isinstance(user_ids, list) or any(not isinstance(x, str) or not x for x in user_ids):
            raise ValueError("'users' must be a list of user IDs")
        if len(user_ids) > 50:
            raise ValueError("At most 50 users can be added in one request")
        if len(set(user_ids)) != len(user_ids):
            raise ValueError("Duplicate user IDs are not allowed")
        teams = load("teams")
        team = find_by_id(teams, team_id, "Team")
        all_users = load("users")
        for user_id in user_ids:
            find_by_id(all_users, user_id, "User")
        additions = [uid for uid in user_ids if uid not in team["users"]]
        if len(team["users"]) + len(additions) > 50:
            raise ValueError("A team cannot have more than 50 members")
        team["users"].extend(additions)
        save("teams", teams)
        return dump({"success": True})

    def remove_users_from_team(self, request: str):
        data = parse_request(request)
        team_id = required(data, "id")
        user_ids = data.get("users")
        if not isinstance(user_ids, list) or any(not isinstance(x, str) or not x for x in user_ids):
            raise ValueError("'users' must be a list of user IDs")
        if len(user_ids) > 50:
            raise ValueError("At most 50 users can be removed in one request")
        teams = load("teams")
        team = find_by_id(teams, team_id, "Team")
        all_users = load("users")
        for user_id in user_ids:
            find_by_id(all_users, user_id, "User")
        if team["admin"] in user_ids:
            raise ValueError("The team administrator cannot be removed; change the administrator first")
        team["users"] = [uid for uid in team["users"] if uid not in set(user_ids)]
        save("teams", teams)
        return dump({"success": True})

    def list_team_users(self, request: str):
        data = parse_request(request)
        team = find_by_id(load("teams"), required(data, "id"), "Team")
        users = load("users")
        result = []
        for user_id in team.get("users", []):
            user = next((u for u in users if u["id"] == user_id), None)
            if user:
                result.append({"id": user["id"], "name": user["name"], "display_name": user["display_name"]})
        return dump(result)
