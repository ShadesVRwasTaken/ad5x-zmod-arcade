import random
from typing import Any, Dict, List, Tuple
from app.games.base import BaseGame


class SnakeGame(BaseGame):
    game_id = "snake"
    title = "Snake"

    def __init__(self, width: int = 16, height: int = 12) -> None:
        self.width = width
        self.height = height
        self.reset()

    def reset(self) -> None:
        cx, cy = self.width // 2, self.height // 2
        self.snake: List[Tuple[int, int]] = [(cx, cy), (cx - 1, cy), (cx - 2, cy)]
        self.direction: Tuple[int, int] = (1, 0)
        self.score = 0
        self.game_over = False
        self.food = self._spawn_food()

    def _spawn_food(self) -> Tuple[int, int]:
        free = [
            (x, y)
            for x in range(self.width)
            for y in range(self.height)
            if (x, y) not in self.snake
        ]
        return random.choice(free) if free else (0, 0)

    def step(self, action: str) -> Dict[str, Any]:
        dirs = {
            "up": (0, -1),
            "down": (0, 1),
            "left": (-1, 0),
            "right": (1, 0),
        }
        if action == "restart":
            self.reset()
        elif action in dirs:
            dx, dy = dirs[action]
            if (dx + self.direction[0], dy + self.direction[1]) != (0, 0):
                self.direction = (dx, dy)

        if not self.game_over and action != "restart":
            hx, hy = self.snake[0]
            nx, ny = hx + self.direction[0], hy + self.direction[1]
            if nx < 0 or nx >= self.width or ny < 0 or ny >= self.height or (nx, ny) in self.snake:
                self.game_over = True
            else:
                self.snake.insert(0, (nx, ny))
                if (nx, ny) == self.food:
                    self.score += 10
                    self.food = self._spawn_food()
                else:
                    self.snake.pop()

        return {
            "game": self.game_id,
            "title": self.title,
            "width": self.width,
            "height": self.height,
            "snake": self.snake,
            "food": self.food,
            "score": self.score,
            "game_over": self.game_over,
        }
