import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any, Dict

from app.config import APP_DIR, GAMES_DIR, UI_HOST, UI_PORT
from app.games.breakout import BreakoutGame
from app.games.snake import SnakeGame
from app.installer import (
    discover_usb_roots,
    find_available_games,
    find_update_packages,
    get_installed_version,
    install_and_replace_update,
    install_game_from_source,
    list_installed_games,
)

GAMES: Dict[str, Any] = {
    "snake": SnakeGame(),
    "breakout": BreakoutGame(),
}
ACTIVE_GAME_ID = "snake"

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, user-scalable=no" />
  <title>AD5X Z-Mod Arcade</title>
  <style>
    body { font-family: sans-serif; background: #121417; color: #f0f2f5; margin: 0; padding: 14px; }
    .topbar { display: flex; justify-content: space-between; align-items: center; gap: 8px; margin-bottom: 12px; flex-wrap: wrap; }
    button { background: #2b303a; color: #fff; border: 1px solid #444c56; border-radius: 8px; padding: 10px 14px; font-size: 15px; }
    button.primary { background: #1f6feb; border-color: #388bfd; }
    button.danger { background: #9e2a2b; border-color: #c93b3c; }
    .panel { display: none; background: #1b1f26; border: 1px solid #2d333b; border-radius: 10px; padding: 14px; }
    .panel.active { display: block; }
    .grid { display: grid; gap: 2px; background: #0d1015; padding: 6px; border-radius: 8px; margin: 10px auto; width: fit-content; }
    .cell { width: 18px; height: 18px; background: #161b22; border-radius: 2px; }
    .snake { background: #3fb950; }
    .food { background: #f85149; }
    .paddle { background: #58a6ff; }
    .ball { background: #f0f6fc; border-radius: 50%; }
    .brick { background: #d29922; }
    .controls { display: flex; justify-content: center; gap: 10px; flex-wrap: wrap; margin-top: 10px; }
    .card { background: #222730; padding: 10px; border-radius: 8px; margin-bottom: 8px; display: flex; justify-content: space-between; align-items: center; gap: 8px; }
    .status { margin-top: 10px; padding: 10px; border-radius: 8px; background: #0d1117; color: #79c0ff; font-size: 14px; }
  </style>
</head>
<body>
  <div class="topbar">
    <div><strong>AD5X Arcade</strong> <span id="ver-badge"></span></div>
    <div>
      <button onclick="showTab('arcade')">Arcade</button>
      <button onclick="showTab('usb-games')">USB/SD Games</button>
      <button onclick="showTab('settings')">Settings</button>
    </div>
  </div>

  <div id="arcade" class="panel active">
    <div style="display:flex; justify-content:space-between; align-items:center;">
      <div>
        Game:
        <select id="game-select" onchange="selectGame(this.value)">
          <option value="snake">Snake</option>
          <option value="breakout">Breakout</option>
        </select>
      </div>
      <div>Score: <strong id="score">0</strong></div>
    </div>
    <div id="board" class="grid"></div>
    <div class="controls">
      <button onclick="sendAction('up')">Up</button>
      <button onclick="sendAction('left')">Left</button>
      <button onclick="sendAction('down')">Down</button>
      <button onclick="sendAction('right')">Right</button>
      <button onclick="sendAction('restart')">Restart</button>
    </div>
  </div>

  <div id="usb-games" class="panel">
    <h3>Install Game from USB / SD</h3>
    <p>Place game folders or <code>.tar.gz</code> files in <code>/ad5x_games/</code> on your USB/SD drive.</p>
    <button class="primary" onclick="scanUsb()">Scan USB / SD</button>
    <div id="usb-games-list" style="margin-top:12px;"></div>
    <h4>Installed Custom Games</h4>
    <div id="installed-games-list"></div>
  </div>

  <div id="settings" class="panel">
    <h3>Arcade Settings &amp; Self-Update</h3>
    <p>Current Version: <strong id="settings-ver">-</strong></p>
    <p>Detected USB/SD Drives: <span id="usb-roots">-</span></p>
    <h4>Update from USB / SD</h4>
    <p>Place <code>ad5x-zmod-arcade-*.tar.gz</code> on your USB/SD drive and tap <strong>Install &amp; Replace</strong>.</p>
    <div id="update-list"></div>
  </div>

  <div id="status-box" class="status">Ready.</div>

  <script>
    let currentGame = 'snake';
    function setStatus(msg) { document.getElementById('status-box').textContent = msg; }
    function showTab(id) {
      document.querySelectorAll('.panel').forEach(p => p.classList.remove('active'));
      document.getElementById(id).classList.add('active');
      if (id === 'usb-games') scanUsb();
      if (id === 'settings') loadSettings();
    }
    async function selectGame(id) {
      currentGame = id;
      await fetch('/api/select_game', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({game_id: id}) });
      await sendAction('restart');
    }
    async function sendAction(action) {
      const res = await fetch('/api/step', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({game_id: currentGame, action}) });
      renderState(await res.json());
    }
    function renderState(state) {
      document.getElementById('score').textContent = state.score ?? 0;
      const w = state.width || 16, h = state.height || 12;
      const board = document.getElementById('board');
      board.style.gridTemplateColumns = `repeat(${w}, 18px)`;
      board.innerHTML = '';
      const snakeSet = new Set((state.snake || []).map(p => `${p[0]},${p[1]}`));
      const brickSet = new Set((state.bricks || []).map(p => `${p[0]},${p[1]}`));
      const foodKey = state.food ? `${state.food[0]},${state.food[1]}` : '';
      const ballKey = state.ball ? `${state.ball[0]},${state.ball[1]}` : '';
      for (let y = 0; y < h; y++) {
        for (let x = 0; x < w; x++) {
          const key = `${x},${y}`;
          const cell = document.createElement('div');
          cell.className = 'cell';
          if (snakeSet.has(key)) cell.classList.add('snake');
          if (key === foodKey) cell.classList.add('food');
          if (brickSet.has(key)) cell.classList.add('brick');
          if (key === ballKey) cell.classList.add('ball');
          if (state.paddle_x !== undefined && y === h - 1 && x >= state.paddle_x && x < state.paddle_x + state.paddle_w) cell.classList.add('paddle');
          board.appendChild(cell);
        }
      }
      if (state.game_over) setStatus('Game Over! Tap Restart to play again.');
    }
    async function scanUsb() {
      const data = await (await fetch('/api/usb_scan')).json();
      const list = document.getElementById('usb-games-list');
      list.innerHTML = '';
      if (!data.games || data.games.length === 0) {
        list.innerHTML = '<p>No games found under <code>/ad5x_games/</code> on connected USB/SD storage.</p>';
      } else {
        data.games.forEach(g => {
          const div = document.createElement('div');
          div.className = 'card';
          div.innerHTML = `<div><strong>${g.name}</strong><br><small>${g.source}</small></div>`;
          const btn = document.createElement('button');
          btn.className = 'primary';
          btn.textContent = 'Install Game';
          btn.onclick = () => installGame(g.id, g.source);
          div.appendChild(btn);
          list.appendChild(div);
        });
      }
      const instDiv = document.getElementById('installed-games-list');
      instDiv.innerHTML = '';
      (data.installed || []).forEach(ig => {
        const div = document.createElement('div');
        div.className = 'card';
        div.innerHTML = `<div><strong>${ig.name}</strong><br><small>${ig.path}</small></div>`;
        instDiv.appendChild(div);
      });
    }
    async function installGame(game_id, source) {
      setStatus(`Installing ${game_id}...`);
      const out = await (await fetch('/api/install_game', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({game_id, source}) })).json();
      setStatus(out.message);
      scanUsb();
    }
    async function loadSettings() {
      const data = await (await fetch('/api/settings')).json();
      document.getElementById('settings-ver').textContent = data.version;
      document.getElementById('ver-badge').textContent = `v${data.version}`;
      document.getElementById('usb-roots').textContent = (data.usb_roots || []).join(', ') || 'None detected';
      const updDiv = document.getElementById('update-list');
      updDiv.innerHTML = '';
      if (!data.updates || data.updates.length === 0) {
        updDiv.innerHTML = '<p>No update package detected on USB/SD.</p>';
        return;
      }
      data.updates.forEach(pkg => {
        const row = document.createElement('div');
        row.className = 'card';
        row.innerHTML = `<div><small>${pkg}</small></div>`;
        const btn = document.createElement('button');
        btn.className = 'danger';
        btn.textContent = 'Install & Replace';
        btn.onclick = () => triggerUpdate(pkg);
        row.appendChild(btn);
        updDiv.appendChild(row);
      });
    }
    async function triggerUpdate(archive_path) {
      setStatus('Backing up and replacing app from USB/SD...');
      const out = await (await fetch('/api/install_update', { method: 'POST', headers: {'Content-Type': 'application/json'}, body: JSON.stringify({archive_path}) })).json();
      setStatus(out.message);
      setTimeout(loadSettings, 2000);
    }
    (async function init() {
      const s = await (await fetch('/api/settings')).json();
      document.getElementById('ver-badge').textContent = `v${s.version}`;
      await sendAction('restart');
      setInterval(() => {
        if (document.getElementById('arcade').classList.contains('active') && currentGame === 'snake') sendAction('tick');
      }, 450);
    })();
  </script>
</body>
</html>"""


class Handler(BaseHTTPRequestHandler):
    def log_message(self, format: str, *args: Any) -> None:
        return

    def _send_json(self, payload: Dict[str, Any], code: int = 200) -> None:
        raw = json.dumps(payload).encode("utf-8")
        self.send_response(code)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(raw)))
        self.end_headers()
        self.wfile.write(raw)

    def _read_json(self) -> Dict[str, Any]:
        length = int(self.headers.get("Content-Length", "0"))
        if length <= 0:
            return {}
        return json.loads(self.rfile.read(length).decode("utf-8"))

    def do_GET(self) -> None:
        if self.path == "/" or self.path.startswith("/?"):
            raw = HTML_PAGE.encode("utf-8")
            self.send_response(200)
            self.send_header("Content-Type", "text/html; charset=utf-8")
            self.send_header("Content-Length", str(len(raw)))
            self.end_headers()
            self.wfile.write(raw)
        elif self.path == "/api/usb_scan":
            self._send_json({
                "games": find_available_games(),
                "installed": list_installed_games(),
                "usb_roots": discover_usb_roots(),
            })
        elif self.path == "/api/settings":
            self._send_json({
                "version": get_installed_version(),
                "usb_roots": discover_usb_roots(),
                "updates": find_update_packages(),
                "games_dir": GAMES_DIR,
            })
        else:
            self.send_response(404)
            self.end_headers()

    def do_POST(self) -> None:
        global ACTIVE_GAME_ID
        data = self._read_json()

        if self.path == "/api/select_game":
            gid = str(data.get("game_id", "snake"))
            if gid in GAMES:
                ACTIVE_GAME_ID = gid
            self._send_json({"ok": True, "active_game": ACTIVE_GAME_ID})
        elif self.path == "/api/step":
            gid = str(data.get("game_id", ACTIVE_GAME_ID))
            action = str(data.get("action", "tick"))
            game = GAMES.get(gid, GAMES["snake"])
            self._send_json(game.step(action))
        elif self.path == "/api/install_game":
            self._send_json(install_game_from_source(str(data.get("source", "")), str(data.get("game_id", ""))))
        elif self.path == "/api/install_update":
            out = install_and_replace_update(str(data.get("archive_path", "")), APP_DIR)
            if out.get("ok"):
                threading.Thread(target=self._delayed_restart, daemon=True).start()
            self._send_json(out)
        else:
            self.send_response(404)
            self.end_headers()

    def _delayed_restart(self) -> None:
        time.sleep(1.0)
        os._exit(0)


def main() -> None:
    os.makedirs(GAMES_DIR, exist_ok=True)
    server = ThreadingHTTPServer((UI_HOST, UI_PORT), Handler)
    print(f"AD5X Z-Mod Arcade running on http://{UI_HOST}:{UI_PORT}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
