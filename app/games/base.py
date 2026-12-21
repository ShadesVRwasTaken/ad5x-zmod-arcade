from abc import ABC, abstractmethod
from typing import Any, Dict


class BaseGame(ABC):
    game_id: str = "base"
    title: str = "Base Game"

    @abstractmethod
    def reset(self) -> None:
        raise NotImplementedError

    @abstractmethod
    def step(self, action: str) -> Dict[str, Any]:
        raise NotImplementedError
