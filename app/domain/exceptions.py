class InvalidInput(ValueError):
    """Некорректные данные (HTTP 422)."""


class NotFound(LookupError):
    """Объект не найден или принадлежит другому пользователю (HTTP 404)."""


class UserAlreadyExists(Exception):
    """Логин занят (HTTP 409)."""


class InvalidCredentials(Exception):
    """Неверный логин, пароль или токен (HTTP 401)."""
