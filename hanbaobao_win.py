#!/usr/bin/env python3
import tkinter as tk
from tkinter import simpledialog, scrolledtext
import threading, random, json, os, sys
from PIL import Image, ImageTk
from openai import OpenAI

# --- Paths ---
if getattr(sys, 'frozen', False):
    BASE_DIR = os.path.dirname(sys.executable)
else:
    BASE_DIR = os.path.dirname(os.path.abspath(__file__))

PERSONALITY_FILE = os.path.join(BASE_DIR, "personality.json")
MEMORY_FILE      = os.path.join(BASE_DIR, "memory.json")
CONFIG_FILE      = os.path.join(BASE_DIR, "config.json")
GIF_FILE         = os.path.join(BASE_DIR, "hanbaobao.gif")

# --- Config ---
def load_config():
    if os.path.exists(CONFIG_FILE):
        with open(CONFIG_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {}

def save_config(cfg):
    with open(CONFIG_FILE, "w", encoding="utf-8") as f:
        json.dump(cfg, f, indent=2, ensure_ascii=False)

def get_api_key():
    cfg = load_config()
    if cfg.get("api_key"):
        return cfg["api_key"]
    root = tk.Tk()
    root.withdraw()
    key = simpledialog.askstring("Hanbaobao", "Enter your OpenAI API key:", show="*")
    root.destroy()
    if not key:
        sys.exit(0)
    cfg["api_key"] = key
    save_config(cfg)
    return key

# --- Personality ---
def load_personality():
    if os.path.exists(PERSONALITY_FILE):
        with open(PERSONALITY_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {
        "personality": "You are Hanbaobao, a small cute Yumemono from latent space. Wholesome but a little dumb. Keep responses short.",
        "openers": ["Oh hi!! I was just thinking about you!!"]
    }

# --- Memory ---
def load_memory():
    if os.path.exists(MEMORY_FILE):
        with open(MEMORY_FILE, encoding="utf-8") as f:
            return json.load(f)
    return {"facts": []}

def save_memory(memory):
    with open(MEMORY_FILE, "w", encoding="utf-8") as f:
        json.dump(memory, f, indent=2, ensure_ascii=False)

def build_system_prompt(personality):
    memory = load_memory()
    prompt = personality["personality"]
    if memory["facts"]:
        prompt += "\n\nThings you know about the user:\n"
        for fact in memory["facts"]:
            prompt += f"- {fact}\n"
    return prompt

def extract_and_save_memory(client, conversation):
    memory = load_memory()
    try:
        response = client.chat.completions.create(
            model="gpt-4o-mini",
            messages=[
                {"role": "system", "content": (
                    "Extract any new facts about the user from this conversation. "
                    "Return ONLY a JSON array of short strings. If nothing new, return []."
                )},
                {"role": "user", "content": str(conversation)}
            ],
            max_tokens=200
        )
        raw = response.choices[0].message.content.strip()
        new_facts = json.loads(raw)
        if new_facts:
            memory["facts"].extend(new_facts)
            memory["facts"] = memory["facts"][-50:]
            save_memory(memory)
    except Exception as e:
        with open(os.path.join(BASE_DIR, "error.log"), "a", encoding="utf-8") as f:
            f.write(f"memory error: {e}\n")

def generate_opener(client, personality, callback):
    def run():
        try:
            examples = "\n".join(f"- {o}" for o in personality["openers"])
            response = client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": personality["personality"]},
                    {"role": "user", "content": (
                        f"Generate ONE short unique opening message in your style. "
                        f"Be inspired by these but don't copy them:\n{examples}\n"
                        f"Reply with just the message, nothing else."
                    )}
                ],
                max_tokens=60
            )
            opener = response.choices[0].message.content.strip()
        except:
            opener = random.choice(personality["openers"])
        callback(opener)
    threading.Thread(target=run, daemon=True).start()


BUBBLE_BG = "#FFFEF0"
BUBBLE_BORDER = "#999999"
LINK_COLOR = "#0055cc"


class MenuPopup:
    def __init__(self, app):
        self.app = app
        x, y, w, h = app.get_pos()

        self.win = tk.Toplevel()
        self.win.overrideredirect(True)
        self.win.wm_attributes("-topmost", True)
        self.win.configure(bg=BUBBLE_BG, highlightbackground=BUBBLE_BORDER, highlightthickness=2)

        frame = tk.Frame(self.win, bg=BUBBLE_BG, padx=8, pady=6)
        frame.pack()

        new_btn = tk.Label(frame, text="New Chat", fg=LINK_COLOR, bg=BUBBLE_BG,
                           cursor="hand2", font=("Segoe UI", 9, "underline"))
        new_btn.pack(side="left")
        new_btn.bind("<Button-1>", self.on_new_chat)

        sep = tk.Label(frame, text=" | ", fg="#aaa", bg=BUBBLE_BG, font=("Segoe UI", 9))
        sep.pack(side="left")

        close_btn = tk.Label(frame, text="Close", fg=LINK_COLOR, bg=BUBBLE_BG,
                             cursor="hand2", font=("Segoe UI", 9, "underline"))
        close_btn.pack(side="left")
        close_btn.bind("<Button-1>", self.on_close)

        self.win.update_idletasks()
        mw = self.win.winfo_width()
        mh = self.win.winfo_height()
        self.win.geometry(f"+{x - mw - 10}+{y + h - mh}")

        self.win.bind("<FocusOut>", lambda e: self.win.destroy())
        self.win.focus_force()

    def on_new_chat(self, event):
        self.win.destroy()
        self.app.open_chat()

    def on_close(self, event):
        self.win.destroy()
        self.app.root.destroy()


class NotifBubble:
    def __init__(self, app, text):
        self.app = app
        x, y, w, h = app.get_pos()

        self.win = tk.Toplevel()
        self.win.overrideredirect(True)
        self.win.wm_attributes("-topmost", False)
        self.win.configure(bg=BUBBLE_BG, highlightbackground=BUBBLE_BORDER, highlightthickness=2)

        frame = tk.Frame(self.win, bg=BUBBLE_BG, padx=10, pady=8)
        frame.pack()

        msg = tk.Label(frame, text=text, bg=BUBBLE_BG, fg="#111",
                       font=("Segoe UI", 9), wraplength=220, justify="left")
        msg.pack(anchor="w")

        btn_row = tk.Frame(frame, bg=BUBBLE_BG)
        btn_row.pack(anchor="w", pady=(4, 0))

        chat_btn = tk.Label(btn_row, text="Chat", fg=LINK_COLOR, bg=BUBBLE_BG,
                            cursor="hand2", font=("Segoe UI", 9, "underline"))
        chat_btn.pack(side="left")
        chat_btn.bind("<Button-1>", self.on_chat)

        sep = tk.Label(btn_row, text=" | ", fg="#aaa", bg=BUBBLE_BG, font=("Segoe UI", 9))
        sep.pack(side="left")

        dismiss_btn = tk.Label(btn_row, text="Dismiss", fg=LINK_COLOR, bg=BUBBLE_BG,
                               cursor="hand2", font=("Segoe UI", 9, "underline"))
        dismiss_btn.pack(side="left")
        dismiss_btn.bind("<Button-1>", lambda e: self.win.destroy())

        self.win.update_idletasks()
        bw = self.win.winfo_width()
        bh = self.win.winfo_height()
        sh = self.win.winfo_screenheight()
        bubble_y = sh - bh - 60
        self.win.geometry(f"+{x - bw - 10}+{bubble_y}")
        self.opener_text = text

    def on_chat(self, event):
        self.win.destroy()
        self.app.open_chat(self.opener_text)


class ChatBubble:
    def __init__(self, app, opener):
        self.app = app
        self.chat_history = [{"role": "assistant", "content": opener}]
        self.waiting = False

        x, y, w, h = app.get_pos()

        self.win = tk.Toplevel()
        self.win.withdraw()
        self.win.overrideredirect(True)
        self.win.wm_attributes("-topmost", False)
        self.win.configure(bg=BUBBLE_BG, highlightbackground=BUBBLE_BORDER, highlightthickness=2)

        frame = tk.Frame(self.win, bg=BUBBLE_BG, padx=10, pady=8)
        frame.pack()

        self.text = scrolledtext.ScrolledText(
            frame, width=28, height=8, wrap="word",
            bg=BUBBLE_BG, fg="#111", font=("Segoe UI", 9),
            relief="flat", borderwidth=0, state="normal"
        )
        self.text.tag_configure("bold", font=("Segoe UI", 9, "bold"))
        self.text.insert("end", "Hanbaobao:", "bold")
        self.text.insert("end", f" {opener}")
        self.text.config(state="disabled")
        self.text.pack()

        input_row = tk.Frame(frame, bg=BUBBLE_BG)
        input_row.pack(fill="x", pady=(6, 0))

        self.entry = tk.Entry(input_row, font=("Segoe UI", 9), bg="white",
                              fg="#111", relief="solid", bd=1)
        self.entry.pack(side="left", fill="x", expand=True)
        self.entry.bind("<Return>", self.on_send)

        send_btn = tk.Label(input_row, text="Send", fg=LINK_COLOR, bg=BUBBLE_BG,
                            cursor="hand2", font=("Segoe UI", 9, "underline"))
        send_btn.pack(side="left", padx=(6, 0))
        send_btn.bind("<Button-1>", self.on_send)

        close_row = tk.Frame(frame, bg=BUBBLE_BG)
        close_row.pack(fill="x", pady=(4, 0))
        close_btn = tk.Label(close_row, text="Close", fg=LINK_COLOR, bg=BUBBLE_BG,
                             cursor="hand2", font=("Segoe UI", 9, "underline"))
        close_btn.pack(anchor="center")
        close_btn.bind("<Button-1>", self.on_close)

        self.win.update_idletasks()
        bw = self.win.winfo_width()
        bh = self.win.winfo_reqheight()
        sh = self.win.winfo_screenheight()
        bubble_y = sh - bh - 60
        self.win.geometry(f"+{x - bw - 10}+{bubble_y}")
        self.win.deiconify()
        self.entry.focus_set()
        self._follow()

    def _follow(self):
        if not self.win.winfo_exists():
            return
        x, y, w, h = self.app.get_pos()
        bw = self.win.winfo_width()
        bh = self.win.winfo_reqheight()
        sh = self.win.winfo_screenheight()
        bubble_y = sh - bh - 60
        self.win.geometry(f"+{x - bw - 10}+{bubble_y}")
        self.win.after(500, self._follow)

    def on_send(self, event=None):
        if self.waiting:
            return
        text = self.entry.get().strip()
        if not text:
            return
        self.entry.delete(0, "end")
        self._append("You", text)
        self.chat_history.append({"role": "user", "content": text})
        self.waiting = True
        threading.Thread(target=self._get_reply, daemon=True).start()

    def _get_reply(self):
        try:
            response = self.app.client.chat.completions.create(
                model="gpt-4o-mini",
                messages=[
                    {"role": "system", "content": build_system_prompt(self.app.personality)}
                ] + self.chat_history,
                max_tokens=100
            )
            reply = response.choices[0].message.content
            self.chat_history.append({"role": "assistant", "content": reply})
            self.win.after(0, self._append, "Hanbaobao", reply)
        except:
            self.win.after(0, self._append, "Hanbaobao", "um... I forgot what I was gonna say!!")
        finally:
            self.waiting = False

    def _append(self, speaker, text):
        self.text.config(state="normal")
        self.text.insert("end", "\n")
        self.text.insert("end", f"{speaker}:", "bold")
        self.text.insert("end", f" {text}")
        self.text.config(state="disabled")
        self.text.see("end")

    def on_close(self, event=None):
        threading.Thread(
            target=extract_and_save_memory,
            args=(self.app.client, self.chat_history),
            daemon=True
        ).start()
        self.win.destroy()
        self.app.chat = None


class HanbaoApp:
    def __init__(self, client, personality):
        self.client = client
        self.personality = personality
        self.chat = None
        self.notif = None

        self.root = tk.Tk()
        self.root.overrideredirect(True)
        self.root.wm_attributes("-topmost", True)
        self.root.wm_attributes("-transparentcolor", "black")
        self.root.configure(bg="black")
        self.root.resizable(False, False)

        # Load GIF
        self.frames = []
        self.delays = []
        gif = Image.open(GIF_FILE)
        try:
            while True:
                self.frames.append(ImageTk.PhotoImage(gif.copy().convert("RGBA")))
                self.delays.append(gif.info.get("duration", 50))
                gif.seek(gif.tell() + 1)
        except EOFError:
            pass

        self.label = tk.Label(self.root, bg="black", cursor="hand2", borderwidth=0)
        self.label.pack()
        self.frame_idx = 0
        self.animate()

        # Spawn bottom right
        self.root.update_idletasks()
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        w = self.root.winfo_width()
        h = self.root.winfo_height()
        self.root.geometry(f"+{sw - w - 10}+{sh - h - 50}")

        # Bindings
        self.label.bind("<ButtonPress-1>", self.start_drag)
        self.label.bind("<B1-Motion>", self.do_drag)
        self.label.bind("<ButtonPress-3>", self.show_menu)

        self.schedule_popup()
        self.root.mainloop()

    def animate(self):
        if self.frames:
            self.label.config(image=self.frames[self.frame_idx])
            delay = self.delays[self.frame_idx]
            self.frame_idx = (self.frame_idx + 1) % len(self.frames)
            self.root.after(delay, self.animate)

    def start_drag(self, event):
        self._dx = event.x
        self._dy = event.y

    def do_drag(self, event):
        x = self.root.winfo_x() + event.x - self._dx
        y = self.root.winfo_y() + event.y - self._dy
        self.root.geometry(f"+{x}+{y}")

    def get_pos(self):
        self.root.update_idletasks()
        return (self.root.winfo_x(), self.root.winfo_y(),
                self.root.winfo_width(), self.root.winfo_height())

    def show_menu(self, event=None):
        MenuPopup(self)

    def open_chat(self, opener=None):
        if self.notif:
            try:
                self.notif.win.destroy()
            except:
                pass
            self.notif = None
        if self.chat:
            try:
                self.chat.win.destroy()
            except:
                pass
        if opener is None:
            generate_opener(self.client, self.personality, lambda o: self._open_chat_with(o))
        else:
            self._open_chat_with(opener)

    def schedule_popup(self):
        delay = random.randint(60, 180) * 1000
        self.root.after(delay, self.auto_popup)

    def auto_popup(self):
        if self.chat and self.chat.win.winfo_exists():
            self.schedule_popup()
            return
        if self.notif:
            try:
                self.notif.win.destroy()
            except:
                pass
        generate_opener(self.client, self.personality, self._show_notif)
        self.schedule_popup()

    def _show_notif(self, opener):
        self.root.after(0, lambda: setattr(self, 'notif', NotifBubble(self, opener)))

    def _open_chat_with(self, opener):
        self.root.after(0, self._create_chat, opener)

    def _create_chat(self, opener):
        if self.chat:
            try:
                self.chat.win.destroy()
            except:
                pass
        self.chat = ChatBubble(self, opener)


if __name__ == "__main__":
    api_key = get_api_key()
    client = OpenAI(api_key=api_key)
    personality = load_personality()
    HanbaoApp(client, personality)