import json
import time
import urllib.error
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any, Dict, List, Optional

BASE_URL = "https://www.codingame.com/api/v1"
DEFAULT_TOKEN_PATH = Path.home() / ".config" / "codingame" / "token"
_UNSET = object()


class CodinGameError(RuntimeError):
    """Error returned by the CodinGame REST API (RFC 9457 problem JSON)."""

    def __init__(self, status: int, problem: Dict[str, Any]):
        self.status = status
        self.problem = problem
        self.retry_after_seconds: Optional[int] = problem.get("retry_after_seconds")
        title = problem.get("title", "API Error")
        detail = problem.get("detail", "")
        hint = problem.get("hint", "")
        parts = [f"HTTP {status} {title}"]
        if detail:
            parts.append(detail)
        if hint:
            parts.append(f"Hint: {hint}")
        super().__init__(" | ".join(parts))


class CodinGameClient:
    """Zero-dependency client for the CodinGame REST API v1."""

    def __init__(
        self,
        token_path: Path = DEFAULT_TOKEN_PATH,
        base_url: str = BASE_URL,
    ):
        self.token_path = Path(token_path)
        self.base_url = base_url.rstrip("/")

    def _load_token(self) -> Optional[str]:
        if self.token_path.exists():
            token = self.token_path.read_text(encoding="utf-8").strip()
            return token or None
        return None

    def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        json_body: Optional[Dict[str, Any]] = None,
        form_body: Optional[Dict[str, str]] = None,
        require_auth: bool = True,
    ) -> Any:
        url = f"{self.base_url}{path}"
        if params:
            filtered = {k: v for k, v in params.items() if v is not None}
            if filtered:
                url = f"{url}?{urllib.parse.urlencode(filtered)}"

        headers: Dict[str, str] = {"Accept": "application/json"}
        token = self._load_token()
        if require_auth:
            if not token:
                raise RuntimeError(
                    f"No token found at {self.token_path}. Run OAuth device flow first."
                )
            headers["Authorization"] = f"Bearer {token}"
        elif token:
            headers["Authorization"] = f"Bearer {token}"

        data: Optional[bytes] = None
        if json_body is not None:
            headers["Content-Type"] = "application/json"
            data = json.dumps(json_body).encode("utf-8")
        elif form_body is not None:
            headers["Content-Type"] = "application/x-www-form-urlencoded"
            data = urllib.parse.urlencode(form_body).encode("utf-8")

        req = urllib.request.Request(url, data=data, headers=headers, method=method)
        try:
            with urllib.request.urlopen(req, timeout=60) as resp:
                raw = resp.read().decode("utf-8")
                if not raw:
                    return {}
                try:
                    return json.loads(raw)
                except json.JSONDecodeError:
                    return {"log": raw}
        except urllib.error.HTTPError as exc:
            raw = exc.read().decode("utf-8", errors="replace")
            try:
                problem = json.loads(raw)
            except json.JSONDecodeError:
                problem = {"title": exc.reason, "detail": raw}
            raise CodinGameError(exc.code, problem) from exc

    @staticmethod
    def _prefix(kind: str, game_id: str) -> str:
        if kind in ("puzzle", "puzzles"):
            return f"/puzzles/{game_id}"
        if kind in ("challenge", "challenges"):
            return f"/challenges/{game_id}"
        raise ValueError(f"Unknown game kind '{kind}'; expected 'puzzle' or 'challenge'.")

    # ------------------------------------------------------------------
    # Index & Documentation
    # ------------------------------------------------------------------

    def get_api_index(self) -> Dict[str, Any]:
        return self._request("GET", "/", require_auth=False)

    def get_problem_doc(self, slug: str) -> Dict[str, Any]:
        return self._request("GET", f"/problems/{slug}", require_auth=False)

    # ------------------------------------------------------------------
    # OAuth Device Flow
    # ------------------------------------------------------------------

    def start_device_flow(self, client_name: str = "CodinGame CLI") -> Dict[str, Any]:
        return self._request(
            "POST",
            "/auth/device",
            form_body={"client_name": client_name},
            require_auth=False,
        )

    def poll_device_token(self, device_code: str, interval: int = 5, expires_in: int = 900) -> Path:
        deadline = time.time() + expires_in
        wait_s = max(1, interval)
        while time.time() < deadline:
            time.sleep(wait_s)
            try:
                resp = self._request(
                    "POST",
                    "/auth/token",
                    form_body={
                        "grant_type": "urn:ietf:params:oauth:grant-type:device_code",
                        "device_code": device_code,
                    },
                    require_auth=False,
                )
                if "access_token" in resp:
                    self.token_path.parent.mkdir(parents=True, exist_ok=True)
                    self.token_path.write_text(resp["access_token"], encoding="utf-8")
                    return self.token_path
            except CodinGameError as err:
                err_type = str(err.problem.get("type", "")) + str(err.problem.get("error", ""))
                if "authorization_pending" in err_type:
                    continue
                if "slow_down" in err_type:
                    wait_s += 5
                    continue
                raise
        raise TimeoutError("Timed out waiting for device authorization.")

    # ------------------------------------------------------------------
    # Browse, Register & Inspect
    # ------------------------------------------------------------------

    def list_challenges(self) -> List[Dict[str, Any]]:
        return self._request("GET", "/challenges").get("challenges", [])

    def register_challenge(
        self,
        public_id: str,
        *,
        form_values: Optional[Dict[str, str]] = None,
        squad_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {}
        if form_values is not None:
            body["form_values"] = form_values
        if squad_id is not None:
            body["squad_id"] = squad_id
        return self._request("POST", f"/challenges/{public_id}/register", json_body=body)

    def list_puzzles(
        self,
        *,
        category: Optional[str] = None,
        search: Optional[str] = None,
        played: Optional[bool] = None,
        limit: int = 50,
        offset: int = 0,
    ) -> Dict[str, Any]:
        params: Dict[str, Any] = {
            "arcade": "false",
            "limit": limit,
            "offset": offset,
        }
        if category:
            params["category"] = category
        if search:
            params["search"] = search
        if played is not None:
            params["played"] = "true" if played else "false"
        return self._request("GET", "/puzzles", params=params, require_auth=False)

    def get_game(self, kind: str, game_id: str) -> Dict[str, Any]:
        return self._request("GET", self._prefix(kind, game_id))

    def get_puzzle_stats(self, pretty_id: str) -> Dict[str, Any]:
        return self._request("GET", f"/puzzles/{pretty_id}/stats", require_auth=False)

    def get_stub_generator(self, kind: str, game_id: str) -> Dict[str, Any]:
        return self._request("GET", f"{self._prefix(kind, game_id)}/stub-generator")

    def get_ide_code(
        self,
        kind: str,
        game_id: str,
        *,
        language: Optional[str] = None,
    ) -> Dict[str, Any]:
        return self._request(
            "GET",
            f"{self._prefix(kind, game_id)}/code",
            params={"language": language},
        )

    def get_opponents(self, kind: str, game_id: str) -> Dict[str, Any]:
        return self._request("GET", f"{self._prefix(kind, game_id)}/opponents")

    def get_limits(self, kind: str, game_id: str) -> Dict[str, Any]:
        param_key = "puzzle" if kind in ("puzzle", "puzzles") else "challenge"
        return self._request("GET", "/limits", params={param_key: game_id})

    # ------------------------------------------------------------------
    # Test Games, Submissions & Tracking
    # ------------------------------------------------------------------

    def run_test_game(
        self,
        kind: str,
        game_id: str,
        *,
        language: str,
        code_path: Path,
        opponents: Optional[List[str]] = None,
        testcase: Optional[int] = None,
        game_options: Optional[Dict[str, Any]] = None,
        replay_game_id: Optional[int] = None,
        show_in_ide: bool = False,
        overwrite_ide_code: bool = False,
        overwrite_ide_game_parameters: bool = False,
        log_format: str = "text",
        wait: int = 30,
    ) -> Dict[str, Any]:
        code = Path(code_path).read_text(encoding="utf-8")
        body: Dict[str, Any] = {"language": language, "code": code}
        if replay_game_id is not None:
            body["replay_game_id"] = replay_game_id
        elif testcase is not None:
            body["testcase"] = testcase
        else:
            body["opponents"] = opponents or ["default"]
        if game_options is not None:
            body["game_options"] = game_options
        if show_in_ide:
            body["show_in_ide"] = True
        if overwrite_ide_code:
            body["overwrite_ide_code"] = True
        if overwrite_ide_game_parameters:
            body["overwrite_ide_game_parameters"] = True

        resp = self._request(
            "POST",
            f"{self._prefix(kind, game_id)}/test-games",
            params={"wait": wait, "format": log_format},
            json_body=body,
        )
        while resp.get("status") in ("running", "queued") or (
            "status" not in resp and "test_game_id" in resp
        ):
            time.sleep(2)
            resp = self._request(
                "GET",
                f"/test-games/{resp['test_game_id']}",
                params={"wait": wait, "format": log_format},
            )
        return resp

    def submit(
        self,
        kind: str,
        game_id: str,
        *,
        language: str,
        code_path: Path,
    ) -> Dict[str, Any]:
        code = Path(code_path).read_text(encoding="utf-8")
        return self._request(
            "POST",
            f"{self._prefix(kind, game_id)}/submissions",
            json_body={"language": language, "code": code},
        )

    def list_submissions(self, kind: str, game_id: str) -> List[Dict[str, Any]]:
        return self._request(
            "GET", f"{self._prefix(kind, game_id)}/submissions"
        ).get("submissions", [])

    def get_submission(
        self, kind: str, game_id: str, submission_id: int
    ) -> Dict[str, Any]:
        return self._request(
            "GET", f"{self._prefix(kind, game_id)}/submissions/{submission_id}"
        )

    def get_progress(self, kind: str, game_id: str) -> Dict[str, Any]:
        return self._request("GET", f"{self._prefix(kind, game_id)}/progress")

    def get_battles(
        self,
        kind: str,
        game_id: str,
        *,
        submission: Optional[int] = None,
        before: Optional[int] = None,
        from_id: Optional[int] = None,
    ) -> Dict[str, Any]:
        return self._request(
            "GET",
            f"{self._prefix(kind, game_id)}/battles",
            params={"submission": submission, "before": before, "from": from_id},
        )

    def get_game_log(self, game_id: int, *, log_format: str = "text") -> Dict[str, Any]:
        return self._request("GET", f"/games/{game_id}", params={"format": log_format})

    def get_leaderboard(
        self,
        kind: str,
        game_id: str,
        *,
        around_me: bool = True,
    ) -> Dict[str, Any]:
        return self._request(
            "GET",
            f"{self._prefix(kind, game_id)}/leaderboard",
            params={"around_me": "true" if around_me else "false"},
        )

    # ------------------------------------------------------------------
    # Profile, Quests, Squads & Teams
    # ------------------------------------------------------------------

    def get_me(self) -> Dict[str, Any]:
        return self._request("GET", "/me")

    def set_nickname(self, nickname: str) -> Dict[str, Any]:
        return self._request("PUT", "/me/nickname", json_body={"nickname": nickname})

    def get_quests(self) -> Dict[str, Any]:
        return self._request("GET", "/me/quests")

    def list_squads(
        self, public_id: str, *, search: Optional[str] = None
    ) -> Dict[str, Any]:
        return self._request(
            "GET", f"/challenges/{public_id}/squads", params={"search": search}
        )

    def create_squad(self, public_id: str, name: str) -> Dict[str, Any]:
        return self._request(
            "POST", f"/challenges/{public_id}/squads", json_body={"name": name}
        )

    def join_squad(self, public_id: str, squad_id: int) -> Dict[str, Any]:
        return self._request("POST", f"/challenges/{public_id}/squads/{squad_id}/join")

    def get_teams(self, public_id: str) -> Dict[str, Any]:
        return self._request("GET", f"/challenges/{public_id}/teams")

    def update_teams(
        self,
        public_id: str,
        *,
        company: Any = _UNSET,
        school_id: Any = _UNSET,
    ) -> Dict[str, Any]:
        body: Dict[str, Any] = {}
        if company is not _UNSET:
            body["company"] = company
        if school_id is not _UNSET:
            body["school_id"] = school_id
        return self._request("PUT", f"/challenges/{public_id}/teams", json_body=body)

    def search_schools(self, search: str) -> List[Dict[str, Any]]:
        return self._request("GET", "/schools", params={"search": search}).get(
            "schools", []
        )
