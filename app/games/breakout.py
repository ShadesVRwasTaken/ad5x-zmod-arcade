from typing import Any, Dict, List, Tuple
from app.games.base import BaseGame


class BreakoutGame(BaseGame):
    game_id = "breakout"
    title = "Breakout"

    def __init__(self, width: int = 16, height: int = 12) -> None:
        self.width = width
        self.height = height
        self.reset()

    def reset(self) -> None:
        self.paddle_x = self.width // 2 - 2
        self.paddle_w = 4
        self.ball_x = float(self.width // 2)
        self.ball_y = float(self.height - 3)
        self.vx = 0.75
        self.vy = -0.75
        self.score = 0
        self.game_over = False
        self.bricks: List[Tuple[int, int]] = [
            (x, y) for y in range(1, 4) for x in range(1, self.width - 1)
        ]

    def step(self, action: str) -> Dict[str, Any]:
        if action == "restart":
            self.reset()
        elif action == "left":
            self.paddle_x = max(0, self.paddle_x - 2)
        elif action == "right":
            self.paddle_x = min(self.width - self.paddle_w, self.paddle_x + 2)

        if not self.game_over and action != "restart":
            nx = self.ball_x + self.vx
            ny = self.ball_y + self.vy

            if nx < 0 or nx >= self.width - 1:
                self.vx = -self.vx
                nx = max(0.0, min(float(self.width - 1), nx))
            if ny < 0:
                self.vy = -self.vy
                ny = 0.0

            brick_hit = (int(round(nx)), int(round(ny)))
            if brick_hit in self.bricks:
                self.bricks.remove(brick_hit)
                self.vy = -self.vy
                self.score += 25

            paddle_y = self.height - 1
            if ny >= paddle_y - 0.5 and self.vy > 0:
                if self.paddle_x <= int(round(nx)) < self.paddle_x + self.paddle_w:
                    self.vy = -abs(self.vy)
                    ny = float(paddle_y - 1)
                else:
                    self.game_over = True

            self.ball_x, self.ball_y = nx, ny

        return {
            "game": self.game_id,
            "title": self.title,
            "width": self.width,
            "height": self.height,
            "paddle_x": self.paddle_x,
            "paddle_w": self.paddle_w,
            "ball": [int(round(self.ball_x)), int(round(self.ball_y))],
            "bricks": self.bricks,
            "score": self.score,
            "game_over": self.game_over,
        }
