"""Focused regression tests for the Team Project Planner service layer."""
import json
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from implementations import storage
from implementations.user_service import UserService
from implementations.team_service import TeamService
from implementations.board_service import ProjectBoardService
import implementations.board_service as board_module


class ServiceTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        root = Path(self.temp.name)
        self.db = root / "db"
        self.out = root / "out"
        self.patcher_db = patch.object(storage, "DB_DIR", self.db)
        self.patcher_out = patch.object(storage, "OUT_DIR", self.out)
        self.patcher_board_out = patch.object(board_module, "OUT_DIR", self.out)
        self.patcher_db.start(); self.patcher_out.start(); self.patcher_board_out.start()
        self.addCleanup(self.patcher_db.stop); self.addCleanup(self.patcher_out.stop); self.addCleanup(self.patcher_board_out.stop)
        self.addCleanup(self.temp.cleanup)
        self.users, self.teams, self.boards = UserService(), TeamService(), ProjectBoardService()

    def call(self, method, payload):
        result = method(json.dumps(payload))
        return json.loads(result) if isinstance(result, str) else result

    def test_complete_workflow_and_persistence(self):
        user = self.call(self.users.create_user, {"name": "somil", "display_name": "Somil"})["id"]
        team = self.call(self.teams.create_team, {"name": "Engineering", "description": "Build", "admin": user})["id"]
        board = self.call(self.boards.create_board, {"name": "Release", "description": "v1", "team_id": team})["id"]
        task = self.call(self.boards.add_task, {"board_id": board, "title": "Build API", "description": "API work", "user_id": user})["id"]
        self.assertEqual(self.call(self.boards.list_boards, {"id": team}), [{"id": board, "name": "Release"}])
        self.call(self.boards.update_task_status, {"id": task, "status": "COMPLETE"})
        self.call(self.boards.close_board, {"id": board})
        self.assertEqual(self.call(self.boards.list_boards, {"id": team}), [])
        exported = self.call(self.boards.export_board, {"id": board})["out_file"]
        self.assertTrue((self.out / exported).exists())
        self.assertIn("Build API", (self.out / exported).read_text(encoding="utf-8"))
        self.assertEqual(len(storage.load("users")), 1)

    def test_duplicate_user_and_team_names_rejected(self):
        user = self.call(self.users.create_user, {"name": "sam", "display_name": "Sam"})["id"]
        with self.assertRaises(ValueError):
            self.users.create_user(json.dumps({"name": "SAM", "display_name": "Another"}))
        self.call(self.teams.create_team, {"name": "Team", "description": "desc", "admin": user})
        with self.assertRaises(ValueError):
            self.teams.create_team(json.dumps({"name": "team", "description": "desc", "admin": user}))

    def test_cannot_close_board_with_incomplete_task(self):
        user = self.call(self.users.create_user, {"name": "sam", "display_name": "Sam"})["id"]
        team = self.call(self.teams.create_team, {"name": "Team", "description": "desc", "admin": user})["id"]
        board = self.call(self.boards.create_board, {"name": "Board", "description": "desc", "team_id": team})["id"]
        self.call(self.boards.add_task, {"board_id": board, "title": "Task", "description": "desc", "user_id": user})
        with self.assertRaises(ValueError):
            self.boards.close_board(json.dumps({"id": board}))

    def test_invalid_status_rejected(self):
        with self.assertRaises(ValueError):
            self.boards.update_task_status(json.dumps({"id": "task_1", "status": "DONE"}))


if __name__ == "__main__":
    unittest.main()
