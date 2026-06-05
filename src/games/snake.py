"""Neon Snake game for KLSU — runs inside the IDE as a Toplevel window."""
import tkinter as tk
import random

CELL = 20
COLS = 30
ROWS = 25
W = CELL * COLS   # 600
H = CELL * ROWS   # 500

_GREEN  = '#00ff88'
_YELLOW = '#ffe000'
_RED    = '#ff3366'
_BLUE   = '#00ccff'
_BG     = '#080818'
_GRID   = '#111133'


class SnakeGame:
    def __init__(self, parent=None):
        if parent is not None:
            self.root = tk.Toplevel(parent)
        else:
            self.root = tk.Tk()

        self.root.title("Snake — KLSU Games")
        self.root.resizable(False, False)
        self.root.configure(bg=_BG)
        self.root.protocol("WM_DELETE_WINDOW", self._on_close)

        # Header bar
        header = tk.Frame(self.root, bg=_BG)
        header.pack(fill=tk.X, padx=10, pady=(8, 0))

        self._score_var = tk.StringVar(value="SCORE: 0")
        tk.Label(header, textvariable=self._score_var, bg=_BG, fg=_BLUE,
                 font=('Courier', 14, 'bold')).pack(side=tk.LEFT)

        self._hi_var = tk.StringVar(value="BEST: 0")
        tk.Label(header, textvariable=self._hi_var, bg=_BG, fg=_GREEN,
                 font=('Courier', 14, 'bold')).pack(side=tk.RIGHT)

        self.canvas = tk.Canvas(self.root, width=W, height=H, bg=_BG,
                                highlightthickness=2, highlightbackground=_GREEN)
        self.canvas.pack(padx=10, pady=8)

        tk.Label(self.root, text="Arrow keys / WASD to move  •  R to restart  •  ESC to quit",
                 bg=_BG, fg='#444466', font=('Courier', 9)).pack(pady=(0, 6))

        self._highscore = 0
        self._after_id = None
        self._reset()
        self._draw()

        self.root.bind('<KeyPress>', self._on_key)
        self.root.focus_set()

        if parent is None:
            self.root.mainloop()

    # ── game state ─────────────────────────────────────────────────────────

    def _reset(self):
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
            self._after_id = None

        mid = (COLS // 2, ROWS // 2)
        self._snake = [mid, (mid[0]-1, mid[1]), (mid[0]-2, mid[1])]
        self._dir   = (1, 0)
        self._next  = (1, 0)
        self._food  = self._place_food()
        self._score = 0
        self._speed = 140   # ms per tick
        self._alive = True
        self._started = False
        self._score_var.set("SCORE: 0")

    def _place_food(self):
        occupied = set(self._snake)
        while True:
            pos = (random.randint(0, COLS-1), random.randint(0, ROWS-1))
            if pos not in occupied:
                return pos

    # ── input ──────────────────────────────────────────────────────────────

    def _on_key(self, event):
        key = event.keysym
        dirs = {
            'Up': (0,-1), 'w': (0,-1),
            'Down': (0,1), 's': (0,1),
            'Left': (-1,0), 'a': (-1,0),
            'Right': (1,0), 'd': (1,0),
        }
        if key in dirs:
            nd = dirs[key]
            if nd[0] + self._dir[0] != 0 or nd[1] + self._dir[1] != 0:
                self._next = nd
            if not self._started and self._alive:
                self._started = True
                self._tick()
        elif key == 'r':
            self._reset()
            self._draw()
        elif key == 'Escape':
            self._on_close()

    def _on_close(self):
        if self._after_id is not None:
            self.root.after_cancel(self._after_id)
        self.root.destroy()

    # ── game loop ──────────────────────────────────────────────────────────

    def _tick(self):
        if not self._alive:
            return

        self._dir = self._next
        hx, hy = self._snake[0]
        head = (hx + self._dir[0], hy + self._dir[1])

        if not (0 <= head[0] < COLS and 0 <= head[1] < ROWS) or head in set(self._snake):
            self._alive = False
            if self._score > self._highscore:
                self._highscore = self._score
                self._hi_var.set(f"BEST: {self._highscore}")
            self._draw()
            return

        self._snake.insert(0, head)

        if head == self._food:
            self._score += 10
            self._score_var.set(f"SCORE: {self._score}")
            self._food  = self._place_food()
            self._speed = max(55, self._speed - 3)
        else:
            self._snake.pop()

        self._draw()
        self._after_id = self.root.after(self._speed, self._tick)

    # ── rendering ──────────────────────────────────────────────────────────

    def _draw(self):
        c = self.canvas
        c.delete('all')

        # grid
        for x in range(0, W + 1, CELL):
            c.create_line(x, 0, x, H, fill=_GRID)
        for y in range(0, H + 1, CELL):
            c.create_line(0, y, W, y, fill=_GRID)

        # food — glowing dot
        fx, fy = self._food
        fcx = fx * CELL + CELL // 2
        fcy = fy * CELL + CELL // 2
        r = CELL // 2 - 1
        c.create_oval(fcx-r-4, fcy-r-4, fcx+r+4, fcy+r+4, fill='#332200', outline='')
        c.create_oval(fcx-r-1, fcy-r-1, fcx+r+1, fcy+r+1, fill='#886600', outline='')
        c.create_oval(fcx-r,   fcy-r,   fcx+r,   fcy+r,   fill=_YELLOW, outline='#ffffff', width=1)

        # snake
        n = len(self._snake)
        for i, (sx, sy) in enumerate(self._snake):
            x1 = sx * CELL + 2
            y1 = sy * CELL + 2
            x2 = x1 + CELL - 4
            y2 = y1 + CELL - 4

            if i == 0:
                c.create_rectangle(x1-1, y1-1, x2+1, y2+1,
                                   fill='#ffffff', outline=_GREEN, width=2)
            else:
                t = 1.0 - (i / n)
                g = int(0x44 + t * 0xbb)
                fill    = f'#00{g:02x}44'
                outline = '#003322'
                c.create_rectangle(x1, y1, x2, y2, fill=fill, outline=outline, width=1)

        # overlays
        if not self._started and self._alive:
            self._overlay('S N A K E', 'Press any arrow key or WASD to start', _GREEN)
        elif not self._alive:
            self._overlay('GAME OVER',
                          f'Score: {self._score}    •    Press R to play again',
                          _RED)

    def _overlay(self, title, subtitle, color):
        c = self.canvas
        cx, cy = W // 2, H // 2
        c.create_rectangle(cx-230, cy-70, cx+230, cy+70,
                           fill='#00001a', outline=color, width=3)
        # glow border (softer inner line)
        c.create_rectangle(cx-227, cy-67, cx+227, cy+67,
                           fill='', outline=color + '55', width=1)
        c.create_text(cx, cy-18, text=title, fill=color,
                      font=('Courier', 32, 'bold'))
        c.create_text(cx, cy+22, text=subtitle, fill='#9999bb',
                      font=('Courier', 11))


def launch(parent=None):
    """Launch the Snake game.  Pass the IDE's Tk root as *parent* when calling
    from within the IDE so the game opens as a Toplevel rather than a new Tk."""
    SnakeGame(parent)
