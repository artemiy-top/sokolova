"""HTTP-клиент: окно общается с сервером только через него."""
import httpx


class ApiError(Exception):
    """Ошибка, понятная пользователю (текст можно показывать в окне)."""


class ApiClient:
    def __init__(self, base_url: str):
        self.http = httpx.Client(base_url=base_url, timeout=8, trust_env=False)
        self.login = ""

    def request(self, method: str, path: str, **kwargs):
        try:
            response = self.http.request(method, "/api/v1" + path, **kwargs)
        except httpx.HTTPError as exc:
            raise ApiError(
                f"Сервер недоступен ({type(exc).__name__}). Запустите: docker compose up -d"
            ) from exc
        if response.status_code >= 400:
            raise ApiError(self._message(response))
        return response.json() if response.content else None

    @staticmethod
    def _message(response: httpx.Response) -> str:
        try:
            detail = response.json()["detail"]
        except (ValueError, KeyError, TypeError):
            return f"Ошибка сервера ({response.status_code})"
        return detail if isinstance(detail, str) else "Проверьте введённые данные"

    def authorize(self, path: str, login: str, password: str) -> None:
        """Вход или регистрация; токен запоминается для всех запросов."""
        data = self.request("POST", path, json={"login": login, "password": password})
        self.http.headers["Authorization"] = "Bearer " + data["access_token"]
        self.login = login.strip().lower()
