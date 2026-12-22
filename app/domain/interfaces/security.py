from abc import ABC, abstractmethod


class PasswordHasher(ABC):
    dummy_hash: str  # для одинакового времени ответа при неизвестном логине

    @abstractmethod
    def hash(self, password: str) -> str: ...

    @abstractmethod
    def verify(self, password: str, stored: str) -> bool: ...
