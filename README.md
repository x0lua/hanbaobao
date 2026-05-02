# Hanbaobao 🐾

A small animated desktop companion powered by OpenAI. Hanbaobao is a Yumemono — a cute little creature from latent space — who lives on your desktop, says wholesome things, and remembers you over time.

> **Windows only**

![hanbaobao](hanbaobao.gif)

---

## What it does

- Animated GIF sits on your desktop, transparent background, always on top
- Right-click to open a chat or close
- Sends you little non-intrusive messages at random intervals
- Powered by GPT-4o-mini via OpenAI API
- Remembers things about you over time via a local `memory.json`
- Fully customisable personality and opener messages via `personality.json`

---

## Requirements

- Windows
- Python 3.x — download from [python.org](https://www.python.org/downloads/)
  - During install, make sure to tick **"Add python.exe to PATH"**
- An OpenAI API key — get one at [platform.openai.com](https://platform.openai.com)

---

## Installation

**1. Clone the repo**
```
git clone https://github.com/yourusername/hanbaobao.git
cd hanbaobao
```

**2. Install dependencies**
```
pip install -r requirements.txt
```

**3. Run it**
```
python hanbaobao_win.py
```

On first launch it will ask for your OpenAI API key. This is saved locally to `config.json` which is gitignored and never shared.

---

## Running with the `bao` command

To run Hanbaobao from anywhere by just typing `bao`:

**1. Create the batch file**

In the hanbaobao folder, create a file called `bao.bat` with this content:
```
@echo off
python "%~dp0hanbaobao_win.py"
```

**2. Add the folder to PATH**

- Search **"environment variables"** in the Windows start menu
- Click **"Edit the system environment variables"**
- Click **"Environment Variables"**
- Under **"User variables"**, select `Path` and click **Edit**
- Click **New** and add the full path to your hanbaobao folder (e.g. `C:\Users\yourname\Desktop\hanbaobao`)
- Click OK on everything

**3. Open a fresh Command Prompt and run:**
```
bao
```

---

## Customisation

### Personality
Edit `personality.json` to change how Hanbaobao talks and what kinds of messages he sends. The `openers` list is used as inspiration for AI-generated messages — the more specific and characterful they are, the better.

### Memory
Hanbaobao learns about you over time. After each chat, when you click **Close**, the conversation is analysed and new facts are saved to `memory.json`. These are injected into future conversations so he remembers things about you.

You can edit or clear `memory.json` at any time in any text editor.

### Changing the GIF
Replace `hanbaobao.gif` with any GIF you like. Transparency is handled automatically.

---

## Controls

| Action | Result |
|---|---|
| Left click + drag | Move Hanbaobao |
| Right click | Open menu (New Chat / Close) |
| Auto popup | Appears every 1–3 minutes with a message |

---

## Files

| File | Purpose |
|---|---|
| `hanbaobao_win.py` | Main script |
| `hanbaobao.gif` | The animated sprite |
| `personality.json` | Personality and opener messages |
| `requirements.txt` | Python dependencies |
| `config.json` | Stores your API key (auto-created, gitignored) |
| `memory.json` | Stores what Hanbaobao has learned about you (auto-created, gitignored) |