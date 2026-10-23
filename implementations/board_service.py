from pathlib import Path
from project_board_base import ProjectBoardBase
from implementations.storage import load, save, next_id, OUT_DIR
from implementations.common import parse_request, dump, required, bounded_text, now, find_by_id


class ProjectBoardService(ProjectBoardBase):
    def create_board(self, request: str):
        data = parse_request(request)
        name = bounded_text(data, "name", 64)
        description = bounded_text(data, "description", 128)
        team_id = required(data, "team_id")
        find_by_id(load("teams"), team_id, "Team")
        boards = load("boards")
        if any(b["team_id"] == team_id and b["name"].casefold() == name.casefold() for b in boards):
            raise ValueError("Board name must be unique within a team")
        created = data.get("creation_time") or now()
        if not isinstance(created, str) or not created.strip():
            raise ValueError("'creation_time' must be a non-empty string")
        record = {"id": next_id("boards", boards), "name": name, "description": description,
                  "team_id": team_id, "status": "OPEN", "creation_time": created,
                  "end_time": None}
        boards.append(record)
        save("boards", boards)
        return dump({"id": record["id"]})

    def close_board(self, request: str) -> str:
        data = parse_request(request)
        board_id = required(data, "id")
        boards = load("boards")
        board = find_by_id(boards, board_id, "Board")
        if board["status"] == "CLOSED":
            raise ValueError("Board is already closed")
        tasks = [t for t in load("tasks") if t["board_id"] == board_id]
        incomplete = [t for t in tasks if t["status"] != "COMPLETE"]
        if incomplete:
            raise ValueError("Cannot close a board until all tasks are COMPLETE")
        board["status"] = "CLOSED"
        board["end_time"] = now()
        save("boards", boards)
        return dump({"success": True})

    def add_task(self, request: str) -> str:
        data = parse_request(request)
        board_id = required(data, "board_id")
        title = bounded_text(data, "title", 64)
        description = bounded_text(data, "description", 128)
        user_id = required(data, "user_id")
        board = find_by_id(load("boards"), board_id, "Board")
        if board["status"] != "OPEN":
            raise ValueError("Tasks can only be added to an OPEN board")
        find_by_id(load("users"), user_id, "Assigned user")
        teams = load("teams")
        team = find_by_id(teams, board["team_id"], "Team")
        if user_id not in team.get("users", []) and team.get("admin") != user_id:
            raise ValueError("Assigned user must belong to the board's team")
        tasks = load("tasks")
        if any(t["board_id"] == board_id and t["title"].casefold() == title.casefold() for t in tasks):
            raise ValueError("Task title must be unique within a board")
        created = data.get("creation_time") or now()
        if not isinstance(created, str) or not created.strip():
            raise ValueError("'creation_time' must be a non-empty string")
        record = {"id": next_id("tasks", tasks), "board_id": board_id, "title": title,
                  "description": description, "user_id": user_id, "status": "OPEN",
                  "creation_time": created}
        tasks.append(record)
        save("tasks", tasks)
        return dump({"id": record["id"]})

    def update_task_status(self, request: str):
        data = parse_request(request)
        task_id = required(data, "id")
        status = required(data, "status").upper()
        if status not in {"OPEN", "IN_PROGRESS", "COMPLETE"}:
            raise ValueError("Status must be OPEN, IN_PROGRESS, or COMPLETE")
        tasks = load("tasks")
        task = find_by_id(tasks, task_id, "Task")
        board = find_by_id(load("boards"), task["board_id"], "Board")
        if board["status"] != "OPEN":
            raise ValueError("Tasks on a closed board cannot be updated")
        task["status"] = status
        save("tasks", tasks)
        return dump({"success": True})

    def list_boards(self, request: str) -> str:
        data = parse_request(request)
        team_id = required(data, "id")
        find_by_id(load("teams"), team_id, "Team")
        return dump([{"id": b["id"], "name": b["name"]} for b in load("boards")
                     if b["team_id"] == team_id and b["status"] == "OPEN"])

    def export_board(self, request: str) -> str:
        data = parse_request(request)
        board_id = required(data, "id")
        board = find_by_id(load("boards"), board_id, "Board")
        team = find_by_id(load("teams"), board["team_id"], "Team")
        users = {u["id"]: u for u in load("users")}
        tasks = [t for t in load("tasks") if t["board_id"] == board_id]
        OUT_DIR.mkdir(parents=True, exist_ok=True)
        safe_id = "".join(c for c in board_id if c.isalnum() or c in "-_")
        filename = f"{safe_id}_export.txt"
        lines = [
            "=" * 68, f"PROJECT BOARD: {board['name']}", "=" * 68,
            f"Team        : {team['name']}", f"Description : {board['description']}",
            f"Status      : {board['status']}", f"Created     : {board['creation_time']}",
            f"Ended       : {board.get('end_time') or 'Not closed'}", "",
            f"TASKS ({len(tasks)})", "-" * 68
        ]
        if not tasks:
            lines.append("No tasks have been added to this board.")
        for index, task in enumerate(tasks, 1):
            user = users.get(task["user_id"], {})
            lines.extend([f"{index}. {task['title']}",
                          f"   Status      : {task['status']}",
                          f"   Assigned to : {user.get('display_name', user.get('name', 'Unknown'))}",
                          f"   Description : {task['description']}",
                          f"   Created     : {task['creation_time']}", ""])
        lines.append("=" * 68)
        (OUT_DIR / filename).write_text("\n".join(lines) + "\n", encoding="utf-8")
        return dump({"out_file": filename})
