import math
import random
import tkinter as tk
from tkinter import ttk


class RandomWalkApp:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("随机行走模拟")
        self.root.geometry("980x680")
        self.root.minsize(860, 600)

        self.running = False
        self.current_step = 0
        self.total_distance = 0.0
        self.points: list[tuple[float, float]] = []

        self.view_scale = 1.0
        self.view_tx = 0.0
        self.view_ty = 0.0
        self.pan_last: tuple[int, int] | None = None

        self.step_length_var = tk.DoubleVar(value=8.0)
        self.step_count_var = tk.IntVar(value=800)
        self.delay_var = tk.IntVar(value=5)
        self.mode_var = tk.StringVar(value="四方向")

        self._build_ui()
        self._reset_path()

    def _build_ui(self) -> None:
        self.root.columnconfigure(0, weight=1)
        self.root.rowconfigure(1, weight=1)

        title = ttk.Label(
            self.root,
            text="随机行走模拟（Windows 桌面 UI）",
            font=("Microsoft YaHei UI", 16, "bold"),
        )
        title.grid(row=0, column=0, sticky="w", padx=16, pady=(12, 6))

        content = ttk.Frame(self.root)
        content.grid(row=1, column=0, sticky="nsew", padx=16, pady=(0, 12))
        content.columnconfigure(0, weight=3)
        content.columnconfigure(1, weight=2)
        content.rowconfigure(0, weight=1)

        self.canvas = tk.Canvas(content, bg="#f8fafc", highlightthickness=1, highlightbackground="#cbd5e1")
        self.canvas.grid(row=0, column=0, sticky="nsew", padx=(0, 12))
        self.canvas.bind("<Configure>", self._on_canvas_resize)
        self.canvas.bind("<ButtonPress-1>", self._on_pan_start)
        self.canvas.bind("<B1-Motion>", self._on_pan_move)
        self.canvas.bind("<ButtonRelease-1>", self._on_pan_end)
        self.canvas.bind("<MouseWheel>", self._on_zoom)
        self.canvas.bind("<Button-4>", self._on_zoom)
        self.canvas.bind("<Button-5>", self._on_zoom)

        panel = ttk.Frame(content)
        panel.grid(row=0, column=1, sticky="nsew")
        panel.columnconfigure(0, weight=1)

        step_length_label = ttk.Label(panel, text="步长")
        step_length_label.grid(row=0, column=0, sticky="w", pady=(2, 2))

        self.step_length_scale = ttk.Scale(
            panel,
            from_=1,
            to=25,
            variable=self.step_length_var,
            orient="horizontal",
            command=self._update_metrics,
        )
        self.step_length_scale.grid(row=1, column=0, sticky="ew")

        self.step_length_value = ttk.Label(panel, text="")
        self.step_length_value.grid(row=2, column=0, sticky="w", pady=(2, 10))

        step_count_label = ttk.Label(panel, text="总步数")
        step_count_label.grid(row=3, column=0, sticky="w", pady=(2, 2))

        self.step_count_scale = ttk.Scale(
            panel,
            from_=50,
            to=3000,
            variable=self.step_count_var,
            orient="horizontal",
            command=self._on_step_count_change,
        )
        self.step_count_scale.grid(row=4, column=0, sticky="ew")

        self.step_count_value = ttk.Label(panel, text="")
        self.step_count_value.grid(row=5, column=0, sticky="w", pady=(2, 10))

        delay_label = ttk.Label(panel, text="动画延迟（毫秒）")
        delay_label.grid(row=6, column=0, sticky="w", pady=(2, 2))

        self.delay_scale = ttk.Scale(
            panel,
            from_=0,
            to=50,
            variable=self.delay_var,
            orient="horizontal",
            command=self._on_delay_change,
        )
        self.delay_scale.grid(row=7, column=0, sticky="ew")

        self.delay_value = ttk.Label(panel, text="")
        self.delay_value.grid(row=8, column=0, sticky="w", pady=(2, 10))

        mode_frame = ttk.LabelFrame(panel, text="行走模式")
        mode_frame.grid(row=9, column=0, sticky="ew", pady=(0, 10))
        mode_frame.columnconfigure(0, weight=1)

        ttk.Radiobutton(
            mode_frame,
            text="四方向（上/下/左/右）",
            value="四方向",
            variable=self.mode_var,
        ).grid(row=0, column=0, sticky="w", padx=8, pady=(6, 4))
        ttk.Radiobutton(
            mode_frame,
            text="任意方向（连续角度）",
            value="任意方向",
            variable=self.mode_var,
        ).grid(row=1, column=0, sticky="w", padx=8, pady=(0, 8))

        button_frame = ttk.Frame(panel)
        button_frame.grid(row=10, column=0, sticky="ew", pady=(4, 10))
        button_frame.columnconfigure((0, 1, 2), weight=1)

        self.start_btn = ttk.Button(button_frame, text="开始", command=self.start)
        self.start_btn.grid(row=0, column=0, sticky="ew", padx=(0, 4))

        self.pause_btn = ttk.Button(button_frame, text="暂停", command=self.pause, state="disabled")
        self.pause_btn.grid(row=0, column=1, sticky="ew", padx=4)

        self.reset_btn = ttk.Button(button_frame, text="重置", command=self.reset)
        self.reset_btn.grid(row=0, column=2, sticky="ew", padx=(4, 0))

        self.reset_view_btn = ttk.Button(panel, text="视图复位", command=self._reset_view)
        self.reset_view_btn.grid(row=11, column=0, sticky="ew", pady=(0, 8))

        self.view_hint_label = ttk.Label(panel, text="视图操作：滚轮缩放，左键拖拽平移", justify="left")
        self.view_hint_label.grid(row=12, column=0, sticky="w", pady=(0, 2))

        self.info_label = ttk.Label(panel, text="", justify="left")
        self.info_label.grid(row=13, column=0, sticky="w", pady=(6, 0))

        self._update_metrics()

    def _on_canvas_resize(self, _event: tk.Event) -> None:
        if not self.points:
            self._reset_path()
        self._redraw()

    def _on_pan_start(self, event: tk.Event) -> None:
        self.pan_last = (event.x, event.y)

    def _on_pan_move(self, event: tk.Event) -> None:
        if self.pan_last is None:
            return

        last_x, last_y = self.pan_last
        self.view_tx += event.x - last_x
        self.view_ty += event.y - last_y
        self.pan_last = (event.x, event.y)
        self._redraw()

    def _on_pan_end(self, _event: tk.Event) -> None:
        self.pan_last = None

    def _on_zoom(self, event: tk.Event) -> None:
        if event.num == 4 or event.delta > 0:
            factor = 1.1
        else:
            factor = 0.9

        new_scale = max(0.1, min(20.0, self.view_scale * factor))
        if abs(new_scale - self.view_scale) < 1e-9:
            return

        world_x, world_y = self._screen_to_world(event.x, event.y)
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()

        self.view_scale = new_scale
        self.view_tx = event.x - (w / 2 + world_x * self.view_scale)
        self.view_ty = event.y - (h / 2 + world_y * self.view_scale)

        self._redraw()
        self._update_metrics()

    def _on_step_count_change(self, _value: str) -> None:
        self.step_count_var.set(int(self.step_count_var.get()))
        self._update_metrics()

    def _on_delay_change(self, _value: str) -> None:
        self.delay_var.set(int(self.delay_var.get()))
        self._update_metrics()

    def _update_metrics(self, _value: str | None = None) -> None:
        self.step_length_value.config(text=f"当前步长: {self.step_length_var.get():.1f}")
        self.step_count_value.config(text=f"目标步数: {self.step_count_var.get()}")
        self.delay_value.config(text=f"当前延迟: {self.delay_var.get()} ms")

        if self.points:
            x0, y0 = self.points[0]
            x, y = self.points[-1]
            displacement = math.dist((x0, y0), (x, y))
        else:
            displacement = 0.0

        info = (
            f"已执行步数: {self.current_step}\n"
            f"累计路程: {self.total_distance:.1f}\n"
            f"位移距离: {displacement:.1f}\n"
            f"模式: {self.mode_var.get()}\n"
            f"缩放: {self.view_scale:.2f}x"
        )
        self.info_label.config(text=info)

    def _reset_path(self) -> None:
        self.points = [(0.0, 0.0)]
        self.current_step = 0
        self.total_distance = 0.0
        self._redraw()
        self._update_metrics()

    def _reset_view(self) -> None:
        self.view_scale = 1.0
        self.view_tx = 0.0
        self.view_ty = 0.0
        self._redraw()
        self._update_metrics()

    def _world_to_screen(self, x: float, y: float) -> tuple[float, float]:
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        sx = w / 2 + x * self.view_scale + self.view_tx
        sy = h / 2 + y * self.view_scale + self.view_ty
        return sx, sy

    def _screen_to_world(self, sx: float, sy: float) -> tuple[float, float]:
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        x = (sx - w / 2 - self.view_tx) / self.view_scale
        y = (sy - h / 2 - self.view_ty) / self.view_scale
        return x, y

    def _next_point(self, x: float, y: float) -> tuple[float, float]:
        step = self.step_length_var.get()
        mode = self.mode_var.get()

        if mode == "四方向":
            dx, dy = random.choice([(step, 0), (-step, 0), (0, step), (0, -step)])
        else:
            angle = random.uniform(0, 2 * math.pi)
            dx = step * math.cos(angle)
            dy = step * math.sin(angle)

        return x + dx, y + dy

    def _draw_axes(self) -> None:
        w = self.canvas.winfo_width()
        h = self.canvas.winfo_height()
        sx0, sy0 = self._world_to_screen(0.0, 0.0)
        self.canvas.create_line(0, sy0, w, sy0, fill="#e2e8f0", dash=(4, 4))
        self.canvas.create_line(sx0, 0, sx0, h, fill="#e2e8f0", dash=(4, 4))

    def _redraw(self) -> None:
        self.canvas.delete("all")
        self._draw_axes()

        if len(self.points) > 1:
            flat: list[float] = []
            for px, py in self.points:
                sx, sy = self._world_to_screen(px, py)
                flat.extend([sx, sy])
            self.canvas.create_line(*flat, fill="#0f766e", width=2)

        if self.points:
            x0, y0 = self.points[0]
            x1, y1 = self.points[-1]
            sx0, sy0 = self._world_to_screen(x0, y0)
            sx1, sy1 = self._world_to_screen(x1, y1)

            self.canvas.create_oval(sx0 - 5, sy0 - 5, sx0 + 5, sy0 + 5, fill="#16a34a", outline="")
            self.canvas.create_oval(sx1 - 4, sy1 - 4, sx1 + 4, sy1 + 4, fill="#dc2626", outline="")

            self.canvas.create_text(sx0 + 20, sy0 - 10, text="起点", fill="#16a34a", font=("Microsoft YaHei UI", 9))
            self.canvas.create_text(sx1 + 20, sy1 - 10, text="当前位置", fill="#dc2626", font=("Microsoft YaHei UI", 9))

    def _animate(self) -> None:
        if not self.running:
            return

        if self.current_step >= self.step_count_var.get():
            self.running = False
            self.start_btn.config(state="normal")
            self.pause_btn.config(state="disabled")
            return

        x, y = self.points[-1]
        nx, ny = self._next_point(x, y)
        self.points.append((nx, ny))

        self.current_step += 1
        self.total_distance += self.step_length_var.get()

        self._redraw()
        self._update_metrics()

        self.root.after(self.delay_var.get(), self._animate)

    def start(self) -> None:
        if self.running:
            return

        self.running = True
        self.start_btn.config(state="disabled")
        self.pause_btn.config(state="normal")
        self._animate()

    def pause(self) -> None:
        self.running = False
        self.start_btn.config(state="normal")
        self.pause_btn.config(state="disabled")

    def reset(self) -> None:
        self.running = False
        self.start_btn.config(state="normal")
        self.pause_btn.config(state="disabled")
        self._reset_path()


def main() -> None:
    root = tk.Tk()
    app = RandomWalkApp(root)
    _ = app
    root.mainloop()


if __name__ == "__main__":
    main()
