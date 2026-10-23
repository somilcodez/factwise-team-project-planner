import json
from django.http import JsonResponse
from django.views.decorators.csrf import csrf_exempt
from implementations.user_service import UserService
from implementations.team_service import TeamService
from implementations.board_service import ProjectBoardService

USERS = UserService()
TEAMS = TeamService()
BOARDS = ProjectBoardService()

def api_root(request):
    return JsonResponse({
        "name": "Team Project Planner API",
        "resources": {
            "users": ["create", "list", "describe", "update", "get_teams"],
            "teams": ["create", "list", "describe", "update", "add_users", "remove_users", "list_users"],
            "boards": ["create", "close", "add_task", "update_task_status", "list", "export"]
        },
        "usage": "POST JSON to /api/<resource>/<action>/"
    })

@csrf_exempt
def dispatch(request, resource, action):
    if request.method not in ("GET", "POST", "PATCH", "DELETE"):
        return JsonResponse({"error": "Method not allowed"}, status=405)
    try:
        if request.method == "GET":
            payload = request.GET.dict()
        else:
            raw = request.body.decode("utf-8") or "{}"
            payload = json.loads(raw)
            if not isinstance(payload, dict):
                raise ValueError("Request body must be a JSON object")
        services = {
            "users": (USERS, {
                "create": "create_user", "list": "list_users", "describe": "describe_user",
                "update": "update_user", "get_teams": "get_user_teams"
            }),
            "teams": (TEAMS, {
                "create": "create_team", "list": "list_teams", "describe": "describe_team",
                "update": "update_team", "add_users": "add_users_to_team",
                "remove_users": "remove_users_from_team", "list_users": "list_team_users"
            }),
            "boards": (BOARDS, {
                "create": "create_board", "close": "close_board", "add_task": "add_task",
                "update_task_status": "update_task_status", "list": "list_boards", "export": "export_board"
            }),
        }
        if resource not in services or action not in services[resource][1]:
            return JsonResponse({"error": "Unknown resource or action"}, status=404)
        service, actions = services[resource]
        method_name = actions[action]
        method = getattr(service, method_name)
        if method_name in ("list_users", "list_teams"):
            result = method()
        else:
            result = method(json.dumps(payload))
        try:
            decoded = json.loads(result) if isinstance(result, str) else result
        except json.JSONDecodeError:
            decoded = result
        return JsonResponse(decoded, safe=not isinstance(decoded, list))
    except (ValueError, TypeError, json.JSONDecodeError) as exc:
        return JsonResponse({"error": str(exc)}, status=400)
    except Exception:
        return JsonResponse({"error": "Internal server error"}, status=500)
