"""
Casio Scientific Calculator Simulation (Casio fx-570VN Plus Style).
Built with Python Tkinter and packaged into a standalone Windows .exe executable.
"""

from __future__ import annotations

import math
import tkinter as tk
from tkinter import messagebox


class CasioCalculator:
    def __init__(self, root: tk.Tk) -> None:
        self.root = root
        self.root.title("Casio fx-570VN Plus - Simulated Calculator")
        self.root.geometry("400x600")
        self.root.config(bg="#2c3e50")
        self.root.resizable(False, False)

        self.expression = ""
        self.history = []

        # Display Screen
        self.screen_frame = tk.Frame(root, bg="#1abc9c", bd=5, relief=tk.SUNKEN)
        self.screen_frame.pack(side=tk.TOP, fill=tk.BOTH, padx=15, pady=15)

        self.history_label = tk.Label(
            self.screen_frame, text="", font=("Consolas", 11), bg="#1abc9c", fg="#2c3e50", anchor="e"
        )
        self.history_label.pack(side=tk.TOP, fill=tk.BOTH)

        self.text_input = tk.StringVar()
        self.display = tk.Entry(
            self.screen_frame,
            font=("Consolas", 20, "bold"),
            textvariable=self.text_input,
            bg="#1abc9c",
            fg="#000000",
            bd=0,
            justify="right",
        )
        self.display.pack(side=tk.TOP, fill=tk.BOTH, ipady=10)

        # Buttons Frame
        self.btn_frame = tk.Frame(root, bg="#34495e")
        self.btn_frame.pack(side=tk.TOP, fill=tk.BOTH, expand=True, padx=15, pady=10)

        buttons = [
            ("SHIFT", 0, 0), ("ALPHA", 0, 1), ("MODE", 0, 2), ("ON", 0, 3),
            ("sin", 1, 0), ("cos", 1, 1), ("tan", 1, 2), ("^", 1, 3),
            ("log", 2, 0), ("ln", 2, 1), ("(", 2, 2), (")", 2, 3),
            ("7", 3, 0), ("8", 3, 1), ("9", 3, 2), ("DEL", 3, 3),
            ("4", 4, 0), ("5", 4, 1), ("6", 4, 2), ("×", 4, 3),
            ("1", 5, 0), ("2", 5, 1), ("3", 5, 2), ("-", 5, 3),
            ("0", 6, 0), (".", 6, 1), ("=", 6, 2), ("+", 6, 3),
            ("AC", 7, 0), ("sqrt", 7, 1), ("π", 7, 2), ("÷", 7, 3),
        ]

        for (text, row, col) in buttons:
            bg_color = "#e67e22" if text in ["=", "AC", "DEL"] else "#ecf0f1"
            fg_color = "#ffffff" if text in ["=", "AC", "DEL"] else "#2c3e50"
            if text in ["sin", "cos", "tan", "log", "ln", "sqrt", "^", "π"]:
                bg_color = "#7f8c8d"
                fg_color = "#ffffff"

            btn = tk.Button(
                self.btn_frame,
                text=text,
                font=("Helvetica", 12, "bold"),
                bg=bg_color,
                fg=fg_color,
                bd=1,
                relief=tk.RAISED,
                command=lambda t=text: self.on_button_click(t),
            )
            btn.grid(row=row, column=col, sticky="nsew", padx=3, pady=3)

        for i in range(8):
            self.btn_frame.rowconfigure(i, weight=1)
        for i in range(4):
            self.btn_frame.columnconfigure(i, weight=1)

    def on_button_click(self, char: str) -> None:
        if char == "ON" or char == "AC":
            self.expression = ""
            self.text_input.set("")
            self.history_label.config(text="")
        elif char == "DEL":
            self.expression = self.expression[:-1]
            self.text_input.set(self.expression)
        elif char == "=":
            try:
                # Replace visual operators with python math operators
                eval_expr = (
                    self.expression.replace("×", "*")
                    .replace("÷", "/")
                    .replace("^", "**")
                    .replace("π", str(math.pi))
                    .replace("sqrt", "math.sqrt")
                    .replace("sin", "math.sin")
                    .replace("cos", "math.cos")
                    .replace("tan", "math.tan")
                    .replace("log", "math.log10")
                    .replace("ln", "math.log")
                )
                result = str(eval(eval_expr))
                self.history_label.config(text=self.expression + " =")
                self.text_input.set(result)
                self.expression = result
            except Exception as e:
                messagebox.showerror("Lỗi Cú Pháp", f"Biểu thức không hợp lệ: {e}")
                self.text_input.set("Math ERROR")
                self.expression = ""
        else:
            if char in ["sin", "cos", "tan", "log", "ln", "sqrt"]:
                self.expression += char + "("
            else:
                self.expression += char
            self.text_input.set(self.expression)


if __name__ == "__main__":
    root = tk.Tk()
    app = CasioCalculator(root)
    root.mainloop()
