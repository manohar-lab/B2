"""
Jarvis Voice Assistant - UI Overlay
A Siri-like floating orb that shows the assistant's state.
"""

import threading
import tkinter as tk
import time
import math

class JarvisUI(threading.Thread):
    def __init__(self):
        super().__init__(daemon=True)
        self.state = "IDLE"
        self._root = None
        self._canvas = None
        self._circle = None
        self._text = None
        self._running = False
        self._phase = 0.0

    def run(self):
        self._running = True
        self._root = tk.Tk()
        self._root.overrideredirect(True)  # Borderless
        self._root.attributes("-topmost", True)  # Always on top
        
        # Transparent background setup (Windows specific)
        transparent_color = "black"
        try:
            self._root.config(bg=transparent_color)
            self._root.attributes("-transparentcolor", transparent_color)
        except tk.TclError:
            pass
            
        # Screen dimensions
        screen_w = self._root.winfo_screenwidth()
        screen_h = self._root.winfo_screenheight()
        
        # UI size and position (bottom right corner)
        size = 140
        x = screen_w - size - 40
        y = screen_h - size - 80
        self._root.geometry(f"{size}x{size}+{x}+{y}")
        
        self._canvas = tk.Canvas(self._root, width=size, height=size, bg=transparent_color, highlightthickness=0)
        self._canvas.pack()
        
        # Draw central orb
        pad = 20
        self._circle = self._canvas.create_oval(pad, pad, size-pad, size-pad, fill="#34495e", outline="")
        self._text = self._canvas.create_text(size/2, size/2, text="IDLE", fill="white", font=("Segoe UI", 10, "bold"))
        
        self._animate()
        self._root.mainloop()

    def set_state(self, new_state: str):
        """Update the visual state (e.g. IDLE, LISTENING, THINKING, SPEAKING)."""
        self.state = new_state
        
    def _animate(self):
        if not self._running:
            return
            
        self._phase += 0.1
        
        # Map state to colors and animation
        state_config = {
            "IDLE": {"color": "#34495e", "speed": 0.05, "pulse_amp": 2},
            "LISTENING": {"color": "#2ecc71", "speed": 0.3, "pulse_amp": 8},
            "THINKING": {"color": "#f39c12", "speed": 0.2, "pulse_amp": 4},
            "SPEAKING": {"color": "#9b59b6", "speed": 0.4, "pulse_amp": 6},
        }
        
        cfg = state_config.get(self.state, state_config["IDLE"])
        
        # Pulse animation (calculate current padding based on sine wave)
        pad = 25 - (math.sin(self._phase * cfg["speed"]) * cfg["pulse_amp"])
        size = 140
        
        self._canvas.coords(self._circle, pad, pad, size-pad, size-pad)
        self._canvas.itemconfig(self._circle, fill=cfg["color"])
        self._canvas.itemconfig(self._text, text=self.state)
        
        self._root.after(30, self._animate)

    def stop(self):
        self._running = False
        if self._root:
            self._root.after(0, self._root.destroy)
