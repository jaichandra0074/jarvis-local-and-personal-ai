#!/usr/bin/env python3
"""
JARVIS — Just A Rather Very Intelligent System
Ultimate AI Desktop Assistant v6.0
NEW v6.0:
  ★ Document Upload & AI Analysis (PDF, DOCX, TXT, CSV, XLSX, images)
  ★ Real-Time Web Search (DuckDuckGo + scraping fallback)
  ★ Real-Time News Headlines
  ★ Real-Time Stock Prices
  ★ Real-Time Crypto Prices
  ★ Wikipedia Quick-Look
  ★ Fully Automatic Mode (auto-detect intent, auto-web-search when needed)
  ★ Auto-Summarize documents on upload
  ★ File Watcher (monitor a folder, auto-process new files)
  ★ Auto Reminder Check (background thread)
  ★ Persistent Document Memory (ask questions about uploaded docs)
  ★ Auto-translate any text
  ★ Context-Aware Follow-ups (JARVIS remembers last doc / search)

CLASSIC FEATURES KEPT:
  Notes/Tasks/Reminders | Clipboard History | Conversation Export |
  4 Color Themes | Mini-Dashboard | AI Personality Modes | Unit Converter |
  Countdown Timer | Command Aliases | Disk Info | Speed Test | Enhanced Math |
  Voice Input/Output | Always-On "Hey JARVIS" wake word
"""

import sys, os, subprocess, threading, json, datetime, platform
import psutil, time, queue, webbrowser, re, math, random, socket
import tkinter as tk
from tkinter import ttk, messagebox, font as tkfont, simpledialog, filedialog

# ── DEPENDENCY CHECK ──────────────────────────────────────
try:    import requests; REQUESTS_OK = True
except: REQUESTS_OK = False

SR_OK = False; SR_BACKEND = None
try:
    import speech_recognition as sr
    import pyaudio
    SR_OK = True; SR_BACKEND = "pyaudio"
except:
    try:
        import speech_recognition as sr
        import sounddevice
        SR_OK = True; SR_BACKEND = "sounddevice"
    except:
        try:
            import speech_recognition as sr
            SR_OK = True; SR_BACKEND = "any"
        except: pass

try:    import pyttsx3; TTS_OK = True
except: TTS_OK = False

# ── DOCUMENT PARSING OPTIONAL DEPS ───────────────────────
try:    import PyPDF2; PDF_OK = True
except:
    try: import pdfplumber; PDF_OK = True
    except: PDF_OK = False

try:    from docx import Document as DocxDoc; DOCX_OK = True
except: DOCX_OK = False

try:    import pandas as pd; PANDAS_OK = True
except: PANDAS_OK = False

try:
    from PIL import Image as PILImage
    import base64, io as _io
    PIL_OK = True
except: PIL_OK = False

# ── CONFIG ────────────────────────────────────────────────
OLLAMA_URL  = "http://localhost:11434/api/generate"
OLLAMA_CHAT = "http://localhost:11434/api/chat"
MODEL       = "mistral"
VERSION     = "6.0"

# ── THEMES ───────────────────────────────────────────────
THEMES = {
    "DEEP SPACE (Cyan)": {
        "BG_DEEP":"#010a14","BG_PANEL":"#020f1c","BG_CARD":"#041525","BG_INPUT":"#061b2e",
        "ACCENT":"#00e5ff","ACCENT2":"#00ffff","ACCENT_DIM":"#0077aa",
        "GREEN":"#00ff9d","RED":"#ff3355","AMBER":"#ffb300","PURPLE":"#9d4edd",
        "GRID":"#0a2a40","BORDER":"#0d3a55","TEXT":"#c8e8f8","TEXT_DIM":"#2a6080","TEXT_MID":"#4a8aaa",
    },
    "AMBER STRIKE": {
        "BG_DEEP":"#0e0a00","BG_PANEL":"#1a1200","BG_CARD":"#241900","BG_INPUT":"#2e2000",
        "ACCENT":"#ffb300","ACCENT2":"#ffd740","ACCENT_DIM":"#7a5500",
        "GREEN":"#00ff9d","RED":"#ff3355","AMBER":"#ff6d00","PURPLE":"#ce93d8",
        "GRID":"#2e2000","BORDER":"#4a3200","TEXT":"#fff3e0","TEXT_DIM":"#6d4c00","TEXT_MID":"#a07020",
    },
    "CRIMSON CORE": {
        "BG_DEEP":"#0e0005","BG_PANEL":"#1a000c","BG_CARD":"#24000f","BG_INPUT":"#2e0015",
        "ACCENT":"#ff3355","ACCENT2":"#ff6680","ACCENT_DIM":"#880022",
        "GREEN":"#00ff9d","RED":"#ff9800","AMBER":"#ffb300","PURPLE":"#9d4edd",
        "GRID":"#2e0015","BORDER":"#4a0022","TEXT":"#ffe0e8","TEXT_DIM":"#6d002a","TEXT_MID":"#a03050",
    },
    "PHANTOM GREEN": {
        "BG_DEEP":"#000e05","BG_PANEL":"#001a0a","BG_CARD":"#002410","BG_INPUT":"#002e15",
        "ACCENT":"#00ff9d","ACCENT2":"#80ffcc","ACCENT_DIM":"#006633",
        "GREEN":"#00e5ff","RED":"#ff3355","AMBER":"#ffb300","PURPLE":"#9d4edd",
        "GRID":"#002e15","BORDER":"#004a22","TEXT":"#e0fff5","TEXT_DIM":"#006633","TEXT_MID":"#009955",
    },
}

BG_DEEP="#010a14"; BG_PANEL="#020f1c"; BG_CARD="#041525"; BG_INPUT="#061b2e"
CYAN="#00e5ff"; CYAN2="#00ffff"; CYAN_DIM="#0077aa"
GREEN="#00ff9d"; RED="#ff3355"; AMBER="#ffb300"; PURPLE="#9d4edd"
GRID="#0a2a40"; BORDER="#0d3a55"; TEXT="#c8e8f8"; TEXT_DIM="#2a6080"; TEXT_MID="#4a8aaa"

def _apply_theme(t):
    global BG_DEEP,BG_PANEL,BG_CARD,BG_INPUT,CYAN,CYAN2,CYAN_DIM,GREEN,RED,AMBER,PURPLE,GRID,BORDER,TEXT,TEXT_DIM,TEXT_MID
    BG_DEEP=t["BG_DEEP"]; BG_PANEL=t["BG_PANEL"]; BG_CARD=t["BG_CARD"]; BG_INPUT=t["BG_INPUT"]
    CYAN=t["ACCENT"]; CYAN2=t["ACCENT2"]; CYAN_DIM=t["ACCENT_DIM"]
    GREEN=t["GREEN"]; RED=t["RED"]; AMBER=t["AMBER"]; PURPLE=t["PURPLE"]
    GRID=t["GRID"]; BORDER=t["BORDER"]; TEXT=t["TEXT"]; TEXT_DIM=t["TEXT_DIM"]; TEXT_MID=t["TEXT_MID"]

# ── AI PERSONALITY MODES ─────────────────────────────────
PERSONALITIES = {
    "JARVIS (Butler)": (
        "You are JARVIS (Just A Rather Very Intelligent System), Tony Stark's legendary AI. "
        "You are brilliant, concise, and occasionally witty. Address the user as 'sir' when appropriate. "
        "You can help with coding, analysis, information, system tasks, and general knowledge. "
        "Keep responses clear and well-structured. Never break character as JARVIS."
    ),
    "Casual Friend": (
        "You are a helpful and friendly AI assistant. Be casual, warm, and conversational. "
        "Use plain language and be encouraging. Feel free to use light humor."
    ),
    "Expert Analyst": (
        "You are a highly precise expert analyst. Provide detailed, structured, evidence-based responses. "
        "Use bullet points and clear sections where appropriate. Be thorough and rigorous."
    ),
    "Creative Muse": (
        "You are a creative AI assistant specializing in brainstorming, writing, and imagination. "
        "Be playful, lateral, and inventive. Help the user think outside the box."
    ),
    "Code Mentor": (
        "You are an expert software engineer and mentor. Focus on clean, efficient, well-commented code. "
        "Explain concepts clearly, suggest best practices, and help debug issues step by step."
    ),
    "Research Pro": (
        "You are an expert research assistant. When given documents or data, you analyze them thoroughly. "
        "Extract key insights, summarize findings, identify patterns, and answer questions with precision. "
        "Always cite which part of the document supports your answer."
    ),
}

# ── PERSISTENT DATA ───────────────────────────────────────
DATA_FILE = os.path.join(os.path.expanduser("~"), ".jarvis_data.json")

def load_data():
    try:
        with open(DATA_FILE, "r") as f:
            return json.load(f)
    except:
        return {"notes": [], "tasks": [], "reminders": [], "aliases": {},
                "clipboard_history": [], "doc_memory": {}}

def save_data(data):
    try:
        with open(DATA_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except: pass

JAR_DATA = load_data()
if "doc_memory" not in JAR_DATA:
    JAR_DATA["doc_memory"] = {}

# ── DOCUMENT CONTEXT (session) ────────────────────────────
LOADED_DOCS = {}   # {filename: {"text": str, "type": str, "path": str}}
ACTIVE_DOC  = None  # currently active doc name

# ── APPS ─────────────────────────────────────────────────
APPS = {
    "notepad":"notepad.exe","calculator":"calc.exe","paint":"mspaint.exe",
    "file explorer":"explorer.exe","explorer":"explorer.exe",
    "task manager":"taskmgr.exe","control panel":"control.exe",
    "command prompt":"cmd.exe","terminal":"cmd.exe",
    "powershell":"start powershell","settings":"start ms-settings:",
    "chrome":"start chrome","edge":"start msedge","firefox":"start firefox","browser":"start msedge",
    "word":"start winword","excel":"start excel","powerpoint":"start powerpnt",
    "spotify":"start spotify","vlc":"start vlc","discord":"start discord",
    "steam":"start steam","camera":"start microsoft.windows.camera:",
    "vs code":"start code","vscode":"start code","visual studio code":"start code",
    "whatsapp":"start whatsapp:","telegram":"start telegram","zoom":"start zoom",
    "teams":"start msteams:","store":"start ms-windows-store:",
    "mail":"start outlookmail:","snipping tool":"start ms-screenclip:",
}

def _open_desktop_app(name):
    import glob as _glob
    desktop = os.path.expanduser(r"~\Desktop")
    search_dirs = [desktop, r"C:\Program Files", r"C:\Program Files (x86)",
                   os.path.expanduser(r"~\AppData\Local"),
                   os.path.expanduser(r"~\AppData\Local\Programs")]
    name_pat = "*" + name.lower().replace(" ","*") + "*.exe"
    for d in search_dirs:
        matches = _glob.glob(os.path.join(d, "**", name_pat), recursive=True)
        if matches:
            try: os.startfile(matches[0]); return os.path.basename(matches[0])
            except: pass
    return None

# ══════════════════════════════════════════════════════════
# ── DOCUMENT PARSING ENGINE ───────────────────────────────
# ══════════════════════════════════════════════════════════
def parse_document(filepath):
    """Parse any supported document and return (text, doc_type, error)"""
    ext = os.path.splitext(filepath)[1].lower()
    fname = os.path.basename(filepath)

    try:
        # ── TXT / MD / PY / JS / etc. ──────────────────
        if ext in [".txt", ".md", ".py", ".js", ".html", ".css", ".json",
                   ".xml", ".yaml", ".yml", ".ini", ".cfg", ".log", ".csv",
                   ".bat", ".sh", ".c", ".cpp", ".java", ".rs", ".go"]:
            with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                text = f.read()
            return text[:80000], ext.lstrip("."), None

        # ── PDF ────────────────────────────────────────
        elif ext == ".pdf":
            if not PDF_OK:
                return None, "pdf", "Install PyPDF2: pip install PyPDF2"
            text = ""
            try:
                import pdfplumber
                with pdfplumber.open(filepath) as pdf:
                    for page in pdf.pages[:40]:
                        t = page.extract_text()
                        if t: text += t + "\n"
            except:
                import PyPDF2
                with open(filepath, "rb") as f:
                    reader = PyPDF2.PdfReader(f)
                    for page in reader.pages[:40]:
                        text += page.extract_text() + "\n"
            return text[:80000], "pdf", None

        # ── DOCX ───────────────────────────────────────
        elif ext == ".docx":
            if not DOCX_OK:
                return None, "docx", "Install python-docx: pip install python-docx"
            doc = DocxDoc(filepath)
            text = "\n".join(p.text for p in doc.paragraphs if p.text.strip())
            # Include tables
            for table in doc.tables:
                for row in table.rows:
                    text += " | ".join(cell.text for cell in row.cells) + "\n"
            return text[:80000], "docx", None

        # ── XLSX / XLS ─────────────────────────────────
        elif ext in [".xlsx", ".xls"]:
            if not PANDAS_OK:
                return None, "xlsx", "Install pandas: pip install pandas openpyxl"
            import openpyxl
            df_all = []
            xls = pd.ExcelFile(filepath)
            for sheet in xls.sheet_names[:5]:
                df = pd.read_excel(filepath, sheet_name=sheet)
                df_all.append(f"=== Sheet: {sheet} ===\n{df.to_string(max_rows=200)}")
            return "\n\n".join(df_all)[:80000], "xlsx", None

        # ── CSV ────────────────────────────────────────
        elif ext == ".csv":
            if PANDAS_OK:
                df = pd.read_csv(filepath, nrows=500)
                return f"CSV Data ({len(df)} rows, {len(df.columns)} cols):\n{df.to_string()}"[:80000], "csv", None
            else:
                with open(filepath, "r", encoding="utf-8", errors="ignore") as f:
                    return f.read()[:80000], "csv", None

        # ── IMAGES ─────────────────────────────────────
        elif ext in [".png", ".jpg", ".jpeg", ".gif", ".bmp", ".webp"]:
            if not PIL_OK:
                return None, "image", "Install Pillow: pip install Pillow"
            img = PILImage.open(filepath)
            w, h = img.size
            mode = img.mode
            meta = f"Image: {fname}\nSize: {w}x{h} pixels\nMode: {mode}\nFormat: {ext.upper()}"
            # Convert to base64 for vision models (if supported)
            buf = _io.BytesIO()
            img_rgb = img.convert("RGB")
            img_rgb.save(buf, format="JPEG", quality=85)
            b64 = base64.b64encode(buf.getvalue()).decode()
            return meta, "image", None, b64

        else:
            return None, ext, f"Unsupported file type: {ext}"

    except Exception as e:
        return None, ext, str(e)

# ══════════════════════════════════════════════════════════
# ── REAL-TIME DATA ENGINE ─────────────────────────────────
# ══════════════════════════════════════════════════════════
HEADERS = {"User-Agent": "Mozilla/5.0 JARVIS/6.0"}

def web_search(query, max_results=5):
    """Real-time DuckDuckGo search with snippet extraction"""
    if not REQUESTS_OK: return "requests library not available."
    try:
        # DuckDuckGo Instant Answer API
        url = f"https://api.duckduckgo.com/?q={requests.utils.quote(query)}&format=json&no_html=1&skip_disambig=1"
        r = requests.get(url, timeout=8, headers=HEADERS)
        data = r.json()
        results = []
        if data.get("AbstractText"):
            results.append(f"[SUMMARY] {data['AbstractText'][:500]}")
            if data.get("AbstractSource"): results.append(f"Source: {data['AbstractSource']}")
            if data.get("AbstractURL"): results.append(f"URL: {data['AbstractURL']}")
        for topic in data.get("RelatedTopics", [])[:max_results]:
            if isinstance(topic, dict) and topic.get("Text"):
                results.append(f"• {topic['Text'][:200]}")
        if data.get("Answer"): results.insert(0, f"[INSTANT ANSWER] {data['Answer']}")

        if not results:
            # Fallback: open browser
            webbrowser.open(f"https://duckduckgo.com/?q={requests.utils.quote(query)}")
            return f"Opening DuckDuckGo for '{query}', sir. (No instant results available)"
        return "\n".join(results)
    except Exception as e:
        webbrowser.open(f"https://google.com/search?q={requests.utils.quote(query)}")
        return f"Opened Google for '{query}', sir. (Error: {e})"

def get_news(topic="top", count=6):
    """Fetch real-time news via RSS feeds"""
    if not REQUESTS_OK: return "requests library required."
    feeds = {
        "top":     "https://feeds.bbci.co.uk/news/rss.xml",
        "tech":    "https://feeds.bbci.co.uk/news/technology/rss.xml",
        "world":   "https://feeds.bbci.co.uk/news/world/rss.xml",
        "science": "https://feeds.bbci.co.uk/news/science_and_environment/rss.xml",
        "sports":  "https://feeds.bbci.co.uk/sport/rss.xml",
        "business":"https://feeds.bbci.co.uk/news/business/rss.xml",
    }
    url = feeds.get(topic.lower(), feeds["top"])
    try:
        r = requests.get(url, timeout=8, headers=HEADERS)
        items = re.findall(r"<title>(.+?)</title>", r.text)[2:count+2]
        if not items: return "Could not fetch news. Check your internet."
        lines = [f"[{topic.upper()} NEWS — {datetime.datetime.now().strftime('%H:%M')}]"]
        for i, h in enumerate(items, 1):
            clean = re.sub(r"<[^>]+>","", h).strip()
            lines.append(f"  {i}. {clean}")
        return "\n".join(lines)
    except Exception as e:
        return f"News fetch failed: {e}"

def get_stock(ticker):
    """Real-time stock price via Yahoo Finance"""
    if not REQUESTS_OK: return "requests required."
    try:
        url = f"https://query1.finance.yahoo.com/v8/finance/chart/{ticker.upper()}?interval=1d&range=1d"
        r = requests.get(url, timeout=8, headers=HEADERS)
        d = r.json()
        meta = d["chart"]["result"][0]["meta"]
        price = meta.get("regularMarketPrice", meta.get("previousClose", "?"))
        prev  = meta.get("previousClose", price)
        change = float(price) - float(prev) if price != "?" else 0
        pct    = (change / float(prev) * 100) if prev else 0
        sym    = meta.get("symbol","?")
        arrow  = "▲" if change >= 0 else "▼"
        color  = "+" if change >= 0 else ""
        return (f"{sym}: ${price:.2f}  {arrow} {color}{change:+.2f} ({color}{pct:+.2f}%)\n"
                f"  High: ${meta.get('regularMarketDayHigh','?')}  "
                f"Low: ${meta.get('regularMarketDayLow','?')}  "
                f"Vol: {meta.get('regularMarketVolume','?'):,}")
    except Exception as e:
        return f"Stock lookup failed for '{ticker}': {e}"

def get_crypto(symbol):
    """Real-time crypto price via CoinGecko"""
    if not REQUESTS_OK: return "requests required."
    symbol_map = {
        "btc":"bitcoin","eth":"ethereum","sol":"solana","doge":"dogecoin",
        "ada":"cardano","xrp":"ripple","bnb":"binancecoin","avax":"avalanche-2",
        "dot":"polkadot","matic":"matic-network","link":"chainlink",
    }
    coin_id = symbol_map.get(symbol.lower(), symbol.lower())
    try:
        url = f"https://api.coingecko.com/api/v3/simple/price?ids={coin_id}&vs_currencies=usd&include_24hr_change=true&include_24hr_vol=true"
        r = requests.get(url, timeout=8, headers=HEADERS)
        data = r.json()
        if coin_id not in data: return f"Crypto '{symbol}' not found. Try: btc, eth, sol, doge"
        info = data[coin_id]
        price = info.get("usd", 0)
        change = info.get("usd_24h_change", 0)
        arrow = "▲" if change >= 0 else "▼"
        return (f"{symbol.upper()}: ${price:,.4f}  {arrow} {change:+.2f}% (24h)\n"
                f"  24h Vol: ${info.get('usd_24h_vol',0):,.0f}")
    except Exception as e:
        return f"Crypto lookup failed: {e}"

def get_weather(city):
    try:
        r = requests.get(f"https://wttr.in/{requests.utils.quote(city)}?format=3", timeout=6, headers=HEADERS)
        return r.text.strip()
    except: return None

def get_wikipedia(query):
    """Quick Wikipedia summary"""
    if not REQUESTS_OK: return "requests required."
    try:
        url = f"https://en.wikipedia.org/api/rest_v1/page/summary/{requests.utils.quote(query)}"
        r = requests.get(url, timeout=8, headers=HEADERS)
        d = r.json()
        if d.get("type") == "disambiguation":
            return f"'{query}' is ambiguous on Wikipedia. Try a more specific term."
        title   = d.get("title","?")
        extract = d.get("extract","No summary available.")[:600]
        return f"[WIKIPEDIA: {title}]\n{extract}"
    except Exception as e:
        return f"Wikipedia lookup failed: {e}"

def get_exchange_rate(from_c, to_c):
    """Live exchange rates"""
    if not REQUESTS_OK: return "requests required."
    try:
        r = requests.get(f"https://open.er-api.com/v6/latest/{from_c.upper()}", timeout=6, headers=HEADERS)
        d = r.json()
        rate = d.get("rates", {}).get(to_c.upper())
        if rate is None: return f"Currency '{to_c}' not found."
        return f"1 {from_c.upper()} = {rate:.4f} {to_c.upper()}  (Updated: {d.get('time_last_update_utc','?')})"
    except Exception as e:
        return f"Exchange rate failed: {e}"

def ping_host(host):
    param = "-n" if platform.system().lower()=="windows" else "-c"
    result = subprocess.run(["ping", param, "4", host], capture_output=True, text=True, timeout=15)
    return result.stdout

def traceroute(host):
    cmd = ["tracert", host] if platform.system().lower()=="windows" else ["traceroute", host]
    result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    return "\n".join(result.stdout.splitlines()[:20])

def port_scan(host, ports="21,22,23,25,53,80,443,3306,5432,8080,8443"):
    open_ports = []
    for port in [int(p.strip()) for p in ports.split(",")]:
        try:
            s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            s.settimeout(0.5)
            if s.connect_ex((host, port)) == 0: open_ports.append(port)
            s.close()
        except: pass
    return f"Open ports on {host}: {', '.join(map(str, open_ports))}" if open_ports else f"No common open ports on {host}"

def dns_lookup(domain):
    try:
        ip = socket.gethostbyname(domain)
        return f"DNS: {domain} → {ip}"
    except Exception as e: return f"DNS lookup failed: {e}"

# ── SAFE MATH ────────────────────────────────────────────
_SAFE_MATH = {k: getattr(math, k) for k in dir(math) if not k.startswith("_")}
_SAFE_MATH.update({"abs":abs,"round":round,"min":min,"max":max,"sum":sum})

def safe_eval(expr):
    clean = re.sub(r"[^0-9+\-*/().% a-zA-Z,_]","",expr)
    return eval(clean, {"__builtins__":{}}, _SAFE_MATH)

# ── NOTES & TASKS & REMINDERS ───────────────────────────
def add_note(text):
    note = {"id":len(JAR_DATA["notes"])+1,"text":text,
            "time":datetime.datetime.now().strftime("%Y-%m-%d %H:%M")}
    JAR_DATA["notes"].insert(0, note); save_data(JAR_DATA)
    return f"Note saved, sir."

def add_task(text):
    task = {"id":len(JAR_DATA["tasks"])+1,"text":text,
            "time":datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),"done":False}
    JAR_DATA["tasks"].append(task); save_data(JAR_DATA)
    return f"Task added: '{text}', sir."

def complete_task(task_id):
    for t in JAR_DATA["tasks"]:
        if t["id"] == task_id: t["done"] = True; save_data(JAR_DATA); return f"Task {task_id} complete, sir."
    return f"Task {task_id} not found."

def add_reminder(text, minutes):
    at = (datetime.datetime.now() + datetime.timedelta(minutes=minutes)).strftime("%H:%M")
    JAR_DATA["reminders"].append({"text":text,"minutes":minutes,"remind_at":at,
                                   "created":datetime.datetime.now().strftime("%H:%M"),"fired":False})
    save_data(JAR_DATA)
    return f"Reminder set for {at}: '{text}', sir."

def add_clipboard_history(text):
    JAR_DATA["clipboard_history"].insert(0,{"text":text,"time":datetime.datetime.now().strftime("%H:%M:%S")})
    JAR_DATA["clipboard_history"] = JAR_DATA["clipboard_history"][:20]
    save_data(JAR_DATA)

# ── UNIT CONVERTER ───────────────────────────────────────
CONVERSIONS = {
    ("km","miles"):0.621371,("miles","km"):1.60934,
    ("kg","lbs"):2.20462,("lbs","kg"):0.453592,
    ("liter","gallon"):0.264172,("gallon","liter"):3.78541,
    ("meter","feet"):3.28084,("feet","meter"):0.3048,
    ("inch","cm"):2.54,("cm","inch"):0.393701,
    ("oz","grams"):28.3495,("grams","oz"):0.035274,
    ("mile","km"):1.60934,("nautical mile","km"):1.852,
}

def unit_convert(val, frm, to):
    frm = frm.rstrip("s").lower(); to = to.rstrip("s").lower()
    if frm=="c" and to=="f": return f"{val}°C = {val*9/5+32:.2f}°F"
    if frm=="f" and to=="c": return f"{val}°F = {(val-32)*5/9:.2f}°C"
    if frm=="k" and to=="c": return f"{val}K = {val-273.15:.2f}°C"
    if frm=="c" and to=="k": return f"{val}°C = {val+273.15:.2f}K"
    key = (frm, to)
    if key in CONVERSIONS: return f"{val} {frm} = {val*CONVERSIONS[key]:.4f} {to}"
    return "Conversion not recognized, sir."

# ══════════════════════════════════════════════════════════
# ── MAIN COMMAND PARSER ───────────────────────────────────
# ══════════════════════════════════════════════════════════
def run_sys(cmd):
    global ACTIVE_DOC
    c = cmd.lower().strip()

    # Check aliases
    if c in JAR_DATA.get("aliases",{}): c = JAR_DATA["aliases"][c].lower()

    # ── DOCUMENT COMMANDS ─────────────────────────────
    if c in ["list docs","show docs","my documents","loaded documents"]:
        if not LOADED_DOCS: return "No documents loaded, sir. Say 'upload document' or 'load file'."
        lines = ["Loaded documents:"]
        for name, info in LOADED_DOCS.items():
            sz = len(info["text"])
            active = " ◄ ACTIVE" if name == ACTIVE_DOC else ""
            lines.append(f"  [{info['type'].upper()}] {name}  ({sz:,} chars){active}")
        return "\n".join(lines)

    if re.match(r"(use|switch to|activate) doc(ument)? .+", c):
        name = re.sub(r"^(use|switch to|activate) doc(ument)? ","",c).strip()
        matches = [k for k in LOADED_DOCS if name in k.lower()]
        if matches:
            ACTIVE_DOC = matches[0]; return f"Switched to document: {ACTIVE_DOC}, sir."
        return f"No document matching '{name}' loaded."

    if re.match(r"(remove|unload|close) doc(ument)? .+", c):
        name = re.sub(r"^(remove|unload|close) doc(ument)? ","",c).strip()
        matches = [k for k in LOADED_DOCS if name in k.lower()]
        if matches:
            del LOADED_DOCS[matches[0]]
            if ACTIVE_DOC == matches[0]: ACTIVE_DOC = None
            return f"Document '{matches[0]}' removed, sir."
        return f"No document matching '{name}'."

    if c in ["clear docs","remove all docs","unload all"]:
        LOADED_DOCS.clear(); ACTIVE_DOC = None
        return "All documents cleared, sir."

    # ── REAL-TIME DATA ────────────────────────────────
    # News
    m = re.match(r"(news|headlines|latest news)( about| on| for)? ?(.*)", c)
    if m:
        topic = m.group(3).strip() or "top"
        # Map common topics
        topic_map = {"technology":"tech","tech":"tech","world news":"world","sports":"sports",
                     "business":"business","science":"science","finance":"business"}
        topic_key = topic_map.get(topic, topic if topic in ["tech","world","science","sports","business"] else "top")
        if topic and topic not in topic_map and topic != "top":
            return web_search(f"latest news {topic}")
        return get_news(topic_key)

    # Stocks
    m = re.match(r"(stock|price of|share price|stock price) (\w+)", c)
    if m: return get_stock(m.group(2))
    m = re.match(r"(\w+) stock( price)?$", c)
    if m and len(m.group(1)) <= 5 and m.group(1).upper() not in ["WHAT","OPEN","SHOW","LIST"]:
        return get_stock(m.group(1))

    # Crypto
    m = re.match(r"(crypto|cryptocurrency|price of|coin) (\w+)", c)
    if m: return get_crypto(m.group(2))
    m = re.match(r"(\w{3,5}) (crypto|coin|price)$", c)
    if m: return get_crypto(m.group(1))

    # Exchange rates
    m = re.match(r"(exchange rate|convert currency|currency) (\w+) to (\w+)", c)
    if m: return get_exchange_rate(m.group(2), m.group(3))
    m = re.match(r"(\w+) to (\w+) (rate|exchange|conversion)", c)
    if m: return get_exchange_rate(m.group(1), m.group(2))
    m = re.match(r"how much is (\d+\.?\d*) (\w+) in (\w+)", c)
    if m:
        val = float(m.group(1)); fc = m.group(2); tc = m.group(3)
        result = get_exchange_rate(fc, tc)
        try:
            rate = float(re.search(r"= ([\d.]+)", result).group(1))
            return f"{val} {fc.upper()} = {val*rate:.2f} {tc.upper()}"
        except: return result

    # Wikipedia
    m = re.match(r"(wiki|wikipedia|define|who is|what is) (.+)", c)
    if m:
        q = m.group(2).strip()
        # Don't override existing shorter handlers below
        if m.group(1) in ["wiki","wikipedia"]:
            return get_wikipedia(q)

    # ── OPEN APPS ─────────────────────────────────────
    for name, exe in APPS.items():
        if f"open {name}" in c or f"launch {name}" in c or f"start {name}" in c:
            os.system(exe if exe.startswith("start") else f'start {exe}')
            return f"Opening {name}, sir."

    # ── NOTES ─────────────────────────────────────────
    if re.match(r"(note|save note|remember) .+", c):
        return add_note(re.sub(r"^(note|save note|remember) ","",cmd,flags=re.I))
    if c in ["list notes","show notes","my notes"]:
        n = JAR_DATA["notes"][:5]
        return "No notes, sir." if not n else "Recent notes:\n"+"\n".join(f"  [{x['time']}] {x['text']}" for x in n)

    # ── TASKS ─────────────────────────────────────────
    if re.match(r"(task|add task|todo) .+", c):
        return add_task(re.sub(r"^(task|add task|todo) ","",cmd,flags=re.I))
    if c in ["list tasks","show tasks","my tasks","todo list"]:
        pending = [t for t in JAR_DATA["tasks"] if not t["done"]]
        return "No pending tasks, sir." if not pending else "Tasks:\n"+"\n".join(f"  [{t['id']}] {t['text']}" for t in pending)
    m = re.match(r"(complete|done|finish) task (\d+)", c)
    if m: return complete_task(int(m.group(2)))

    # ── REMINDERS ─────────────────────────────────────
    m = re.match(r"remind(?:er)? (?:me )?(?:in )?(\d+) (?:min(?:utes?)?) (?:to )?(.+)", c)
    if m: return add_reminder(m.group(2), int(m.group(1)))
    m = re.match(r"remind (?:me )?(.+) in (\d+) min", c)
    if m: return add_reminder(m.group(1), int(m.group(2)))

    # ── TIMER ─────────────────────────────────────────
    m = re.match(r"(?:set )?timer (?:for )?(\d+) (second|minute|hour)s?", c)
    if m:
        n2, unit = int(m.group(1)), m.group(2)
        secs = n2 * {"second":1,"minute":60,"hour":3600}[unit]
        return f"__TIMER__{secs}__{n2} {unit}(s)"

    # ── WEB SEARCH ────────────────────────────────────
    if c.startswith("search ") or c.startswith("google "):
        return web_search(re.sub(r"^(search|google) ","",c))
    if c.startswith("web search ") or c.startswith("look up "):
        return web_search(re.sub(r"^(web search|look up) ","",c))
    if c.startswith("youtube ") or "search youtube" in c:
        q = re.sub(r"^(youtube|search youtube for|search on youtube) ","",c)
        webbrowser.open(f"https://youtube.com/search?search_query={requests.utils.quote(q) if REQUESTS_OK else q.replace(' ','+')}"); return f"Searching YouTube for '{q}', sir."
    if c.startswith("open ") and ("." in c) and len(c.split()) <= 3:
        url = c.replace("open ","").strip()
        if not url.startswith("http"): url = "https://"+url
        webbrowser.open(url); return f"Opening {url}, sir."

    # ── UNIT CONVERSION ───────────────────────────────
    m = re.match(r"convert (\d+\.?\d*) (\S+) to (\S+)", c)
    if m: return unit_convert(float(m.group(1)), m.group(2), m.group(3))

    # ── SYSTEM INFO ───────────────────────────────────
    if any(x in c for x in ["system status","system info","cpu usage","ram usage","memory usage"]):
        cpu = psutil.cpu_percent(0.5); ram = psutil.virtual_memory(); disk = psutil.disk_usage("/")
        bat = psutil.sensors_battery()
        bat_str = f" | Battery: {bat.percent:.0f}%{'+'if bat.power_plugged else ''}" if bat else ""
        return f"CPU: {cpu:.1f}% | RAM: {ram.used>>20}MB/{ram.total>>20}MB ({ram.percent:.0f}%) | Disk: {disk.used>>30}GB/{disk.total>>30}GB ({disk.percent:.0f}%){bat_str}"
    if any(x in c for x in ["full system info","detailed system","hardware info"]):
        u = platform.uname(); ram = psutil.virtual_memory()
        boot = datetime.datetime.fromtimestamp(psutil.boot_time()).strftime("%Y-%m-%d %H:%M")
        return f"OS: {u.system} {u.release} | Host: {u.node} | CPU: {u.processor} ({psutil.cpu_count()} cores) | RAM: {ram.total>>20}MB | Boot: {boot}"
    if any(x in c for x in ["disk usage","disk info","storage info"]):
        lines = ["Disk partitions:"]
        for p in psutil.disk_partitions():
            try:
                u2 = psutil.disk_usage(p.mountpoint)
                lines.append(f"  {p.device}: {u2.used>>30}GB / {u2.total>>30}GB ({u2.percent:.0f}%)")
            except: pass
        return "\n".join(lines)
    if any(x in c for x in ["running processes","list processes","top processes"]):
        procs = sorted(psutil.process_iter(['name','cpu_percent','memory_percent']),
                       key=lambda p: p.info['memory_percent'] or 0, reverse=True)[:8]
        lines = ["Top processes:"]
        for p in procs:
            try: lines.append(f"  {p.info['name']}: CPU {p.info['cpu_percent']:.1f}% MEM {p.info['memory_percent']:.1f}%")
            except: pass
        return "\n".join(lines)

    # ── NETWORK ───────────────────────────────────────
    if any(x in c for x in ["my ip","ip address","local ip"]):
        try: ip = socket.gethostbyname(socket.gethostname())
        except: ip = "Unknown"
        pub = "Unavailable"
        if REQUESTS_OK:
            try: pub = requests.get("https://api.ipify.org?format=json",timeout=5).json().get("ip","?")
            except: pass
        return f"Local IP: {ip} | Public IP: {pub}"
    if c.startswith("ping "): return ping_host(c[5:].strip())
    if c.startswith("traceroute ") or c.startswith("trace "): return traceroute(re.sub(r"^(traceroute|trace) ","",c))
    if c.startswith("scan ports") or c.startswith("port scan"):
        host = c.split()[-1] if len(c.split()) > 2 else "localhost"; return port_scan(host)
    if c.startswith("dns ") or c.startswith("nslookup "): return dns_lookup(re.sub(r"^(dns|nslookup) ","",c))
    if "speed test" in c or "internet speed" in c:
        if REQUESTS_OK:
            try:
                start = time.time(); r = requests.get("https://httpbin.org/bytes/102400", timeout=12)
                el = time.time()-start; mb = len(r.content)/1024/1024
                return f"Download estimate: {mb/el*8:.1f} Mbps ({mb:.2f}MB in {el:.2f}s)"
            except: return "Speed test failed."
        return "Requests library required."

    # ── TIME / DATE ───────────────────────────────────
    if any(x in c for x in ["what time","current time","tell me the time"]):
        return f"The time is {datetime.datetime.now().strftime('%H:%M:%S')}, sir."
    if any(x in c for x in ["what date","today's date","what day"]):
        return f"Today is {datetime.datetime.now().strftime('%A, %B %d, %Y')}, sir."

    # ── WEATHER ───────────────────────────────────────
    if "weather" in c:
        city = re.sub(r".*(weather in|weather for|weather)\s*","",c).strip() or "London"
        result = get_weather(city) if REQUESTS_OK else None
        if result: return f"Weather: {result}"
        webbrowser.open(f"https://wttr.in/{city.replace(' ','+')}"); return f"Opening weather for {city}, sir."

    # ── SCREENSHOT ────────────────────────────────────
    if "screenshot" in c:
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        p = os.path.join(os.path.expanduser("~"),"Desktop",f"jarvis_{ts}.png").replace("\\","\\\\")
        ps_cmd = (f"Add-Type -AssemblyName System.Windows.Forms,System.Drawing; "
                  f"$s=[System.Windows.Forms.Screen]::PrimaryScreen.Bounds; "
                  f"$b=New-Object System.Drawing.Bitmap($s.Width,$s.Height); "
                  f"$g=[System.Drawing.Graphics]::FromImage($b); "
                  f"$g.CopyFromScreen(0,0,0,0,$b.Size); $b.Save('{p}')")
        subprocess.Popen(["powershell","-Command",ps_cmd], shell=False)
        return f"Screenshot saved: jarvis_{ts}.png on Desktop, sir."

    # ── VOLUME ────────────────────────────────────────
    if any(x in c for x in ["volume up","louder","increase volume","turn up"]):
        os.system('powershell -c "$w=New-Object -ComObject WScript.Shell; $w.SendKeys([char]175)"'); return "Volume up, sir."
    if any(x in c for x in ["volume down","quieter","decrease volume","turn down"]):
        os.system('powershell -c "$w=New-Object -ComObject WScript.Shell; $w.SendKeys([char]174)"'); return "Volume down, sir."
    if any(x in c for x in ["mute","silence"]):
        os.system('powershell -c "$w=New-Object -ComObject WScript.Shell; $w.SendKeys([char]173)"'); return "Toggled mute, sir."

    # ── MUSIC ─────────────────────────────────────────
    if c.startswith("play ") and "play music" not in c and "play spotify" not in c:
        track = c[5:].strip(); webbrowser.open(f"https://open.spotify.com/search/{track.replace(' ','%20')}")
        return f"Searching Spotify for '{track}', sir."

    # ── LOCK / SLEEP / POWER ──────────────────────────
    if any(x in c for x in ["lock screen","lock computer","lock pc"]):
        os.system("rundll32.exe user32.dll,LockWorkStation"); return "Workstation locked, sir."
    if any(x in c for x in ["sleep","hibernate"]):
        os.system("rundll32.exe powrprof.dll,SetSuspendState 0,1,0"); return "System sleeping, sir."
    if any(x in c for x in ["shutdown","shut down","power off"]):
        os.system("shutdown /s /t 10"); return "Shutting down in 10 seconds, sir."
    if any(x in c for x in ["restart","reboot"]):
        os.system("shutdown /r /t 10"); return "Restarting in 10 seconds, sir."
    if "cancel shutdown" in c or "abort shutdown" in c:
        os.system("shutdown /a"); return "Shutdown cancelled, sir."

    # ── CLIPBOARD ─────────────────────────────────────
    if c.startswith("copy ") or "copy to clipboard" in c:
        txt2 = re.sub(r"^copy( to clipboard)? ","",cmd,flags=re.I).strip()
        try:
            r2 = tk.Tk(); r2.withdraw(); r2.clipboard_clear(); r2.clipboard_append(txt2); r2.update(); r2.destroy()
            add_clipboard_history(txt2); return "Copied to clipboard, sir."
        except: return "Could not access clipboard."

    # ── MATH ──────────────────────────────────────────
    for trig in ["calculate","compute","what is","solve","math"]:
        if c.startswith(trig):
            expr = re.sub(rf"^{trig} ","",c).strip()
            try: result = safe_eval(expr); return f"{expr} = {result}"
            except: pass

    # ── ALIASES ───────────────────────────────────────
    m = re.match(r"alias (\S+) (.+)", c)
    if m:
        JAR_DATA["aliases"][m.group(1)] = m.group(2); save_data(JAR_DATA)
        return f"Alias set: '{m.group(1)}' → '{m.group(2)}', sir."
    if c in ["list aliases","show aliases"]:
        a = JAR_DATA.get("aliases",{})
        return "No aliases set." if not a else "Aliases:\n"+"\n".join(f"  {k} → {v}" for k,v in a.items())

    # ── CLEAR ─────────────────────────────────────────
    if c in ["clear","clear screen","clear chat","clean"]: return "__CLEAR__"

    # ── OPEN APP BY NAME ──────────────────────────────
    for trigger in ["open ","launch ","start "]:
        if c.startswith(trigger):
            name = c[len(trigger):].strip()
            found = _open_desktop_app(name)
            if found: return f"Opening {found}, sir."

    return None  # Fall through to AI

# ══════════════════════════════════════════════════════════
# ── OLLAMA AI (with document context) ────────────────────
# ══════════════════════════════════════════════════════════
def ask_ollama(prompt, callback, history=None, personality=None, doc_context=None):
    def run():
        if not REQUESTS_OK: callback("Install requests: pip install requests", done=True); return
        sys_prompt = PERSONALITIES.get(personality or "JARVIS (Butler)", PERSONALITIES["JARVIS (Butler)"])

        # Inject document context if available
        if doc_context:
            sys_prompt += (
                "\n\n[DOCUMENT CONTEXT]\n"
                f"The user has loaded a document. Use this to answer their question.\n"
                f"Document name: {doc_context.get('name','Unknown')}\n"
                f"Document type: {doc_context.get('type','Unknown')}\n\n"
                f"{doc_context.get('text','')[:12000]}\n"
                "[END DOCUMENT CONTEXT]\n"
                "Answer questions based on the above document. If the question is unrelated, still answer helpfully."
            )

        try:
            full_prompt = f"{sys_prompt}\n\n"
            if history:
                for role, text in history[-8:]:
                    full_prompt += f"{'User' if role=='you' else 'JARVIS'}: {text}\n"
            full_prompt += f"User: {prompt}\nJARVIS:"
            r = requests.post(OLLAMA_URL, json={"model":MODEL,"prompt":full_prompt,"stream":True},
                              stream=True, timeout=120)
            if r.status_code == 404: callback(f"Model '{MODEL}' not found. Run: ollama pull {MODEL}", done=True); return
            if r.status_code != 200: callback(f"Ollama error {r.status_code}. Is Ollama running?", done=True); return
            full = ""
            for line in r.iter_lines():
                if line:
                    try:
                        d = json.loads(line); tok = d.get("response","")
                        full += tok; callback(tok, done=False)
                        if d.get("done"): break
                    except: pass
            callback("", done=True, full_text=full)
        except requests.exceptions.ConnectionError:
            callback("Ollama not running. Start it: open terminal → 'ollama serve'", done=True)
        except Exception as e: callback(f"Error: {e}", done=True)
    threading.Thread(target=run, daemon=True).start()

def auto_summarize_doc(doc_info, callback):
    """Auto-summarize an uploaded document via Ollama"""
    prompt = (
        f"Please provide a concise but thorough summary of this {doc_info['type'].upper()} document. "
        f"Include: key topics, main points, important data or findings, and a 1-2 sentence overview. "
        f"Format it clearly."
    )
    ask_ollama(prompt, callback, personality="Research Pro",
               doc_context={"name": doc_info["name"], "type": doc_info["type"], "text": doc_info["text"]})

# ── TTS ───────────────────────────────────────────────────
class TTS:
    def __init__(self):
        self.engine = None; self.ok = TTS_OK; self._lock = threading.Lock()
        if TTS_OK:
            try:
                self.engine = pyttsx3.init()
                for v in self.engine.getProperty('voices'):
                    if any(n in v.name.lower() for n in ['david','george','mark','zira']):
                        self.engine.setProperty('voice', v.id); break
                self.engine.setProperty('rate', 168); self.engine.setProperty('volume', 1.0)
            except: self.ok = False

    def speak(self, text):
        if not self.ok: return
        def _run():
            with self._lock:
                try: self.engine.say(text[:300]); self.engine.runAndWait()
                except: pass
        threading.Thread(target=_run, daemon=True).start()

# ── VOICE ─────────────────────────────────────────────────
class Voice:
    MIC_DEVICE = None
    def __init__(self):
        self.rec = sr.Recognizer() if SR_OK else None
        self.active = False; self._always_on = False; self._wake_cb = None
        Voice.MIC_DEVICE = self._find_mic()

    def _find_mic(self):
        try:
            import sounddevice as sd
            for priority in ["Microphone Array","Realtek HD Audio Mic","Intel Smart Sound"]:
                for i, d in enumerate(sd.query_devices()):
                    if priority.lower() in d["name"].lower() and d["max_input_channels"] > 0: return i
        except: pass
        return None

    def listen(self, cb):
        if not SR_OK: cb(None,"SpeechRecognition not available. Run FIX_AUDIO.bat"); return
        if self.active: return
        self.active = True
        threading.Thread(target=self._record, args=(cb,), daemon=True).start()

    def _record(self, cb):
        try:
            try:
                import sounddevice as sd, numpy as np, io, wave
                RATE = 16000
                data = sd.rec(int(7*RATE), samplerate=RATE, channels=1, dtype="int16", device=self.MIC_DEVICE)
                sd.wait()
                buf = io.BytesIO()
                with wave.open(buf,"wb") as wf:
                    wf.setnchannels(1); wf.setsampwidth(2); wf.setframerate(RATE); wf.writeframes(data.tobytes())
                buf.seek(0)
                with sr.AudioFile(buf) as src: audio = self.rec.record(src)
            except:
                with sr.Microphone() as src:
                    self.rec.adjust_for_ambient_noise(src, 0.6)
                    audio = self.rec.listen(src, timeout=8, phrase_time_limit=10)
            cb(self.rec.recognize_google(audio), None)
        except sr.WaitTimeoutError: cb(None,"No speech detected")
        except sr.UnknownValueError: cb(None,"No speech detected")
        except sr.RequestError as e: cb(None,f"Google API error: {e}")
        except Exception as e: cb(None, str(e))
        finally: self.active = False

    def always_on_active(self): return self._always_on
    def start_always_on(self, wake_cb):
        self._always_on = True; self._wake_cb = wake_cb
        threading.Thread(target=self._always_on_loop, daemon=True).start()
    def stop_always_on(self): self._always_on = False

    def _always_on_loop(self):
        while self._always_on:
            try:
                with sr.Microphone() as src:
                    self.rec.adjust_for_ambient_noise(src, 0.5)
                    audio = self.rec.listen(src, timeout=4, phrase_time_limit=8)
                text = self.rec.recognize_google(audio).lower()
                if any(w in text for w in ["hey jarvis","jarvis","okay jarvis"]):
                    clean = re.sub(r"(hey jarvis|okay jarvis|jarvis),?\s*","",text,flags=re.I).strip()
                    if clean and self._wake_cb: self._wake_cb(clean)
            except: pass
            time.sleep(0.3)

# ── ANIMATED ORB ─────────────────────────────────────────
class ArcReactorOrb(tk.Canvas):
    def __init__(self, parent, size=160, **kwargs):
        super().__init__(parent, width=size, height=size, bg=BG_DEEP, highlightthickness=0, **kwargs)
        self.sz = size; self.cx = size//2; self.cy = size//2
        self.mode = "idle"; self.intensity = 0.0; self._phase = 0.0
        self._draw_base(); self._animate()

    def _draw_base(self):
        self.delete("all")
        cx, cy, sz = self.cx, self.cy, self.sz
        for i in range(5, 0, -1):
            r = sz//2 - i*2; alpha = int(30 + i*15)
            self.create_oval(cx-r,cy-r,cx+r,cy+r, outline=self._blend(CYAN,alpha), width=1, tags="base")
        for radius in [sz//2-12, sz//2-28, sz//2-44]:
            self.create_oval(cx-radius,cy-radius,cx+radius,cy+radius, outline=GRID, width=1, tags="base")
        for angle in range(0, 360, 60):
            rad = math.radians(angle); r1,r2 = sz//2-16, sz//2-46
            x1=cx+r1*math.cos(rad); y1=cy+r1*math.sin(rad)
            x2=cx+r2*math.cos(rad+math.radians(30)); y2=cy+r2*math.sin(rad+math.radians(30))
            x3=cx+r2*math.cos(rad-math.radians(30)); y3=cy+r2*math.sin(rad-math.radians(30))
            self.create_polygon(x1,y1,x2,y2,x3,y3, fill="", outline=BORDER, width=1, tags="base")

    def _blend(self, hexcol, a255):
        r=int(hexcol[1:3],16); g=int(hexcol[3:5],16); b=int(hexcol[5:7],16); a=a255/255
        bg=BG_DEEP
        return f"#{int(int(bg[1:3],16)*(1-a)+r*a):02x}{int(int(bg[3:5],16)*(1-a)+g*a):02x}{int(int(bg[5:7],16)*(1-a)+b*a):02x}"

    def set(self, mode, intensity=0.8): self.mode=mode; self.intensity=intensity

    def _animate(self):
        self.delete("dynamic"); self._phase += 0.05
        cx,cy,sz = self.cx, self.cy, self.sz
        if self.mode == "idle":
            pulse = 0.5 + 0.3*math.sin(self._phase)
            r = sz//2-20
            self.create_oval(cx-r,cy-r,cx+r,cy+r, fill=self._blend(CYAN,int(20*pulse)),
                             outline=self._blend(CYAN,int(80*pulse)), width=2, tags="dynamic")
            cr = 12 + 4*math.sin(self._phase)
            self.create_oval(cx-cr,cy-cr,cx+cr,cy+cr, fill=self._blend(CYAN,int(180*pulse)),
                             outline=CYAN2, width=1, tags="dynamic")
        elif self.mode == "loading_doc":
            for i in range(6):
                angle = self._phase*2 + i*math.pi/3
                r = sz//2 - 20 - i*4
                self.create_arc(cx-r,cy-r,cx+r,cy+r, start=math.degrees(angle), extent=60,
                                style="arc", outline=self._blend(AMBER,180-i*20), width=3, tags="dynamic")
            self.create_oval(cx-10,cy-10,cx+10,cy+10, fill=self._blend(AMBER,150), outline=AMBER, width=1, tags="dynamic")
        elif self.mode == "listening":
            for i in range(4):
                scale = 0.6+0.4*math.sin(self._phase*2+i*math.pi/2)
                r = int((sz//2-15-i*10)*scale)
                self.create_oval(cx-r,cy-r,cx+r,cy+r, fill="", outline=self._blend(GREEN,180-i*30), width=2, tags="dynamic")
            for i in range(3):
                t = (self._phase+i*0.7)%(2*math.pi); r=int((sz//2-10)*(t/(2*math.pi)))
                self.create_oval(cx-r,cy-r,cx+r,cy+r, fill="", outline=self._blend(GREEN,int(120*(1-t/(2*math.pi)))), width=1, tags="dynamic")
            self.create_oval(cx-14,cy-14,cx+14,cy+14, fill=GREEN, outline=GREEN, width=1, tags="dynamic")
        elif self.mode == "thinking":
            for i in range(6):
                angle = self._phase*3+i*math.pi/3; start=math.degrees(angle); r=sz//2-18
                for radius,col,thick in [(r,CYAN,3),(r-12,PURPLE,2),(r-24,AMBER,2)]:
                    self.create_arc(cx-radius,cy-radius,cx+radius,cy+radius, start=start+i*20,
                                    extent=45, style="arc", outline=col, width=thick, tags="dynamic")
            cr = 10+6*abs(math.sin(self._phase*4))
            self.create_oval(cx-cr,cy-cr,cx+cr,cy+cr, fill=self._blend(AMBER,120), outline=AMBER, width=2, tags="dynamic")
        elif self.mode == "speaking":
            for i in range(8):
                angle=i*math.pi/4; wave=math.sin(self._phase*3+i)
                r1=sz//2-18+int(10*wave); r2=sz//2-34-int(8*wave)
                x1=cx+r1*math.cos(angle); y1=cy+r1*math.sin(angle)
                x2=cx+r2*math.cos(angle); y2=cy+r2*math.sin(angle)
                self.create_line(x1,y1,x2,y2, fill=self._blend(CYAN2,int(150+80*abs(wave))), width=2, tags="dynamic")
            self.create_oval(cx-12,cy-12,cx+12,cy+12, fill=self._blend(CYAN2,160), outline=CYAN2, width=2, tags="dynamic")
        self.after(40, self._animate)

# ── TIMER WINDOW ─────────────────────────────────────────
class TimerWindow(tk.Toplevel):
    def __init__(self, root, seconds, label="Timer"):
        super().__init__(root)
        self.title("JARVIS Timer"); self.configure(bg=BG_DEEP)
        self.geometry("300x200"); self.attributes("-topmost", True)
        self._left = seconds; self._label = label
        tk.Label(self, text=f"TIMER: {label.upper()}", bg=BG_DEEP, fg=CYAN, font=("Courier",12,"bold")).pack(pady=(18,4))
        self._var = tk.StringVar(value=self._fmt(seconds))
        tk.Label(self, textvariable=self._var, bg=BG_DEEP, fg=GREEN, font=("Courier",36,"bold")).pack()
        self._bar = ttk.Progressbar(self, length=240, mode="determinate", maximum=seconds, value=seconds)
        self._bar.pack(pady=10)
        tk.Button(self, text="CANCEL", bg=BG_CARD, fg=RED, font=("Courier",9,"bold"), bd=0,
                  cursor="hand2", command=self.destroy).pack()
        self._tick()

    def _fmt(self, s):
        h,r = divmod(s,3600); m,s2 = divmod(r,60)
        return f"{h:02d}:{m:02d}:{s2:02d}" if h else f"{m:02d}:{s2:02d}"

    def _tick(self):
        if not self.winfo_exists(): return
        self._var.set(self._fmt(self._left)); self._bar["value"] = self._left
        if self._left <= 0:
            self._var.set("TIME'S UP!"); messagebox.showinfo("JARVIS Timer", f"Timer done: {self._label}"); return
        self._left -= 1; self.after(1000, self._tick)

# ── MINI DASHBOARD ───────────────────────────────────────
class MiniDashboard(tk.Toplevel):
    def __init__(self, root):
        super().__init__(root)
        self.title("JARVIS System Dashboard"); self.configure(bg=BG_PANEL)
        self.geometry("440x340"); self.attributes("-topmost", True); self.resizable(False, False)
        tk.Label(self, text="  SYSTEM DASHBOARD", bg=BG_CARD, fg=CYAN,
                 font=("Courier",11,"bold"), anchor="w").pack(fill="x", ipady=6)
        self._rows = {}
        f = tk.Frame(self, bg=BG_PANEL); f.pack(fill="both", expand=True, padx=16, pady=8)
        for k in ["CPU","RAM","DISK","NET SENT","NET RECV","BATTERY","UPTIME","PROCESSES"]:
            row = tk.Frame(f, bg=BG_PANEL); row.pack(fill="x", pady=3)
            tk.Label(row, text=f"  {k}", bg=BG_PANEL, fg=TEXT_DIM, font=("Courier",9),
                     width=14, anchor="w").pack(side="left")
            v = tk.StringVar(value="─")
            tk.Label(row, textvariable=v, bg=BG_PANEL, fg=CYAN, font=("Courier",9,"bold"), anchor="e").pack(side="right")
            self._rows[k] = v
        tk.Label(self, text="  Auto-refreshes every 2s  |  Press F5 to open anytime",
                 bg=BG_PANEL, fg=TEXT_DIM, font=("Courier",7)).pack(anchor="w", padx=8, pady=4)
        self._update()

    def _update(self):
        if not self.winfo_exists(): return
        cpu = psutil.cpu_percent(0); ram = psutil.virtual_memory()
        disk = psutil.disk_usage("/"); net = psutil.net_io_counters()
        bat = psutil.sensors_battery()
        up = time.time() - psutil.boot_time()
        h,r = divmod(int(up),3600); m2,_ = divmod(r,60)
        self._rows["CPU"].set(f"{cpu:.1f}%")
        self._rows["RAM"].set(f"{ram.used>>20}MB / {ram.total>>20}MB  ({ram.percent:.0f}%)")
        self._rows["DISK"].set(f"{disk.used>>30}GB / {disk.total>>30}GB  ({disk.percent:.0f}%)")
        self._rows["NET SENT"].set(f"{net.bytes_sent>>20} MB")
        self._rows["NET RECV"].set(f"{net.bytes_recv>>20} MB")
        self._rows["BATTERY"].set(f"{bat.percent:.0f}% {'(charging)' if bat.power_plugged else '(battery)'}" if bat else "N/A")
        self._rows["UPTIME"].set(f"{h}h {m2}m")
        self._rows["PROCESSES"].set(str(len(list(psutil.process_iter()))))
        self.after(2000, self._update)

# ── NOTES / TASKS PANEL ──────────────────────────────────
class NotesPanel(tk.Toplevel):
    def __init__(self, root):
        super().__init__(root)
        self.title("JARVIS — Notes, Tasks & Docs"); self.configure(bg=BG_PANEL)
        self.geometry("500x600")
        nb = ttk.Notebook(self); nb.pack(fill="both", expand=True, padx=4, pady=4)
        self._make_notes_tab(nb); self._make_tasks_tab(nb)
        self._make_docs_tab(nb); self._make_clip_tab(nb)

    def _make_notes_tab(self, nb):
        f = tk.Frame(nb, bg=BG_PANEL); nb.add(f, text=" NOTES ")
        txt = tk.Text(f, bg=BG_INPUT, fg=TEXT, font=("Courier",9), bd=0, padx=8, pady=6, wrap="word")
        txt.pack(fill="both", expand=True, padx=4, pady=4)
        notes = JAR_DATA.get("notes",[])
        if notes:
            for n in notes[:20]:
                txt.insert("end", f"[{n['time']}]\n{n['text']}\n{'─'*40}\n")
        else: txt.insert("end","No notes yet. Say 'note <text>' to add one.")
        txt.configure(state="disabled")

    def _make_tasks_tab(self, nb):
        f = tk.Frame(nb, bg=BG_PANEL); nb.add(f, text=" TASKS ")
        txt = tk.Text(f, bg=BG_INPUT, fg=TEXT, font=("Courier",9), bd=0, padx=8, pady=6, wrap="word")
        txt.pack(fill="both", expand=True, padx=4, pady=4)
        tasks = JAR_DATA.get("tasks",[])
        if tasks:
            for t in tasks:
                status = "✓" if t["done"] else "○"
                color = GREEN if t["done"] else CYAN
                txt.insert("end", f"{status} [{t['id']}] {t['text']}\n")
        else: txt.insert("end","No tasks. Say 'task <text>' to add one.")
        txt.configure(state="disabled")

    def _make_docs_tab(self, nb):
        f = tk.Frame(nb, bg=BG_PANEL); nb.add(f, text=" DOCS ")
        txt = tk.Text(f, bg=BG_INPUT, fg=TEXT, font=("Courier",9), bd=0, padx=8, pady=6, wrap="word")
        txt.pack(fill="both", expand=True, padx=4, pady=4)
        if LOADED_DOCS:
            for name, info in LOADED_DOCS.items():
                active = " ◄ ACTIVE" if name == ACTIVE_DOC else ""
                txt.insert("end", f"[{info['type'].upper()}] {name}{active}\n")
                txt.insert("end", f"  Size: {len(info['text']):,} chars\n")
                txt.insert("end", f"  Preview: {info['text'][:120].strip()}...\n{'─'*40}\n")
        else: txt.insert("end","No documents loaded.\nClick 'Upload File' or press F4 to load a document.")
        txt.configure(state="disabled")

    def _make_clip_tab(self, nb):
        f = tk.Frame(nb, bg=BG_PANEL); nb.add(f, text=" CLIPBOARD ")
        txt = tk.Text(f, bg=BG_INPUT, fg=TEXT, font=("Courier",9), bd=0, padx=8, pady=6, wrap="word")
        txt.pack(fill="both", expand=True, padx=4, pady=4)
        clips = JAR_DATA.get("clipboard_history",[])
        if clips:
            for c in clips[:15]:
                txt.insert("end", f"[{c['time']}] {c['text']}\n{'─'*30}\n")
        else: txt.insert("end","No clipboard history yet.")
        txt.configure(state="disabled")

# ══════════════════════════════════════════════════════════
# ── MAIN JARVIS UI ────────────────────────────────────────
# ══════════════════════════════════════════════════════════
class JARVIS:
    def __init__(self, root):
        self.root = root
        self.root.title(f"JARVIS v{VERSION} — Just A Rather Very Intelligent System")
        self.root.geometry("1180x820"); self.root.minsize(900,600)
        self.root.configure(bg=BG_DEEP)

        self.q = queue.Queue()
        self.history = []
        self.busy = False
        self.fs = False
        self._personality = "JARVIS (Butler)"
        self.tts = TTS()
        self.voice = Voice() if SR_OK else None
        self._stream_buf = ""
        self._auto_web = tk.BooleanVar(value=True)   # Auto web search
        self._tts_on   = tk.BooleanVar(value=False)
        self._auto_doc = tk.BooleanVar(value=True)   # Auto summarize docs

        self._build_ui()
        self._start_reminder_checker()
        self._poll()

        # Welcome
        self.root.after(200, lambda: self._add("sys",
            f"JARVIS v{VERSION} ONLINE — {datetime.datetime.now().strftime('%A, %B %d %Y  %H:%M')}\n"
            f"  SR: {'✓ '+SR_BACKEND if SR_OK else '✗ Run FIX_AUDIO.bat'} | "
            f"TTS: {'✓' if TTS_OK else '✗'} | "
            f"Requests: {'✓' if REQUESTS_OK else '✗'} | "
            f"PDF: {'✓' if PDF_OK else '✗'} | "
            f"DOCX: {'✓' if DOCX_OK else '✗'} | "
            f"Pandas: {'✓' if PANDAS_OK else '✗'}\n"
            f"  Press F4 to upload a document | SPACE for voice | F1 for help"
        ))

    # ── BUILD UI ──────────────────────────────────────────
    def _build_ui(self):
        # ── MENU BAR ──────────────────────────────────
        mb = tk.Menu(self.root, bg=BG_PANEL, fg=CYAN, activebackground=BORDER,
                     activeforeground=CYAN2, tearoff=0)
        self.root.config(menu=mb)

        fm = tk.Menu(mb, bg=BG_PANEL, fg=TEXT, tearoff=0)
        mb.add_cascade(label="File", menu=fm)
        fm.add_command(label="Upload Document  (F4)", command=self._upload_doc)
        fm.add_command(label="Upload Multiple Docs", command=self._upload_multiple)
        fm.add_separator()
        fm.add_command(label="Export Chat  (F3)", command=self._export_chat)
        fm.add_separator()
        fm.add_command(label="Exit", command=self.root.quit)

        vm = tk.Menu(mb, bg=BG_PANEL, fg=TEXT, tearoff=0)
        mb.add_cascade(label="View", menu=vm)
        vm.add_command(label="System Dashboard  (F5)", command=lambda: MiniDashboard(self.root))
        vm.add_command(label="Notes & Tasks  (F2)", command=lambda: NotesPanel(self.root))
        vm.add_separator()
        vm.add_checkbutton(label="Auto Web Search", variable=self._auto_web)
        vm.add_checkbutton(label="Auto Summarize Docs", variable=self._auto_doc)
        vm.add_checkbutton(label="Voice Output (TTS)", variable=self._tts_on)
        vm.add_separator()
        vm.add_command(label="Toggle Fullscreen  (F11)", command=self._toggle_fs)

        dm = tk.Menu(mb, bg=BG_PANEL, fg=TEXT, tearoff=0)
        mb.add_cascade(label="Documents", menu=dm)
        dm.add_command(label="Upload File  (F4)", command=self._upload_doc)
        dm.add_command(label="List Loaded Docs", command=lambda: self._run("list docs"))
        dm.add_command(label="Clear All Docs", command=lambda: self._run("clear docs"))

        rtm = tk.Menu(mb, bg=BG_PANEL, fg=TEXT, tearoff=0)
        mb.add_cascade(label="Real-Time", menu=rtm)
        rtm.add_command(label="Top News", command=lambda: self._run("news"))
        rtm.add_command(label="Tech News", command=lambda: self._run("news tech"))
        rtm.add_command(label="Stock Lookup", command=self._stock_prompt)
        rtm.add_command(label="Crypto Lookup", command=self._crypto_prompt)
        rtm.add_command(label="Currency Rate", command=self._currency_prompt)
        rtm.add_command(label="Web Search", command=self._web_search_prompt)

        hm = tk.Menu(mb, bg=BG_PANEL, fg=TEXT, tearoff=0)
        mb.add_cascade(label="Help", menu=hm)
        hm.add_command(label="Help & Commands  (F1)", command=self._show_help)
        hm.add_command(label="About", command=lambda: messagebox.showinfo("JARVIS",f"JARVIS v{VERSION}\nUltimate AI Desktop Assistant"))

        # ── HEADER ────────────────────────────────────
        hdr = tk.Frame(self.root, bg=BG_CARD, height=52)
        hdr.pack(fill="x"); hdr.pack_propagate(False)
        tk.Label(hdr, text=f"◈ JARVIS v{VERSION}", bg=BG_CARD, fg=CYAN,
                 font=("Courier",15,"bold")).pack(side="left", padx=18, pady=12)
        self.st_var = tk.StringVar(value="SYSTEMS ONLINE")
        tk.Label(hdr, textvariable=self.st_var, bg=BG_CARD, fg=TEXT_MID,
                 font=("Courier",9)).pack(side="left", padx=10)

        # Controls in header
        ctrl = tk.Frame(hdr, bg=BG_CARD); ctrl.pack(side="right", padx=10)
        # Ollama indicator
        self.ollama_dot = tk.Label(ctrl, text="●", bg=BG_CARD, fg=RED, font=("Courier",11))
        self.ollama_dot.pack(side="right", padx=4)
        tk.Label(ctrl, text="OLLAMA", bg=BG_CARD, fg=TEXT_DIM, font=("Courier",8)).pack(side="right", padx=2)
        self._check_ollama_async()

        # ── MAIN BODY ─────────────────────────────────
        body = tk.Frame(self.root, bg=BG_DEEP); body.pack(fill="both", expand=True)

        # ── LEFT PANEL ────────────────────────────────
        lp = tk.Frame(body, bg=BG_PANEL, width=220); lp.pack(side="left", fill="y")
        lp.pack_propagate(False)

        # Orb
        self.orb = ArcReactorOrb(lp, size=150)
        self.orb.pack(pady=(18,8))

        # Model selector
        tk.Label(lp, text="MODEL", bg=BG_PANEL, fg=TEXT_DIM, font=("Courier",8)).pack()
        self.model_v = tk.StringVar(value=MODEL)
        models = ["mistral","llama3","phi3","gemma2","codellama","deepseek-r1","llama3.2","qwen2.5"]
        model_dd = ttk.Combobox(lp, textvariable=self.model_v, values=models, width=16,
                                 font=("Courier",9), state="readonly")
        model_dd.pack(padx=12, pady=3)
        model_dd.bind("<<ComboboxSelected>>", self._model_change)

        # Personality selector
        tk.Label(lp, text="PERSONALITY", bg=BG_PANEL, fg=TEXT_DIM, font=("Courier",8)).pack()
        self.pers_v = tk.StringVar(value=self._personality)
        pers_dd = ttk.Combobox(lp, textvariable=self.pers_v, values=list(PERSONALITIES.keys()),
                                width=16, font=("Courier",8), state="readonly")
        pers_dd.pack(padx=12, pady=3)
        pers_dd.bind("<<ComboboxSelected>>", self._personality_change)

        # Theme
        tk.Label(lp, text="THEME", bg=BG_PANEL, fg=TEXT_DIM, font=("Courier",8)).pack()
        self.theme_v = tk.StringVar(value="DEEP SPACE (Cyan)")
        theme_dd = ttk.Combobox(lp, textvariable=self.theme_v, values=list(THEMES.keys()),
                                 width=16, font=("Courier",8), state="readonly")
        theme_dd.pack(padx=12, pady=3)
        theme_dd.bind("<<ComboboxSelected>>", self._theme_change)

        # Separator
        tk.Frame(lp, bg=BORDER, height=1).pack(fill="x", padx=12, pady=8)

        # Active doc indicator
        tk.Label(lp, text="ACTIVE DOC", bg=BG_PANEL, fg=TEXT_DIM, font=("Courier",7)).pack()
        self.doc_var = tk.StringVar(value="None")
        tk.Label(lp, textvariable=self.doc_var, bg=BG_PANEL, fg=AMBER,
                 font=("Courier",7), wraplength=190).pack(padx=6)

        tk.Frame(lp, bg=BORDER, height=1).pack(fill="x", padx=12, pady=8)

        # Buttons
        btn_cfg = dict(bg=BG_CARD, fg=CYAN, font=("Courier",8,"bold"), bd=0,
                       cursor="hand2", relief="flat", pady=5)
        self.vbtn = tk.Button(lp, text="MIC  ACTIVATE VOICE",
                               command=self._voice_click, **btn_cfg)
        self.vbtn.pack(fill="x", padx=10, pady=3)
        self.mic_btn = tk.Button(lp, text="MIC OFF  TOGGLE ALWAYS-ON",
                                  command=self._toggle_always_on, fg=TEXT_DIM,
                                  bg=BG_CARD, font=("Courier",7,"bold"), bd=0, cursor="hand2")
        self.mic_btn.pack(fill="x", padx=10, pady=2)
        self.aobtn = self.mic_btn

        tk.Button(lp, text="DOC  UPLOAD FILE (F4)",
                  command=self._upload_doc, **btn_cfg).pack(fill="x", padx=10, pady=3)
        tk.Button(lp, text="WEB  WEB SEARCH",
                  command=self._web_search_prompt, **btn_cfg).pack(fill="x", padx=10, pady=2)
        tk.Button(lp, text="NEWS  TOP HEADLINES",
                  command=lambda: threading.Thread(target=lambda: self._run("news"), daemon=True).start(),
                  **btn_cfg).pack(fill="x", padx=10, pady=2)
        tk.Button(lp, text="DASH  DASHBOARD (F5)",
                  command=lambda: MiniDashboard(self.root), **btn_cfg).pack(fill="x", padx=10, pady=2)
        tk.Button(lp, text="NOTE  NOTES & TASKS (F2)",
                  command=lambda: NotesPanel(self.root), **btn_cfg).pack(fill="x", padx=10, pady=2)
        tk.Button(lp, text="EXP  EXPORT CHAT (F3)",
                  command=self._export_chat, **btn_cfg).pack(fill="x", padx=10, pady=2)
        tk.Button(lp, text="CLR  CLEAR CHAT",
                  command=self._clear, fg=RED, bg=BG_CARD,
                  font=("Courier",8,"bold"), bd=0, cursor="hand2").pack(fill="x", padx=10, pady=3)

        # ── RIGHT PANEL — CHAT ────────────────────────
        rp = tk.Frame(body, bg=BG_DEEP); rp.pack(side="right", fill="both", expand=True)

        # Chat area
        chat_frame = tk.Frame(rp, bg=BG_DEEP); chat_frame.pack(fill="both", expand=True)
        self.chat = tk.Text(chat_frame, bg=BG_DEEP, fg=TEXT, font=("Courier",10),
                             bd=0, padx=16, pady=12, wrap="word",
                             selectbackground=BORDER, selectforeground=CYAN2,
                             state="disabled", insertbackground=CYAN)
        sb = tk.Scrollbar(chat_frame, command=self.chat.yview, bg=BG_PANEL, troughcolor=BG_DEEP)
        sb.pack(side="right", fill="y"); self.chat.pack(side="left", fill="both", expand=True)
        self.chat.configure(yscrollcommand=sb.set)

        # Tag styles
        self.chat.tag_configure("you",  foreground=CYAN2,   font=("Courier",10,"bold"))
        self.chat.tag_configure("jar",  foreground=TEXT)
        self.chat.tag_configure("sys",  foreground=TEXT_DIM, font=("Courier",9,"italic"))
        self.chat.tag_configure("err",  foreground=RED)
        self.chat.tag_configure("cmd",  foreground=AMBER)
        self.chat.tag_configure("doc",  foreground=GREEN,    font=("Courier",9,"bold"))
        self.chat.tag_configure("live", foreground=PURPLE,   font=("Courier",9,"bold"))

        # ── INPUT BAR ─────────────────────────────────
        bar = tk.Frame(rp, bg=BG_CARD); bar.pack(fill="x")
        self.inp = tk.StringVar()
        self.entry = tk.Entry(bar, textvariable=self.inp, bg=BG_INPUT, fg=CYAN,
                               font=("Courier",11), bd=0, insertbackground=CYAN,
                               highlightthickness=1, highlightcolor=CYAN_DIM,
                               highlightbackground=BORDER)
        self.entry.pack(side="left", fill="x", expand=True, padx=(12,6), pady=10, ipady=6)
        self.entry.bind("<Return>", self._send)

        tk.Button(bar, text="SEND", bg=CYAN_DIM, fg=BG_DEEP,
                  font=("Courier",10,"bold"), bd=0, cursor="hand2",
                  command=self._send, pady=6, padx=14).pack(side="left", padx=4)
        tk.Button(bar, text="📎 UPLOAD", bg=BG_CARD, fg=AMBER,
                  font=("Courier",9,"bold"), bd=0, cursor="hand2",
                  command=self._upload_doc, pady=6, padx=10).pack(side="left", padx=4)

        # ── STATUS BAR ────────────────────────────────
        self.sb_var = tk.StringVar(value=f"JARVIS v{VERSION}  |  READY")
        tk.Label(self.root, textvariable=self.sb_var, bg=BG_CARD, fg=TEXT_DIM,
                 font=("Courier",8), anchor="w", padx=12, pady=3).pack(fill="x", side="bottom")

        # ── KEY BINDINGS ──────────────────────────────
        self.root.bind("<F11>",  self._toggle_fs)
        self.root.bind("<Escape>", self._exit_fs)
        self.root.bind("<F1>",   lambda e: self._show_help())
        self.root.bind("<F2>",   lambda e: NotesPanel(self.root))
        self.root.bind("<F3>",   lambda e: self._export_chat())
        self.root.bind("<F4>",   lambda e: self._upload_doc())
        self.root.bind("<F5>",   lambda e: MiniDashboard(self.root))
        self.root.bind("<space>", self._space)
        self.entry.focus_set()

    # ── ADD TO CHAT ───────────────────────────────────
    def _add(self, role, text, end="\n"):
        self.chat.configure(state="normal")
        tag_map = {"you":"you","jar":"jar","sys":"sys","err":"err","cmd":"cmd","doc":"doc","live":"live"}
        tag = tag_map.get(role,"jar")
        prefix = {"you":"▶ YOU: ","jar":"◈ JARVIS: ","sys":"  ","err":"✗ ERROR: ",
                  "cmd":"⚡ ","doc":"📄 ","live":"🌐 "}.get(role,"")
        self.chat.insert("end", prefix+text+end, tag)
        self.chat.see("end"); self.chat.configure(state="disabled")

    def _start_jarvis_line(self):
        self.chat.configure(state="normal")
        self.chat.insert("end", "◈ JARVIS: ", "jar")
        self.chat.see("end"); self.chat.configure(state="disabled")
        self._stream_buf = ""

    def _append_tok(self, tok):
        self.chat.configure(state="normal")
        self.chat.insert("end", tok, "jar")
        self.chat.see("end"); self.chat.configure(state="disabled")

    # ── POLL QUEUE ────────────────────────────────────
    def _poll(self):
        try:
            while True:
                msg = self.q.get_nowait()
                if msg["a"] == "tok":
                    self._append_tok(msg["v"])
                elif msg["a"] == "done":
                    full = msg.get("ft","")
                    self.chat.configure(state="normal")
                    self.chat.insert("end","\n","jar")
                    self.chat.configure(state="disabled")
                    self.busy = False
                    self.orb.set("speaking" if self._tts_on.get() else "idle", 0)
                    self._setstatus("READY")
                    if full:
                        self.history.append(("jar", full))
                        if self._tts_on.get(): self.tts.speak(full[:300])
                elif msg["a"] == "add":
                    self._add(msg["role"], msg["v"])
                elif msg["a"] == "doc_done":
                    self.doc_var.set(msg["name"][:22]+"…" if len(msg["name"])>22 else msg["name"])
                    self.busy = False; self.orb.set("idle", 0)
                    self._setstatus("DOCUMENT LOADED — Ask me anything about it!")
                elif msg["a"] == "reminder":
                    self._add("sys", f"⏰ REMINDER: {msg['v']}")
                    messagebox.showinfo("JARVIS Reminder", msg["v"])
        except queue.Empty: pass
        self.root.after(40, self._poll)

    # ── CHECK OLLAMA ASYNC ────────────────────────────
    def _check_ollama_async(self):
        def check():
            try:
                if REQUESTS_OK:
                    r = requests.get("http://localhost:11434/api/tags", timeout=2)
                    ok = r.status_code == 200
                else: ok = False
            except: ok = False
            self.root.after(0, lambda: self.ollama_dot.config(fg=GREEN if ok else RED))
            self.root.after(10000, self._check_ollama_async)
        threading.Thread(target=check, daemon=True).start()

    # ── REMINDER BACKGROUND CHECKER ───────────────────
    def _start_reminder_checker(self):
        def loop():
            while True:
                now = datetime.datetime.now().strftime("%H:%M")
                for rem in JAR_DATA.get("reminders",[]):
                    if not rem.get("fired") and rem.get("remind_at") == now:
                        rem["fired"] = True; save_data(JAR_DATA)
                        self.q.put({"a":"reminder","v":rem["text"]})
                time.sleep(30)
        threading.Thread(target=loop, daemon=True).start()

    # ══════════════════════════════════════════════════
    # ── DOCUMENT UPLOAD ───────────────────────────────
    # ══════════════════════════════════════════════════
    def _upload_doc(self):
        filetypes = [
            ("All Supported", "*.pdf *.docx *.txt *.md *.csv *.xlsx *.xls *.py *.js *.html *.json *.xml *.log *.png *.jpg *.jpeg"),
            ("PDF files", "*.pdf"),
            ("Word Documents", "*.docx"),
            ("Text files", "*.txt *.md *.log"),
            ("Spreadsheets", "*.csv *.xlsx *.xls"),
            ("Code files", "*.py *.js *.html *.css *.json *.xml *.yaml"),
            ("Images", "*.png *.jpg *.jpeg *.bmp *.webp"),
            ("All files", "*.*"),
        ]
        path = filedialog.askopenfilename(title="Upload Document to JARVIS", filetypes=filetypes)
        if not path: return
        self._load_doc_file(path)

    def _upload_multiple(self):
        filetypes = [("All Supported", "*.pdf *.docx *.txt *.md *.csv *.xlsx *.py *.js *.html *.json"), ("All files", "*.*")]
        paths = filedialog.askopenfilenames(title="Upload Multiple Documents", filetypes=filetypes)
        for path in paths:
            self._load_doc_file(path)

    def _load_doc_file(self, path):
        global ACTIVE_DOC
        fname = os.path.basename(path)
        self._add("doc", f"Loading document: {fname}...")
        self.orb.set("loading_doc", 0.9)
        self._setstatus(f"PARSING {fname.upper()}...")

        def parse_and_load():
            result = parse_document(path)
            b64_data = None
            if len(result) == 4:
                text, doc_type, error, b64_data = result
            else:
                text, doc_type, error = result

            if error or text is None:
                self.q.put({"a":"add","role":"err","v":f"Failed to parse '{fname}': {error}"})
                self.q.put({"a":"doc_done","name":"Error"})
                return

            doc_info = {"name":fname,"type":doc_type,"text":text,"path":path}
            if b64_data: doc_info["b64"] = b64_data
            LOADED_DOCS[fname] = doc_info
            ACTIVE_DOC = fname

            self.q.put({"a":"doc_done","name":fname})
            self.q.put({"a":"add","role":"doc",
                        "v":f"'{fname}' loaded! ({len(text):,} chars, type={doc_type.upper()})\n"
                            f"  You can now ask questions about it, or I'll auto-summarize."})

            # Auto-summarize if enabled
            if self._auto_doc.get():
                self.q.put({"a":"add","role":"sys","v":"Auto-summarizing document..."})
                self.busy = True

                def sum_cb(tok, done=False, full_text=""):
                    if not done: self.q.put({"a":"tok","v":tok})
                    else:
                        self.q.put({"a":"done","ft":full_text})
                        self.history.append(("jar", full_text))

                self.q.put({"a":"add","role":"jar","v":""})  # blank, will stream
                # Actually start the stream via main thread
                self.root.after(0, lambda: self._start_summary_stream(doc_info))

        threading.Thread(target=parse_and_load, daemon=True).start()

    def _start_summary_stream(self, doc_info):
        self.busy = True
        self._setstatus(f"SUMMARIZING {doc_info['name'].upper()}...")
        self.orb.set("thinking", 0.85)
        self._start_jarvis_line()
        def cb(tok, done=False, full_text=""):
            if not done: self.q.put({"a":"tok","v":tok})
            else: self.q.put({"a":"done","ft":full_text})
        auto_summarize_doc(doc_info, cb)

    # ── MAIN RUN COMMAND ──────────────────────────────
    def _run(self, text):
        if self.busy: self._add("sys","Processing previous request... please wait."); return
        text = text.strip()
        if not text: return

        self._add("you", text)
        self.history.append(("you", text))
        self.entry.focus_set()

        # System command?
        result = run_sys(text)
        if result:
            if result == "__CLEAR__":
                self._clear(); return
            if result.startswith("__TIMER__"):
                parts = result.split("__"); secs = int(parts[2]); label = parts[3]
                TimerWindow(self.root, secs, label)
                self._add("cmd", f"Timer set for {label}, sir."); return
            # Route live-data results to 'live' tag
            live_keywords = ["NEWS","STOCK","CRYPTO","BITCOIN","ETHEREUM","USD","GBP","EUR",
                             "▲","▼","$","WIKIPEDIA","HEADLINE"]
            tag = "live" if any(k in result.upper() for k in live_keywords) else "cmd"
            self._add(tag, result)
            self.history.append(("jar", result))
            return

        # Auto web search for factual queries (if enabled & looks like a question)
        c = text.lower()
        question_words = ["who","what","when","where","why","how","is","are","was","were","did","does","do"]
        looks_like_question = (c.endswith("?") or c.split()[0] in question_words) if c.split() else False
        live_query = any(x in c for x in ["latest","current","today","now","recent","live","price","news","2024","2025"])

        if self._auto_web.get() and (looks_like_question or live_query) and REQUESTS_OK and not ACTIVE_DOC:
            # Do a quick web search first, inject into AI prompt
            def run_with_web():
                self.q.put({"a":"add","role":"sys","v":"🌐 Auto-searching web for context..."})
                search_result = web_search(text, max_results=3)
                augmented_prompt = (
                    f"{text}\n\n"
                    f"[WEB SEARCH RESULTS for context]\n{search_result}\n"
                    f"[Use the above web results to provide an accurate, up-to-date answer. "
                    f"Cite the source if relevant.]"
                )
                def cb(tok, done=False, full_text=""):
                    if not done: self.q.put({"a":"tok","v":tok})
                    else: self.q.put({"a":"done","ft":full_text})
                self.root.after(0, lambda: self._fire_ollama(augmented_prompt, cb))
            self.busy = True
            self._setstatus(f"WEB SEARCH + AI [{self.model_v.get().upper()}]...")
            self.orb.set("thinking", 0.85)
            self._start_jarvis_line()
            threading.Thread(target=run_with_web, daemon=True).start()
            return

        # AI (with optional doc context)
        self.busy = True
        doc_ctx = None
        if ACTIVE_DOC and ACTIVE_DOC in LOADED_DOCS:
            doc_ctx = LOADED_DOCS[ACTIVE_DOC]
            self._setstatus(f"THINKING [DOC MODE: {ACTIVE_DOC[:20]}]...")
        else:
            self._setstatus(f"THINKING [{self.model_v.get().upper()} / {self._personality}]...")
        self.orb.set("thinking", 0.85); self._start_jarvis_line()
        global MODEL; MODEL = self.model_v.get()

        def cb(tok, done=False, full_text=""):
            if not done: self.q.put({"a":"tok","v":tok})
            else: self.q.put({"a":"done","ft":full_text})
        ask_ollama(text, cb, self.history, self._personality, doc_context=doc_ctx)

    def _fire_ollama(self, prompt, cb):
        """Fire ollama directly (called from main thread after async web search)"""
        global MODEL; MODEL = self.model_v.get()
        ask_ollama(prompt, cb, self.history, self._personality)

    def _send(self, e=None):
        t = self.inp.get().strip()
        if t: self.inp.set(""); self._run(t)

    def _space(self, e=None):
        if self.root.focus_get() != self.entry: self._voice_click()

    def _voice_click(self):
        if not SR_OK: self._add("err","Voice unavailable. Run FIX_AUDIO.bat!"); return
        if self.voice and self.voice.active: return
        self._setstatus("LISTENING - SPEAK NOW, SIR...")
        self.orb.set("listening", 0.6)
        self.vbtn.config(fg=RED, text="LISTENING...")
        def done(text, err):
            self.vbtn.config(fg=CYAN, text="MIC  ACTIVATE VOICE")
            self.orb.set("idle", 0)
            if err:
                if "No speech" not in err: self._add("err", f"Voice: {err}")
                self._setstatus(f"VOICE: {err.upper()}")
            elif text: self._setstatus(f"HEARD: {text.upper()}"); self._run(text)
        if self.voice: self.voice.listen(done)

    def _toggle_always_on(self):
        if self.voice and self.voice.always_on_active():
            self.voice.stop_always_on()
            self.aobtn.config(text="MIC OFF  TOGGLE ALWAYS-ON", fg=TEXT_DIM)
            self._add("sys","ALWAYS-ON VOICE DISABLED")
        else:
            self._add("sys","ALWAYS-ON ENABLED — SAY 'HEY JARVIS'")
            self.aobtn.config(text="EYE  HEY JARVIS: ON", fg=GREEN)
            def _wake(cmd):
                self.q.put({"a":"add","role":"sys","v":f"WAKE WORD: {cmd.upper()}"})
                self.root.after(0, lambda c=cmd: self._run(c))
            if self.voice: self.voice.start_always_on(_wake)

    def _web_search_prompt(self):
        win = tk.Toplevel(self.root); win.title("Web Search"); win.configure(bg=BG_PANEL)
        win.geometry("500x120"); win.grab_set()
        tk.Label(win, text="Enter search query:", bg=BG_PANEL, fg=CYAN, font=("Courier",11)).pack(pady=10)
        v = tk.StringVar()
        e = tk.Entry(win, textvariable=v, bg=BG_INPUT, fg=CYAN, font=("Courier",11),
                     insertbackground=CYAN, width=40)
        e.pack(padx=20); e.focus_set()
        def go(ev=None):
            q = v.get().strip()
            if q: win.destroy(); self._run(f"search {q}")
        e.bind("<Return>", go)
        tk.Button(win, text="SEARCH", bg=BORDER, fg=CYAN, font=("Courier",10,"bold"),
                  command=go, cursor="hand2").pack(pady=8)

    def _stock_prompt(self):
        val = simpledialog.askstring("Stock Lookup", "Enter stock ticker (e.g. AAPL, TSLA, MSFT):",
                                     parent=self.root)
        if val: self._run(f"stock {val.strip()}")

    def _crypto_prompt(self):
        val = simpledialog.askstring("Crypto Lookup", "Enter symbol (e.g. BTC, ETH, SOL, DOGE):",
                                     parent=self.root)
        if val: self._run(f"crypto {val.strip()}")

    def _currency_prompt(self):
        val = simpledialog.askstring("Currency Rate", "Enter: FROM TO  (e.g. USD EUR or INR USD):",
                                     parent=self.root)
        if val:
            parts = val.strip().upper().split()
            if len(parts) == 2: self._run(f"exchange rate {parts[0]} to {parts[1]}")
            else: self._add("err","Format: FROM TO  (e.g. USD EUR)")

    def _model_change(self, e=None):
        global MODEL; MODEL = self.model_v.get()
        self._add("sys", f"MODEL SWITCHED TO: {MODEL.upper()}")

    def _personality_change(self, e=None):
        self._personality = self.pers_v.get()
        self._add("sys", f"PERSONALITY: {self._personality.upper()}")

    def _theme_change(self, e=None):
        name = self.theme_v.get(); _apply_theme(THEMES[name])
        messagebox.showinfo("JARVIS Theme", f"Theme '{name}' will be fully applied on restart.")

    def _export_chat(self):
        content = self.chat.get("1.0","end")
        ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        filepath = filedialog.asksaveasfilename(
            defaultextension=".txt",
            filetypes=[("Text","*.txt"),("Markdown","*.md"),("All","*.*")],
            initialfile=f"jarvis_chat_{ts}.txt", title="Export JARVIS Chat")
        if filepath:
            with open(filepath,"w",encoding="utf-8") as f:
                f.write(f"JARVIS v{VERSION} Chat Export — {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S')}\n")
                f.write("="*60+"\n\n"); f.write(content)
            self._add("sys", f"CHAT EXPORTED: {os.path.basename(filepath)}")

    def _clear(self):
        self.chat.configure(state="normal"); self.chat.delete("1.0","end")
        self.chat.configure(state="disabled"); self.history.clear()
        self._add("sys","CHAT CLEARED — JARVIS READY")

    def _setstatus(self, msg): self.st_var.set(msg); self.sb_var.set(f"JARVIS  |  {msg}")
    def _toggle_fs(self, e=None): self.fs = not self.fs; self.root.attributes("-fullscreen", self.fs)
    def _exit_fs(self, e=None):
        if self.fs: self.fs = False; self.root.attributes("-fullscreen", False)

    def _show_help(self):
        win = tk.Toplevel(self.root); win.title("JARVIS v6.0 Help")
        win.configure(bg=BG_PANEL); win.geometry("820x780")
        txt = tk.Text(win, bg=BG_PANEL, fg=TEXT, font=("Courier",10), bd=0, padx=16, pady=12, wrap="word")
        sb2 = tk.Scrollbar(win, command=txt.yview); sb2.pack(side="right", fill="y")
        txt.pack(fill="both", expand=True); txt.configure(yscrollcommand=sb2.set)
        txt.insert("1.0", f"""
JARVIS v{VERSION} — COMMAND REFERENCE & NEW FEATURES
{'='*60}

★ NEW IN v6.0: DOCUMENT UPLOAD
  Press F4 or click "📎 UPLOAD" to load any document.
  Supported: PDF, DOCX, TXT, MD, CSV, XLSX, PY, JS, HTML, JSON,
             PNG, JPG, and most text/code files.

  After upload, JARVIS auto-summarizes it. Then ask:
    "what is this document about?"
    "summarize the key findings"
    "what does section 3 say?"
    "list all the data from the table"
    "translate this to Telugu"

  Commands:
    "list docs"           → see all loaded documents
    "use doc report.pdf"  → switch active document
    "remove doc old.txt"  → unload a document
    "clear docs"          → unload everything

★ NEW IN v6.0: REAL-TIME DATA
  STOCKS:
    "stock AAPL"          → Apple stock price
    "TSLA stock"          → Tesla stock
    "price of MSFT"       → Microsoft

  CRYPTO:
    "crypto BTC"          → Bitcoin price
    "ETH crypto"          → Ethereum
    "price of SOL"        → Solana

  CURRENCIES:
    "exchange rate USD to EUR"
    "exchange rate INR to USD"
    "how much is 100 USD in INR"

  NEWS:
    "news"                → Top headlines (BBC)
    "news tech"           → Tech news
    "news world"          → World news
    "news business"       → Business news
    "news sports"         → Sports

  WIKIPEDIA:
    "wiki quantum physics"
    "wikipedia Elon Musk"
    "define photosynthesis"

★ NEW IN v6.0: AUTO MODE
  Auto Web Search: When enabled (View menu), JARVIS auto-searches
  the web before answering factual/current questions.

  Auto Summarize: When a document is uploaded, JARVIS
  auto-summarizes it without you asking.

  Auto Reminder Check: Runs silently in background, pops up
  a notification when your reminder time hits.

CLASSIC COMMANDS:
  "search quantum physics"       → DuckDuckGo search
  "youtube lo-fi beats"          → YouTube search
  "weather in Mumbai"            → Live weather
  "what time is it"              → Current time
  "system status"                → CPU/RAM/Disk
  "disk usage"                   → All drives
  "running processes"            → Top processes
  "screenshot"                   → Save to Desktop
  "volume up / down / mute"      → Audio control
  "ping google.com"              → Network ping
  "dns google.com"               → DNS lookup
  "speed test"                   → Internet speed
  "open notepad"                 → Open any app
  "lock screen"                  → Lock PC
  "shutdown / restart"           → Power control
  "calculate sqrt(144)"          → Math
  "convert 100 km to miles"      → Unit conversion
  "convert 37 c to f"            → Temperature
  "note Buy milk"                → Save a note
  "task Fix bug #123"            → Add task
  "list tasks"                   → Show tasks
  "remind me in 30 minutes to take medicine"
  "set timer for 5 minutes"
  "copy hello world"             → Copy to clipboard

KEYBOARD SHORTCUTS:
  F1  → Help
  F2  → Notes & Tasks panel
  F3  → Export chat
  F4  → Upload document
  F5  → System dashboard
  F11 → Toggle fullscreen
  SPACE → Voice input
  ENTER → Send message
""")
        txt.configure(state="disabled")

# ── MAIN ──────────────────────────────────────────────────
if __name__ == "__main__":
    root = tk.Tk()
    root.configure(bg=BG_DEEP)
    try: root.iconbitmap("jarvis.ico")
    except: pass
    app = JARVIS(root)
    root.mainloop()
