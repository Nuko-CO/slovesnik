"""СӨЗ КӨПІРІ — Мост слов. ИИ-помощник по русскому языку для 5–6 классов казахских школ."""
import base64
import csv
import datetime
import hmac
import html
import importlib
import io
import json
import os
import random
import re
import sys

import requests
import streamlit as st
import streamlit.components.v1 as components
from streamlit_js_eval import streamlit_js_eval

import brain
import guard
import images
import kb
import originality
import progress as pr
import store as sto
from llm import LLMError


# После git pull сервер перезапускает только app.py, а импортированные модули остаются старыми в памяти —
# перечитываем те, чей файл изменился.
for _mod in (sys.modules["llm"], guard, kb, originality, brain, images, pr, sto):
    _mtime = os.path.getmtime(_mod.__file__)
    if getattr(_mod, "_loaded_mtime", None) != _mtime:
        importlib.reload(_mod)
        _mod._loaded_mtime = _mtime
LLMError = sys.modules["llm"].LLMError

st.set_page_config(page_title="СӨЗ КӨПІРІ — Мост слов", page_icon=":material/menu_book:", layout="wide",
                   initial_sidebar_state="expanded")

ss = st.session_state
ss.setdefault("page", "home")
ss.setdefault("started", False)
ss.setdefault("progress", pr.new())
ss.setdefault("user", "")
ss.setdefault("role", "")
ss.setdefault("logged", set())
ss.setdefault("cards", {})
ss.setdefault("drawn", {})
ss.setdefault("feedback", [])
ss.setdefault("ai_calls", 0)
AI_LIMIT = 80
DAILY_GOAL = 5
SESSION_KEY = "soz_kopiri_session"
BRIDGE = images.ROOT / "assets" / "bridge.jpg"

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded:opsz,wght,FILL,GRAD@24,400,0,0&display=block');
:root { --bg:#F8FAFC; --line:#E2E8F0; --ink:#0F172A; --text:#334155; --muted:#64748B; --navy:#0F172A; --navy2:#1E293B;
        --pri:#4F46E5; --pri2:#7C3AED; --pri-l:#EEF2FF; --green:#059669; --green-l:#ECFDF5; --amber:#B45309;
        --amber-l:#FFFBEB; --rose:#BE123C; --rose-l:#FFF1F2; --violet-l:#F5F3FF; --sky-l:#F0F9FF; }
html, body, [class*="css"], .stMarkdown, button, input, textarea, select { font-family:'Inter', sans-serif; }
.stApp { background:var(--bg); color:var(--text); }
header[data-testid="stHeader"] { background:transparent; }
[data-testid="stHeaderActionElements"], [data-testid="stToolbar"] { display:none; }
.stElementContainer:has(iframe[title*="streamlit_js_eval"]) { height:0; min-height:0; margin:0; overflow:hidden; position:absolute; }
.block-container { padding-top:2.2rem; max-width:1120px; }
.st-key-topbar { background:#fff; border:1px solid var(--line); border-radius:14px; padding:6px 10px; margin-bottom:14px; }
.st-key-topbar .stButton > button { min-height:2.3rem; }
h1, h2, h3, h4 { color:var(--ink); letter-spacing:-.015em; }
.mi { font-family:'Material Symbols Rounded'; font-weight:normal; font-style:normal; font-size:20px; line-height:1;
      display:inline-block; vertical-align:middle; -webkit-font-feature-settings:'liga'; font-feature-settings:'liga'; }

/* боковая панель как в приложениях: тёмная, линейные иконки, активный пункт подсвечен */
section[data-testid="stSidebar"] { background:var(--navy); min-width:264px !important; max-width:264px !important; }
section[data-testid="stSidebar"] > div { background:var(--navy); }
section[data-testid="stSidebar"] .stButton > button { background:transparent; border:none; color:#CBD5E1; justify-content:flex-start;
  min-height:2.6rem; padding:6px 14px; border-radius:12px; font-weight:500; box-shadow:none; }
section[data-testid="stSidebar"] .stButton > button:hover { background:var(--navy2); color:#fff; }
section[data-testid="stSidebar"] .stButton > button[kind="primary"] { background:linear-gradient(90deg,#4F46E5,#6D5DF5); color:#fff;
  box-shadow:0 6px 16px rgba(79,70,229,.35); }
section[data-testid="stSidebar"] .stButton > button > div { justify-content:flex-start; }
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] { gap:.25rem; }
.brand { display:flex; gap:12px; align-items:center; padding:4px 4px 16px; border-bottom:1px solid #1E293B; margin-bottom:10px; }
.brand .logo { width:44px; height:44px; border-radius:12px; background:linear-gradient(135deg,#4F46E5,#F59E0B);
  display:flex; align-items:center; justify-content:center; }
.brand b { color:#fff; font-size:1.05rem; letter-spacing:.02em; } .brand span { color:#94A3B8; font-size:.8rem; display:block; }
.side-foot { border-top:1px solid #1E293B; margin-top:14px; padding-top:12px; display:flex; align-items:center; gap:10px; }
.side-foot .av { width:34px; height:34px; border-radius:50%; background:#10B981; color:#fff; display:flex; align-items:center;
  justify-content:center; font-weight:700; }
.side-foot .n { color:#fff; font-weight:600; font-size:.9rem; } .side-foot .s { color:#94A3B8; font-size:.75rem; }
.xp { margin-left:auto; background:#3F3A1D; color:#FCD34D; border-radius:10px; padding:4px 10px; font-weight:700; font-size:.85rem; display:inline-flex; align-items:center; gap:4px; white-space:nowrap; }

/* заголовок страницы */
.crumbs { color:var(--muted); font-size:.85rem; font-weight:500; display:flex; flex-wrap:wrap; gap:6px; align-items:center; }
.crumbs i { font-style:normal; color:#CBD5E1; }
.ptitle { font-size:1.85rem; font-weight:800; color:var(--ink); margin:6px 0 2px; line-height:1.2; }
.psub { color:var(--muted); margin-bottom:12px; }
.phead { border-bottom:1px solid var(--line); padding-bottom:14px; margin-bottom:18px; }

.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
  border-radius:12px; min-height:2.75rem; font-weight:600; height:auto; }
.stButton > button[kind="secondary"], .stDownloadButton > button { border:1px solid var(--line); background:#fff; color:var(--ink); }
.stButton > button[kind="secondary"]:hover { border-color:#A5B4FC; color:var(--pri); background:var(--pri-l); }
.stButton > button p { white-space:normal; }
[data-testid="stTextInput"] input, textarea { border-radius:12px !important; background:#fff !important; }
[data-testid="stTextInput"] > div, [data-testid="stTextArea"] > div { border-radius:12px; }
[data-testid="stTabs"] button[role="tab"] p { font-weight:600; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius:16px; background:#fff; }
[role="radiogroup"] { gap:8px; }
[role="radiogroup"] > label { border:1px solid var(--line); border-radius:12px; padding:10px 14px; background:#fff; width:100%; margin:0; }
[role="radiogroup"] > label:has(input:checked) { border-color:var(--pri); background:var(--pri-l); }

.card { background:#fff; border:1px solid var(--line); border-radius:18px; padding:20px 22px; margin:6px 0 14px;
        box-shadow:0 1px 3px rgba(15,23,42,.04); }
.card h2 { margin:0; color:var(--ink); font-size:2rem; font-weight:800; }
figure.pic { margin:0; position:relative; }
figure.pic img { width:100%; border-radius:14px; display:block; aspect-ratio:4/3; object-fit:cover; }
figure.pic figcaption { position:absolute; right:8px; bottom:8px; background:rgba(15,23,42,.6); color:#fff; font-size:.68rem;
  padding:2px 8px; border-radius:8px; max-width:90%; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.noimg { aspect-ratio:4/3; border-radius:14px; background:linear-gradient(135deg,var(--pri-l),var(--violet-l)); display:flex;
  align-items:center; justify-content:center; color:#A5B4FC; } .noimg .mi { font-size:56px; }
.wc { display:grid; grid-template-columns:minmax(0,2fr) minmax(0,3fr); gap:24px; align-items:start; }
.muted { color:var(--muted); font-size:.92rem; }
.kz { background:var(--amber-l); border:1px solid #FDE68A; border-radius:10px; padding:6px 12px; display:inline-flex; gap:8px;
      align-items:center; margin:10px 0; color:#78350F; }
.kz .tag { background:#F59E0B; color:#fff; font-size:.7rem; font-weight:800; border-radius:6px; padding:1px 6px; letter-spacing:.04em; }
.chip { display:inline-block; border-radius:10px; padding:4px 11px; margin:3px 4px 3px 0; font-size:.88rem; font-weight:500;
        background:var(--pri-l); color:#3730A3; }
.chip.green { background:var(--green-l); color:#047857; } .chip.red { background:var(--rose-l); color:var(--rose); }
.chip.amber { background:var(--amber-l); color:var(--amber); } .chip.violet { background:var(--violet-l); color:#6D28D9; }
.example { background:var(--sky-l); border:1px solid #E0F2FE; border-radius:12px; padding:10px 14px; margin:6px 0; color:#0C4A6E; }
.badge { font-size:.78rem; border-radius:8px; padding:3px 9px; background:var(--green-l); color:#047857; font-weight:600;
         display:inline-flex; align-items:center; gap:4px; } .badge .mi { font-size:16px; }
.badge.ai { background:var(--amber-l); color:var(--amber); }
.note { font-size:.82rem; color:var(--muted); border-top:1px solid var(--line); margin-top:28px; padding-top:10px; }
.lbl { font-weight:600; color:var(--ink); }

.trio { display:grid; grid-template-columns:repeat(3, minmax(0,1fr)); gap:12px; margin:8px 0 12px; }
.trio > div { border-radius:16px; padding:14px 16px; border:1px solid; }
.trio .t { font-weight:700; font-size:.85rem; margin-bottom:6px; display:flex; align-items:center; gap:6px; }
.trio .bad { background:var(--rose-l); border-color:#FECDD3; color:#881337; }
.trio .bad .v { text-decoration:line-through; text-decoration-color:rgba(190,18,60,.45); }
.trio .ok { background:var(--green-l); border-color:#A7F3D0; color:#065F46; } .trio .ok .v { font-weight:700; }
.trio .why { background:var(--amber-l); border-color:#FDE68A; color:#78350F; }
.trio .v { font-size:1.05rem; }

.hero { position:relative; border-radius:22px; overflow:hidden; margin-bottom:18px; display:grid; grid-template-columns:1fr 1.15fr;
        background:linear-gradient(135deg,#0F172A 0%,#1E1B4B 60%,#312E81 100%); }
.hero .in { position:relative; z-index:1; padding:26px 28px; color:#fff; align-self:center; }
.hero img { width:100%; height:100%; object-fit:cover; display:block; min-height:260px; }
.hero .hi { display:inline-block; background:rgba(252,211,77,.15); color:#FCD34D; border-radius:999px; padding:4px 12px;
            font-weight:700; font-size:.85rem; margin-bottom:10px; }
.hero .mini { display:flex; gap:8px; flex-wrap:wrap; margin-top:14px; }
.hero .mini span { background:rgba(255,255,255,.1); border-radius:10px; padding:6px 10px; font-size:.82rem; color:#E2E8F0; }
.hero .mini b { color:#fff; font-size:1rem; margin-right:3px; }
.who { background:#fff; border:1px solid var(--line); border-radius:18px; padding:16px 18px; margin-top:8px; }
.hero h1 { color:#fff; margin:0; font-size:2.2rem; font-weight:800; line-height:1.1; }
.hero .sub { color:#FCD34D; font-weight:700; font-size:1.1rem; margin-top:6px; }
.hero p { color:#E2E8F0; margin:8px 0 0; }
.hero .cr { position:absolute; right:10px; bottom:8px; z-index:1; font-size:.68rem; color:#CBD5E1; }

.level { background:linear-gradient(120deg,#4F46E5,#7C3AED); color:#fff; border-radius:18px; padding:18px 22px; height:100%;
         box-shadow:0 10px 24px rgba(79,70,229,.25); }
.level .t { opacity:.85; font-size:.9rem; } .level .v { font-size:1.45rem; font-weight:800; margin:2px 0 10px; }
.bar { background:rgba(255,255,255,.25); border-radius:99px; height:9px; overflow:hidden; }
.bar > div { background:#FCD34D; height:100%; border-radius:99px; }
.bar.light { background:#E2E8F0; } .bar.light > div { background:#10B981; }
.goal { background:#fff; border:1px solid var(--line); border-radius:18px; padding:16px 20px; height:100%; }

.sec { background:#fff; border:1px solid var(--line); border-radius:18px; overflow:hidden; box-shadow:0 1px 3px rgba(15,23,42,.04); }
.sec .im { position:relative; } .sec img { width:100%; aspect-ratio:16/10; object-fit:cover; display:block; }
.sec img.art { aspect-ratio:12/5; }
.sec .ic { position:absolute; left:12px; bottom:-18px; width:40px; height:40px; border-radius:12px; display:flex;
  align-items:center; justify-content:center; color:#fff; box-shadow:0 6px 14px rgba(15,23,42,.2); }
.sec .b { padding:26px 16px 6px; } .sec .b b { font-size:1.05rem; color:var(--ink); }
.sec .b div { color:var(--muted); font-size:.9rem; margin-top:3px; min-height:2.6em; }
.st-key-aibtn .stButton > button { min-height:3.8rem; font-size:1.05rem; border-radius:16px; border:none; color:#fff;
  background:linear-gradient(90deg,#4F46E5,#7C3AED) !important; box-shadow:0 10px 24px rgba(79,70,229,.3); }

.stat { background:#fff; border:1px solid var(--line); border-radius:18px; padding:16px 18px; height:100%; display:flex; gap:14px; align-items:center; }
.stat .ic { width:46px; height:46px; border-radius:14px; display:flex; align-items:center; justify-content:center; }
.stat .n { font-size:1.7rem; font-weight:800; color:var(--ink); line-height:1; } .stat .l { color:var(--muted); font-size:.85rem; margin-top:4px; }
.ach { display:inline-flex; flex-direction:column; align-items:center; width:100px; margin:6px; text-align:center;
       font-size:.78rem; color:var(--text); vertical-align:top; }
.ach .m { width:56px; height:56px; border-radius:18px; display:flex; align-items:center; justify-content:center; margin-bottom:6px;
          background:linear-gradient(135deg,#FCD34D,#F59E0B); color:#fff; box-shadow:0 6px 14px rgba(245,158,11,.3); }
.ach .m .mi { font-size:28px; } .ach.off .m { background:#F1F5F9; color:#CBD5E1; box-shadow:none; }

.chatcard { background:#fff; border:1px solid var(--line); border-radius:18px; padding:14px 18px; display:flex; align-items:center; gap:12px; margin-bottom:10px; }
.chatcard .ic { width:42px; height:42px; border-radius:12px; background:linear-gradient(135deg,#4F46E5,#7C3AED); color:#fff;
  display:flex; align-items:center; justify-content:center; }
.chatcard .on { color:var(--green); font-size:.82rem; font-weight:600; } .chatcard .on:before { content:"●"; margin-right:5px; }
.bubble { background:#fff; border:1px solid var(--line); border-radius:16px; padding:14px 18px; color:var(--text); box-shadow:0 1px 3px rgba(15,23,42,.05); }
.st-key-quick .stButton > button { border-radius:10px; min-height:2.3rem; font-size:.88rem; font-weight:500; border:none; }
.st-key-quick [data-testid="stColumn"]:nth-child(1) button { background:var(--pri-l); color:#3730A3; }
.st-key-quick [data-testid="stColumn"]:nth-child(2) button { background:var(--green-l); color:#047857; }
.st-key-quick [data-testid="stColumn"]:nth-child(3) button { background:var(--amber-l); color:var(--amber); }
.st-key-quick [data-testid="stColumn"]:nth-child(4) button { background:var(--violet-l); color:#6D28D9; }
[data-testid="stChatMessage"] { background:#fff; border:1px solid var(--line); border-radius:16px; padding:12px 16px; }

/* мобильная версия: тёмная шапка + меню-пилюли с прокруткой вместо боковой панели */
.mhead, .st-key-mnav { display:none; }
@media (max-width: 760px) {
  section[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="stExpandSidebarButton"] { display:none !important; }
  header[data-testid="stHeader"] { display:none; }
  .block-container { padding:0 14px 2rem; }
  .mhead { display:flex; align-items:center; gap:10px; background:var(--navy); padding:14px 16px; margin:0 -14px; }
  .mhead b { color:#fff; } .mhead span { color:#94A3B8; font-size:.75rem; display:block; } .mhead .xp { margin-left:auto; }
  .st-key-mnav { display:block; background:#fff; border-bottom:1px solid var(--line); margin:0 -14px 12px; padding:8px 10px; }
  .st-key-mnav [data-testid="stHorizontalBlock"] { flex-wrap:nowrap; overflow-x:auto; gap:6px; scrollbar-width:none; }
  .st-key-mnav [data-testid="stColumn"] { min-width:max-content !important; flex:0 0 auto !important; width:auto !important; }
  .st-key-mnav .stButton > button { min-height:2.3rem; padding:2px 12px; border-radius:999px; font-size:.85rem; }
  .ptitle { font-size:1.45rem; } .hero h1 { font-size:1.6rem; } .hero .in { padding:20px; } .hero { grid-template-columns:1fr; }
  .hero img { min-height:0; aspect-ratio:4/3; order:-1; }
  .st-key-topbar [data-testid="stHorizontalBlock"] { flex-wrap:nowrap; gap:8px; }
  .st-key-topbar [data-testid="stColumn"] { min-width:0 !important; width:auto !important; }
  .st-key-topbar [data-testid="stColumn"]:nth-child(2) { display:none; }
  .st-key-topbar [data-testid="stColumn"]:not(:nth-child(2)) { flex:1 1 0 !important; }
  .card { padding:16px; } .card h2 { font-size:1.6rem; } .wc, .trio { grid-template-columns:1fr; }
  .sec img, .sec .noimg { aspect-ratio:auto; height:150px; } .sec img.art { height:auto; aspect-ratio:12/5; } .sec .b div { min-height:0; }
  [class*="st-key-stats"] [data-testid="stHorizontalBlock"] { flex-wrap:nowrap; gap:8px; }
  [class*="st-key-stats"] [data-testid="stColumn"] { min-width:0 !important; flex:1 1 0 !important; width:auto !important; }
  .stat { flex-direction:column; text-align:center; padding:12px 6px; gap:6px; } .stat .n { font-size:1.3rem; } .stat .l { font-size:.72rem; }
}
</style>""", unsafe_allow_html=True)


def mi(name, size=20, color=None):
    style = f"font-size:{size}px" + (f";color:{color}" if color else "")
    return f'<span class="mi" style="{style}">{name}</span>'


LOGO = mi("auto_stories", 26, "#fff")

# Көпір — персонаж-помощник, появляется на главной, в чате, в пустых состояниях и после проверок.
MASCOT = """<svg width="{w}" viewBox="0 0 120 120" role="img" aria-label="Көпір">
<line x1="60" y1="14" x2="60" y2="26" stroke="#4F46E5" stroke-width="4"/><circle cx="60" cy="11" r="6" fill="#F59E0B"/>
<rect x="22" y="26" width="76" height="56" rx="26" fill="#fff" stroke="#C7D2FE" stroke-width="3"/>
<rect x="32" y="38" width="56" height="32" rx="16" fill="#4F46E5"/>
<circle cx="48" cy="54" r="6" fill="#A5F3FC"/><circle cx="72" cy="54" r="6" fill="#A5F3FC"/>
<path d="M52 63 Q60 68 68 63" stroke="#A5F3FC" stroke-width="3" fill="none" stroke-linecap="round"/>
<rect x="14" y="46" width="10" height="18" rx="5" fill="#7C3AED"/><rect x="96" y="46" width="10" height="18" rx="5" fill="#7C3AED"/>
<rect x="34" y="84" width="52" height="28" rx="14" fill="#fff" stroke="#C7D2FE" stroke-width="3"/>
<path d="M46 96 H74" stroke="#F59E0B" stroke-width="4" stroke-linecap="round"/></svg>"""

esc = html.escape


# ---------- учётные записи и хранение прогресса ----------

def secret(name, default=""):
    try:
        return st.secrets.get(name, default)
    except Exception:
        return os.environ.get(name, default)


@st.cache_resource(show_spinner="Загружаем данные учеников…")
def get_store():
    """Одно хранилище на весь сервер: его видят все сессии, в том числе админ-панель."""
    token, repo = secret("DATA_GITHUB_TOKEN"), secret("DATA_GITHUB_REPO")
    local = sto.LocalBackend(images.ROOT / "data")
    if not (token and repo):
        return sto.Store(local)
    try:
        return sto.Store(sto.GitHubBackend(repo, token))
    except (sto.StoreError, requests.RequestException) as e:
        # сайт не должен падать для учеников — работаем во временном хранилище, админ видит причину
        local.label += f" (GitHub недоступен: {e}; после исправления — Reboot app)"
        return sto.Store(local)


DB = get_store()
if type(DB) is not sto.Store:
    DB.__class__ = sto.Store
ADMIN_LOGIN = secret("ADMIN_LOGIN", "admin").lower()


def admin_token():
    """Токен «запомнить меня» для админа меняется вместе с паролем из секретов."""
    return hmac.new(secret("ADMIN_PASSWORD").encode(), b"soz-kopiri-admin", "sha256").hexdigest()


def is_admin(login, password):
    return bool(secret("ADMIN_PASSWORD")) and login == ADMIN_LOGIN and hmac.compare_digest(
        password.encode(), secret("ADMIN_PASSWORD").encode())


def load_session():
    """Вход без пароля, если ученик раньше отметил «Запомнить меня» в этом браузере."""
    if ss.get("ls_loaded"):
        return
    raw = streamlit_js_eval(js_expressions=f"JSON.stringify(localStorage.getItem('{SESSION_KEY}'))", key="ls_load")
    if raw is None:
        return
    ss.ls_loaded = True
    login, _, token = (json.loads(raw) or "").partition(":")
    ss.ls_value = ss.ls_written = json.loads(raw)
    if login == ADMIN_LOGIN and secret("ADMIN_PASSWORD") and hmac.compare_digest(token, admin_token()):
        log_in_admin()
    elif DB.check_session(login, token):
        log_in(login, token)


def sync_session():
    """Записывает в localStorage токен входа (или стирает его после выхода)."""
    value = ss.get("ls_value")
    if not ss.get("ls_loaded") or value == ss.get("ls_written"):
        return
    js = (f"localStorage.setItem('{SESSION_KEY}', {json.dumps(value)})" if value
          else f"localStorage.removeItem('{SESSION_KEY}')")
    streamlit_js_eval(js_expressions=js, key=f"ls_sync_{hash(value)}_{random.random()}")
    ss.ls_written = value


def log_in(login, token=None):
    user = DB.user(login)
    ss.update(user=login, role="student", token=token, started=True, page="home")
    ss.progress = DB.progress(login) or pr.profile(user["name"], user["grade"])
    ss.progress.update(name=user["name"], grade=user["grade"])


def log_in_admin():
    ss.update(user=ADMIN_LOGIN, role="admin", token=None, started=True, page="admin",
              progress=pr.profile("Администратор", ""))


def log_out():
    """Выход: прогресс уже в хранилище, а из браузера убираем токен входа и следы сессии."""
    save_progress()
    if ss.role == "student":
        DB.drop_session(ss.user, ss.get("token"))
    for k in ("chat", "hist", "cards", "drawn", "token"):
        ss.pop(k, None)
    ss.update(user="", role="", progress=pr.new(), started=False, page="home", logged=set(), ls_value=None)


def save_progress():
    if ss.role == "student":
        DB.save_progress(ss.user, ss.progress)


def log_prompt(text, blocked=""):
    """Каждый запрос ученика попадает в журнал, который видит админ (повторы в одной сессии — один раз)."""
    text = (text or "").strip()
    if ss.role != "student" or not text or (ss.page, text) in ss.logged:
        return
    ss.logged.add((ss.page, text))
    DB.log_prompt(ss.user, ss.page, text, blocked)


load_session()
P = ss.progress


# ---------- общие компоненты ----------

@st.cache_data(show_spinner=False)
def b64(path):
    return base64.b64encode(path.read_bytes()).decode()


def src(path):
    return f"data:image/jpeg;base64,{b64(path)}"


def visual(path, alt):
    """Фото с подписью автора; если картинки нет — аккуратная заглушка-иконка."""
    if not path:
        return f'<div class="noimg">{mi("image", 56)}</div>'
    cap = images.credit(path)
    return (f'<figure class="pic"><img src="{src(path)}" alt="{esc(alt)}">'
            f'{f"<figcaption>{esc(cap)}</figcaption>" if cap else ""}</figure>')


def go(page, **values):
    """Переход с запоминанием истории, чтобы кнопка «Назад» возвращала туда, откуда пришёл."""
    if page != ss.page:
        ss.hist = (ss.get("hist", []) + [ss.page])[-30:]
    ss.page = page
    for k, v in values.items():
        ss[k] = v


def go_back():
    if ss.page == "phrases" and ss.get("phrase_open"):
        ss.pop("phrase_open")
        return
    hist = ss.get("hist", [])
    ss.page = hist.pop() if hist else "home"
    ss.hist = hist


def ai(fn, *args, spinner="Көпір думает…", **kw):
    """Единая точка вызова ИИ: лимит, индикатор ожидания, понятная ошибка."""
    if ss.ai_calls >= AI_LIMIT:
        st.warning("На сегодня запросов к ИИ достаточно. Отдохни и повтори слова в разделе «Мой маршрут».")
        return None
    try:
        with st.spinner(spinner):
            ss.ai_calls += 1
            return fn(*args, **kw)
    except LLMError as e:
        st.error(str(e))
        return None


def safe_input(text):
    err = guard.check(text)
    log_prompt(text, err or "")
    if err:
        st.warning(err)
    return err is None


def original_enough(text, section, task, extra=()):
    """Антиплагиат до проверки ИИ: почти дословная копия не проверяется и не приносит баллов."""
    others = [("ответом другого ученика", t, who) for who, t in DB.works_of_others(ss.user)] if ss.role == "student" else []
    res = originality.check(text, [(label, t, "") for label, t in extra] + others, allowed=task)
    if ss.role == "student":
        DB.log_work(ss.user, section, task, text, res)
    kind = originality.verdict(res["score"])
    if kind == "copy":
        st.warning(f"Ответ почти дословно совпадает с {res['source']}. Напиши своими словами — "
                   "так слово запомнится лучше, и за ответ будут баллы.", icon=":material/content_copy:")
        return False
    if kind == "similar":
        st.info(f"Часть ответа совпадает с {res['source']} ({round(res['score'] * 100)} %). "
                "Попробуй в следующий раз сказать по-своему.", icon=":material/content_copy:")
    return True


def msg_actions(text):
    """Под ответом ИИ: «Копировать» и «Слушать», как в чатах-ассистентах."""
    components.html(f"""<style>@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded&display=block');
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@500&display=swap');
body{{margin:0;font-family:Inter,sans-serif}} button{{background:none;border:none;color:#64748B;font-size:13px;cursor:pointer;
display:inline-flex;align-items:center;gap:4px;padding:4px 8px;border-radius:8px;font-family:Inter,sans-serif}}
button:hover{{background:#EEF2FF;color:#4F46E5}} span{{font-family:'Material Symbols Rounded';font-size:17px}}</style>
<button id="c"><span>content_copy</span>Копировать</button><button id="l"><span>volume_up</span>Слушать</button>
<script>const t={json.dumps(text)};
document.getElementById('c').onclick=e=>{{navigator.clipboard.writeText(t);e.currentTarget.lastChild.textContent='Скопировано';}};
document.getElementById('l').onclick=()=>{{const u=new SpeechSynthesisUtterance(t.replace(/[*_#>`]/g,''));u.lang='ru-RU';u.rate=.9;
speechSynthesis.cancel();speechSynthesis.speak(u);}};</script>""", height=34)


def speak(text):
    """Озвучивание голосом браузера (русский), без отправки данных на сервер."""
    components.html(f"""<style>@import url('https://fonts.googleapis.com/css2?family=Material+Symbols+Rounded&display=block');
body{{margin:0}} button{{width:44px;height:44px;border-radius:12px;border:none;background:#4F46E5;color:#fff;cursor:pointer;
display:flex;align-items:center;justify-content:center;box-shadow:0 6px 14px rgba(79,70,229,.3)}}
span{{font-family:'Material Symbols Rounded';font-size:24px}}</style>
<button id="b" title="Послушать произношение"><span>volume_up</span></button>
<script>document.getElementById('b').onclick=()=>{{const u=new SpeechSynthesisUtterance({json.dumps(text)});
u.lang='ru-RU';u.rate=.85;speechSynthesis.cancel();speechSynthesis.speak(u);}};</script>""", height=50)


def feedback(key, section):
    """Оценка ответа ИИ учеником: собирается для анализа качества."""
    done = ss.get("fb_" + key)
    c1, c2, c3 = st.columns([1, 1, 6])
    if done:
        c3.caption("Спасибо за оценку!")
        return
    if c1.button("", icon=":material/thumb_up:", key="up_" + key, help="Ответ понятный и верный"):
        ss.feedback.append({"section": section, "rating": 1, "item": key[:60]})
        ss["fb_" + key] = "up"
        st.rerun()
    if c2.button("", icon=":material/thumb_down:", key="down_" + key, help="Есть ошибка или непонятно"):
        ss.feedback.append({"section": section, "rating": 0, "item": key[:60]})
        ss["fb_" + key] = "down"
        st.rerun()


def chips(items, cls=""):
    return "".join(f'<span class="chip {cls}">{esc(i)}</span>' for i in items) or '<span class="muted">—</span>'


def kz_html(text, label="Қазақша"):
    return f'<div class="kz"><span class="tag">ҚАЗ</span>{esc(label)}: <b>{esc(text)}</b></div>'


def page_head(title, sub="", crumbs=("5–6 класс", "Русский язык")):
    cr = " <i>·</i> ".join(esc(c) for c in crumbs)
    st.markdown(f'<div class="phead"><div class="crumbs">{cr}</div><div class="ptitle">{esc(title)}</div>'
                f'{f"<div class=psub>{esc(sub)}</div>" if sub else ""}</div>', unsafe_allow_html=True)


def mascot_says(text, w=80):
    c1, c2 = st.columns([1, 7], vertical_alignment="center")
    c1.markdown(MASCOT.format(w=w), unsafe_allow_html=True)
    c2.markdown(f'<div class="bubble">{text}</div>', unsafe_allow_html=True)


def word_card_html(c, source, picture=None):
    badge = (f'<span class="badge">{mi("verified", 16)}из проверенной базы</span>' if source == "base"
             else f'<span class="badge ai">{mi("auto_awesome", 16)}создано ИИ — сверь с учителем</span>')
    extra = "".join(f'<div class="example"><span class="lbl">Ещё пример:</span> <i>{esc(e)}</i></div>'
                    for e in ss.get("ex_" + c["word"], []))
    return f"""<div class="card wc">{visual(picture, c['word'])}<div>
<span class="chip violet">{esc(c['pos'])}</span><h2>{esc(c['word'].capitalize())}</h2>
{kz_html(c['kz'])}
<p style="font-size:1.08rem;margin:6px 0"><span class="lbl">Простыми словами:</span> {esc(c['simple'])}</p>
<div class="example"><span class="lbl">Пример:</span> <i>{esc(c['example'])}</i></div>{extra}
<p style="margin-top:12px;line-height:2"><span class="lbl">Синонимы:</span> {chips(c.get('syn', []), 'green')}<br>
<span class="lbl">Антонимы:</span> {chips(c.get('ant', []), 'red')}<br>
<span class="lbl">Словосочетания:</span> {chips(c.get('coll', []))}</p>{badge}</div></div>"""


def options_quiz(key, questions, on_done, explain=None):
    """questions: [(текст, варианты, верный)]. on_done(results) вызывается один раз после проверки."""
    done = ss.get(key + "_done")
    with st.form(key + "_form", border=False):
        for i, (q, opts, _) in enumerate(questions):
            st.markdown(f"**{q}**" if len(questions) == 1 else f"**Вопрос {i + 1} из {len(questions)}. {q}**")
            st.radio("ответ", opts, index=None, key=f"{key}_{i}", label_visibility="collapsed", disabled=bool(done))
        sent = st.form_submit_button("Ответить", type="primary", disabled=bool(done), width="stretch")
    if sent:
        results = [ss.get(f"{key}_{i}") == right for i, (_, _, right) in enumerate(questions)]
        ss[key + "_done"] = results
        on_done(results)
        st.rerun()
    if done:
        for (q, _, right), ok in zip(questions, done):
            (st.success if ok else st.error)(("Верно: " if ok else "Правильный ответ: ") + right)
        if explain:
            st.info(explain, icon=":material/lightbulb:")
        n = sum(done)
        if len(done) > 1:
            st.metric("Результат", f"{n} из {len(done)}")
        if n == len(done):
            st.balloons()


def reset(prefix):
    for k in [k for k in ss if k.startswith(prefix)]:
        del ss[k]


def trio(wrong, right, why):
    st.markdown(f"""<div class="trio"><div class="bad"><div class="t">{mi("close", 18)}Неправильно</div><div class="v">{esc(wrong)}</div></div>
<div class="ok"><div class="t">{mi("check_circle", 18)}Правильно</div><div class="v">{esc(right)}</div></div>
<div class="why"><div class="t">{mi("lightbulb", 18)}Почему так?</div>{why}</div></div>""", unsafe_allow_html=True)


def why_html(errors):
    return "".join(f'<div style="margin-bottom:6px"><b>{esc(e["wrong"])} → {esc(e.get("right", ""))}</b>'
                   f'{" · " + esc(e["rule"]) if e.get("rule") else ""}<br>{esc(e.get("why", ""))}'
                   f'{"<br><b>ҚАЗ:</b> " + esc(e["kz"]) if e.get("kz") else ""}</div>' for e in errors)


def render_check(res, original):
    """Результат проверки: что получилось, ошибки (три блока), исправленный вариант, упражнение."""
    stars = "".join(mi("star", 26, "#F59E0B" if i < res["score"] else "#E2E8F0") for i in range(5))
    st.markdown(f'<div style="margin:6px 0">{stars} <span class="muted">{res["score"]} из 5</span></div>',
                unsafe_allow_html=True)
    if res.get("praise"):
        st.success("Что получилось: " + res["praise"], icon=":material/thumb_up:")
    if res["errors"]:
        trio(original, res.get("corrected", ""), why_html(res["errors"]))
    else:
        mascot_says("<b>Ошибок не найдено!</b> Так держать.", 64)
    if res.get("tip"):
        st.info("Совет: " + res["tip"], icon=":material/tips_and_updates:")
    pr_ = res.get("practice") or {}
    if pr_.get("task"):
        st.markdown(f"**:material/fitness_center: Закрепим правило:** {pr_['task']}")
        with st.expander("Показать ответ"):
            st.write(pr_.get("answer", ""))


def draw_word(word, meaning=""):
    """Генерация картинки ИИ: сцена от Gemini → рисунок Pollinations. Возвращает байты или None."""
    scene, err = brain.picture_scene(word, meaning)
    if err:
        st.warning(err)
        return None
    return images.draw(scene, seed=random.randint(1, 10**6), retries=1)


def draw_block(word, meaning, key):
    if st.button("Нарисовать картинку с ИИ", key=key, icon=":material/palette:"):
        data = ai(draw_word, word, meaning, spinner="Художник рисует… это может занять до минуты")
        if data:
            ss.drawn[word] = data
    if word in ss.drawn:
        st.image(ss.drawn[word], width="stretch",
                 caption="Картинку нарисовал ИИ — она может быть неточной. Похоже на значение слова?")


def today_words():
    start = datetime.datetime.combine(datetime.date.today(), datetime.time()).timestamp()
    return sum(1 for s in P["words"].values() if s["last"] >= start)


def level_box():
    name, nxt = pr.level(P)
    cur = max(need for need, _ in pr.LEVELS if P["xp"] >= need)
    share = (P["xp"] - cur) / (nxt[0] - cur) if nxt else 1.0
    caption = f"{P['xp']} / {nxt[0]} XP до уровня «{nxt[1].split(' · ')[0]}»" if nxt else f"{P['xp']} XP · высший уровень"
    return name, share, caption


def search_box(key, placeholder, button, value=""):
    with st.form(key, border=False):
        c1, c2 = st.columns([5, 1])
        q = c1.text_input(placeholder, value=value, placeholder=placeholder, label_visibility="collapsed")
        sent = c2.form_submit_button(button, type="primary", width="stretch", icon=":material/search:")
    return q.strip() if sent else None


# ---------- разделы ----------

SECTIONS = [("dict", "translate", "#4F46E5", "Умный словарь", "Перевод, толкование, примеры и упражнения", "w_47"),
            ("phrases", "extension", "#059669", "Мир фразеологизмов", "Устойчивые выражения с казахскими пояснениями", "p_12"),
            ("mistakes", "spellcheck", "#E11D48", "Не переводи дословно", "Найди ошибку и узнай, почему так нельзя", "w_33"),
            ("pictures", "photo_library", "#F59E0B", "Слово в картинке", "Визуальный словарь по темам", "w_34"),
            ("speech", "record_voice_over", "#7C3AED", "Собери свою речь", "От предложения до рассказа", "s_1"),
            ("route", "trending_up", "#0EA5E9", "Мой словарный маршрут", "Прогресс, личный словарь, награды", "w_31")]


def remember(login, token):
    ss.ls_value = f"{login}:{token}" if token else None


def sign_in_form():
    with st.form("signin", border=True):
        login = st.text_input("Логин", max_chars=20, placeholder="Например: aigerim5")
        password = st.text_input("Пароль", type="password", max_chars=64)
        keep = st.checkbox("Запомнить меня на этом устройстве", value=True)
        sent = st.form_submit_button("Войти", type="primary", width="stretch", icon=":material/login:")
    if not sent:
        return
    if ss.get("fail_until", 0) > datetime.datetime.now().timestamp():
        st.error("Слишком много неудачных попыток. Подожди полминуты.")
        return
    login = login.strip().lower()
    if is_admin(login, password):
        log_in_admin()
        remember(login, admin_token() if keep else None)
    elif DB.check_password(login, password):
        log_in(login, DB.new_session(login) if keep else None)
        remember(login, ss.token)
    else:
        ss.fails = ss.get("fails", 0) + 1
        if ss.fails >= 5:
            ss.fails, ss.fail_until = 0, datetime.datetime.now().timestamp() + 30
        st.error("Неверный логин или пароль.")
        return
    st.rerun()


def sign_up_form():
    with st.form("signup", border=True):
        name = st.text_input("Как тебя зовут?", placeholder="Например: Айгерим", max_chars=30)
        grade = st.radio("Класс", pr.GRADES, horizontal=True)
        login = st.text_input("Придумай логин", max_chars=20, placeholder="латиница и цифры, например aigerim5")
        c1, c2 = st.columns(2)
        password = c1.text_input("Пароль", type="password", max_chars=64, help="Не меньше 6 символов")
        again = c2.text_input("Повтори пароль", type="password", max_chars=64)
        keep = st.checkbox("Запомнить меня на этом устройстве", value=True, key="keep_up")
        sent = st.form_submit_button("Зарегистрироваться", type="primary", width="stretch",
                                     icon=":material/arrow_forward:")
    if not sent:
        return
    clean, login = pr.clean_name(name), sto.clean_login(login)
    if not clean:
        st.error("Напиши только имя буквами, например «Айгерим» или «Нұрислам».")
    elif not login or login == ADMIN_LOGIN:
        st.error("Логин — от 3 до 20 латинских букв, цифр или «_», например aigerim5.")
    elif len(password) < 6:
        st.error("Пароль должен быть не короче 6 символов.")
    elif password != again:
        st.error("Пароли не совпадают.")
    elif err := DB.register(login, password, clean, grade):
        st.error(err)
    else:
        log_in(login, DB.new_session(login) if keep else None)
        remember(login, ss.token)
        st.rerun()


def page_welcome():
    hero = BRIDGE
    c1, c2 = st.columns([1, 1], vertical_alignment="center", gap="large")
    with c1:
        st.markdown(f"""<div class="brand" style="border:none"><div class="logo" style="width:56px;height:56px">{mi("auto_stories", 32, "#fff")}</div>
<div><b style="color:#0F172A;font-size:1.6rem">СӨЗ КӨПІРІ</b><span style="font-size:.95rem">Мост слов</span></div></div>
<div style="font-size:2.4rem;font-weight:800;color:#0F172A;line-height:1.1;margin:10px 0">Русский<br>без барьеров</div>
<p style="color:#475569;font-size:1.05rem;max-width:440px">Незнакомое слово → понятное объяснение → пример → упражнение →
своя речь. Для учеников 5–6 классов казахских школ. Помогает ИИ-помощник Көпір.</p>""", unsafe_allow_html=True)
        t_in, t_up = st.tabs([":material/login: Вход", ":material/person_add: Регистрация"])
        with t_in:
            sign_in_form()
        with t_up:
            sign_up_form()
        st.caption("Фамилия, телефон и адрес не нужны. Прогресс и запросы сохраняются на сервере, "
                   "их видит учитель. Забыл пароль — попроси учителя задать новый.")
    with c2:
        st.markdown(visual(hero, "Мост слов"), unsafe_allow_html=True)


def page_home():
    mini = [(P["xp"], "XP"), (len(P["words"]), "слов изучено"), (len(pr.mastered(P)), "освоено"),
            (len(pr.achievements(P)), "наград")]
    st.markdown(f"""<div class="hero"><div class="in"><div class="hi">Сәлем, {esc(P["name"] or "друг")}!</div>
<h1>СӨЗ КӨПІРІ — Мост слов</h1>
<div class="sub">Русский без барьеров</div>
<p>Узнавай новые русские слова, понимай фразеологизмы, исправляй ошибки и учись говорить сам.
ИИ-помощник Көпір объяснит простыми словами и подскажет по-казахски.</p>
<div class="mini">{"".join(f"<span><b>{n}</b>{t}</span>" for n, t in mini)}</div></div>
<img src="{src(BRIDGE)}" alt="Мост слов"></div>""", unsafe_allow_html=True)

    st.markdown("#### Какое слово ты хочешь узнать?")
    q = search_box("home_search", "Например: отважный, забота, бить баклуши", "Найти")
    if q and safe_input(q):
        intent = brain.route(q)
        if intent in ("word", "phrase") and not kb.find_phrase(q):
            go("dict", dict_query=q)
        elif intent == "phrase":
            go("phrases", phrase_open=kb.find_phrase(q)["phrase"])
        elif intent in ("mistake", "check"):
            go("mistakes", mist_query=q, mist_auto=True)
            ss.pop("mist_ai", None)
        else:
            go("chat", chat_pending=q)
        st.toast(brain.INTENTS[intent])
        st.rerun()

    name, share, caption = level_box()
    done = today_words()
    c1, c2 = st.columns([3, 2])
    c1.markdown(f"""<div class="level"><div class="t">Твой уровень</div><div class="v">{esc(name)}</div>
<div class="bar"><div style="width:{share * 100:.0f}%"></div></div>
<div class="t" style="margin-top:6px">{esc(caption)}</div></div>""", unsafe_allow_html=True)
    c2.markdown(f"""<div class="goal"><b>{mi("flag", 20, "#059669")} Цель на сегодня</b><div class="muted" style="margin:4px 0 10px">
Изучи {DAILY_GOAL} новых слов · {min(done, DAILY_GOAL)} / {DAILY_GOAL}</div>
<div class="bar light"><div style="width:{min(done / DAILY_GOAL, 1) * 100:.0f}%"></div></div></div>""",
                unsafe_allow_html=True)

    st.markdown("#### Разделы")
    for row in range(0, len(SECTIONS), 3):
        for col, (pid, icon, color, title, desc, pic) in zip(st.columns(3), SECTIONS[row:row + 3]):
            path = images.ROOT / "assets" / "sections" / f"{pid}.jpg"
            path = path if path.exists() else images.asset(pic)
            img = f'<img class="art" src="{src(path)}" alt="{esc(title)}">' if path else '<div class="noimg" style="aspect-ratio:12/5"></div>'
            col.markdown(f'<div class="sec"><div class="im">{img}<div class="ic" style="background:{color}">{mi(icon, 22, "#fff")}</div></div>'
                         f'<div class="b"><b>{esc(title)}</b><div>{esc(desc)}</div></div></div>', unsafe_allow_html=True)
            col.button("Открыть", key="sec_" + pid, width="stretch", on_click=go, args=(pid,),
                       icon=":material/arrow_forward:")
    st.write("")
    with st.container(key="aibtn"):
        st.button("ИИ-помощник Көпір — спроси что угодно о русском языке", width="stretch", on_click=go,
                  args=("chat",), icon=":material/smart_toy:")

    rep = pr.to_repeat(P, 4)
    if rep:
        st.markdown("#### Повтори")
        for col, w in zip(st.columns(len(rep)), rep):
            col.button(w, key="hrep_" + w, width="stretch", on_click=go, args=("dict",), kwargs={"dict_query": w},
                       icon=":material/replay:")


def dict_quiz_questions(card):
    others = [w for w in kb.WORDS if w["word"] != card["word"]]
    rnd = random.Random(card["word"])
    pool = rnd.sample(others, 3)
    same_pos = [w for w in others if w["pos"].split(",")[0] == card["pos"].split(",")[0]]
    fill_pool = rnd.sample(same_pos, 3) if len(same_pos) >= 3 else pool
    stem = card["word"][:-2] if len(card["word"]) > 5 else card["word"][:-1]
    gap = " ".join("_____" if t.lower().startswith(stem.lower()) else t for t in card["example"].split())

    def shuffled(right, wrong):
        opts = [right] + wrong
        rnd.shuffle(opts)
        return opts

    qs = [(f"Что значит «{card['word']}»?", shuffled(card["simple"], [w["simple"] for w in pool]), card["simple"]),
          (f"Как по-казахски «{card['word']}»?", shuffled(card["kz"], [w["kz"] for w in pool]), card["kz"])]
    if "_____" in gap:
        qs.append((f"Какое слово пропущено? «{gap}»", shuffled(card["word"], [w["word"] for w in fill_pool]),
                   card["word"]))
    return qs


def page_dictionary():
    page_head("Умный словарь", "Незнакомое слово → значение → пример → упражнение → своё предложение")
    q = search_box("dict_form", "Введи любое русское слово", "Найти", ss.get("dict_query", ""))
    if q is not None:
        ss.dict_query = q
    with st.expander(f"Слова из проверенной базы ({len(kb.WORDS)})", icon=":material/list:"):
        st.markdown(chips(sorted(w["word"] for w in kb.WORDS)), unsafe_allow_html=True)
    query = ss.get("dict_query", "").strip()
    if not query:
        mascot_says("Напиши слово — например, <b>отважный</b>, <b>забота</b> или <b>любопытный</b>. "
                    "Если слова нет в нашей базе, карточку составит ИИ.")
        return
    if not safe_input(query):
        return

    key = kb.norm(query)
    if key not in ss.cards:
        base = kb.find_word(query)
        if base:
            ss.cards[key] = (base, "base")
        else:
            res = ai(brain.word_card, query)
            if not res:
                return
            card, err = res
            if err:
                st.warning(err)
                return
            ss.cards[key] = (card, "ai")
        pr.see_word(P, ss.cards[key][0]["word"])
    card, source = ss.cards[key]
    word = card["word"]
    picture = images.ready(word) if source == "base" else None
    c1, c2 = st.columns([14, 1])
    c1.markdown(word_card_html(card, source, picture), unsafe_allow_html=True)
    with c2:
        speak(f"{word}. {card['example']}")

    mode_key = "dmode_" + key
    saved = word in P["saved"]
    b = st.columns(4)
    if b[0].button("Объясни проще", width="stretch", icon=":material/auto_fix_high:"):
        ss[mode_key] = "simple"
        if not ss.get("simple_" + key):
            ss["simple_" + key] = ai(brain.simpler, card)
    if b[1].button("Другой пример", width="stretch", icon=":material/autorenew:"):
        ex = ai(brain.another_example, card, ss.get("ex_" + word, []))
        if ex:
            ss.setdefault("ex_" + word, []).append(ex)
            st.rerun()
    if b[2].button("Проверь себя", width="stretch", icon=":material/quiz:"):
        ss[mode_key] = "quiz"
    if b[3].button("В моём словаре" if saved else "Добавить в мой словарь", width="stretch", disabled=saved,
                   type="secondary" if saved else "primary", icon=":material/bookmark_added:" if saved else ":material/bookmark_add:"):
        pr.save_word(P, word)
        st.toast(f"«{word}» добавлено в твой словарь", icon=":material/bookmark_added:")
        st.rerun()

    mode = ss.get(mode_key)
    if mode == "simple" and ss.get("simple_" + key):
        with st.container(border=True):
            st.markdown("**:material/auto_fix_high: Ещё проще:**")
            st.write(ss["simple_" + key])
            feedback("simple_" + key, "словарь")
    if mode == "quiz":
        with st.container(border=True):
            qkey = "dq_" + key
            options_quiz(qkey, dict_quiz_questions(card), lambda r: pr.answer_word(P, word, all(r)))
            if ss.get(qkey + "_done") and st.button("Пройти ещё раз", icon=":material/replay:"):
                reset(qkey)
                st.rerun()

    with st.expander("Составь своё предложение — ИИ проверит", icon=":material/edit_note:"):
        text = st.text_area("Предложение", key="mine_" + key, label_visibility="collapsed", height=80,
                            placeholder=f"Предложение со словом «{word}»")
        task = f"Составить предложение со словом «{word}»"
        shown = [(f"примером к слову «{word}»", e) for e in [card["example"], *ss.get("ex_" + word, [])]]
        if (st.button("Проверить предложение", type="primary", key="mine_btn") and safe_input(text)
                and original_enough(text, "dictionary", task, shown)):
            res = ai(brain.check_text, text, task=task, word=word)
            if res:
                ss["mine_res_" + key] = (text, res)
                pr.answer_word(P, word, res["score"] >= 4)
                pr.exercise(P, "dictionary", res["score"], 5, word, [e.get("rule", "") for e in res["errors"]])
        if ss.get("mine_res_" + key):
            render_check(ss["mine_res_" + key][1], ss["mine_res_" + key][0])
            feedback("mine_" + key, "словарь")
    with st.expander("Нарисуй картинку к слову (ИИ)", icon=":material/palette:"):
        st.caption("Дополнительная функция: если художник занят, остальное работает как обычно.")
        draw_block(word, card["simple"], "draw_dict")


def phrase_detail(name):
    p = kb.PHRASE_INDEX[name]
    picture = images.ready(name)
    c1, c2 = st.columns([14, 1])
    c1.markdown(f"""<div class="card wc">{visual(picture, name)}<div>
<span class="chip green">{esc(kb.PHRASE_CAT[name])}</span><h2>{esc(p['phrase'].capitalize())}</h2>
<p style="font-size:1.08rem;margin:8px 0"><span class="lbl">Значение:</span> {esc(p['meaning'])}</p>
{kz_html(p['kz'])}
<div class="example"><span class="lbl">Пример:</span> <i>{esc(p['example'])}</i></div>
<span class="badge">{mi("verified", 16)}из проверенной базы</span></div></div>""", unsafe_allow_html=True)
    with c2:
        speak(f"{p['phrase']}. {p['example']}")
    if name not in P["phrases"]:
        P["phrases"][name] = {"ok": 0, "bad": 0}

    t1, t2 = st.tabs([":material/quiz: Проверь себя", ":material/edit_note: Моё предложение"])
    with t1:
        rnd = random.Random(name)
        others = rnd.sample([x for x in kb.PHRASES if x["phrase"] != name], 2)
        opts = [p["meaning"]] + [o["meaning"] for o in others]
        rnd.shuffle(opts)
        options_quiz("pq_" + name, [(f"Что значит «{name}»?", opts, p["meaning"])],
                     lambda r: (pr.answer_phrase(P, name, r[0]),
                                pr.exercise(P, "phrase_quiz", int(r[0]), 1, name)),
                     explain=f"«{p['phrase'].capitalize()}» значит «{p['meaning']}». Например: {p['example']}")
        if ss.get("pq_" + name + "_done") and st.button("Ещё раз", key="pq_again", icon=":material/replay:"):
            reset("pq_" + name)
            st.rerun()
    with t2:
        st.write(f"Придумай ситуацию и составь предложение с выражением **«{name}»**.")
        text = st.text_area("Предложение", key="ph_" + name, label_visibility="collapsed", height=80)
        if (st.button("Проверить", type="primary", key="ph_btn") and safe_input(text)
                and original_enough(text, "phrases", f"Составить предложение с фразеологизмом «{name}»")):
            res = ai(brain.check_text, text, task=f"Составить предложение с фразеологизмом «{name}» "
                                                  f"(значение: {p['meaning']}) и употребить его к месту")
            if res:
                ss["ph_res_" + name] = (text, res)
                pr.answer_phrase(P, name, res["score"] >= 4)
                pr.exercise(P, "phrases", res["score"], 5, name, [e.get("rule", "") for e in res["errors"]])
        if ss.get("ph_res_" + name):
            render_check(*reversed(ss["ph_res_" + name]))
            feedback("ph_" + name, "фразеологизмы")


def page_phrases():
    page_head("Мир фразеологизмов", "Устойчивые выражения нельзя переводить по словам — их значение нужно запомнить целиком.")
    if ss.get("phrase_open"):
        st.button("Все выражения", icon=":material/arrow_back:", on_click=lambda: ss.pop("phrase_open", None))
        phrase_detail(ss.phrase_open)
        return
    c1, c2 = st.columns([2, 3])
    q = c1.text_input("Поиск", placeholder="Найти выражение", label_visibility="collapsed")
    log_prompt(q)
    q = kb.norm(q)
    cat = c2.pills("Категория", ["Все", *kb.PHRASE_CATEGORIES], default="Все", label_visibility="collapsed",
                   key="phr_cat")
    items = [p for p in kb.PHRASES if (not q or q in kb.norm(p["phrase"]) or q in kb.norm(p["meaning"]))
             and (cat in (None, "Все") or kb.PHRASE_CAT[p["phrase"]] == cat)]
    if not items:
        mascot_says("Такого выражения пока нет в нашей базе. Спроси о нём ИИ-помощника!")
        return
    for row in range(0, len(items), 3):
        for col, p in zip(st.columns(3), items[row:row + 3]):
            path = images.ready(p["phrase"])
            img = f'<img src="{src(path)}" alt="{esc(p["phrase"])}">' if path else '<div class="noimg" style="aspect-ratio:16/10"></div>'
            done = mi("check_circle", 18, "#059669") + " " if P["phrases"].get(p["phrase"], {}).get("ok") else ""
            col.markdown(f'<div class="sec"><div class="im">{img}</div><div class="b" style="padding-top:12px">'
                         f'<b>{done}{esc(p["phrase"].capitalize())}</b><div>{esc(kb.PHRASE_CAT[p["phrase"]])}</div></div></div>',
                         unsafe_allow_html=True)
            col.button("Узнать значение", key="po_" + p["phrase"], width="stretch", on_click=go,
                       args=("phrases",), kwargs={"phrase_open": p["phrase"]})


def mistake_exercise(m, key):
    task, answer = m["exercise"]
    c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
    given = c1.text_input("Попробуй сам: " + task, key=key)
    if c2.button("Проверить", key=key + "_btn", width="stretch") and given.strip():
        log_prompt(given)
        ok = brain.answer_ok(given, answer)
        pr.exercise(P, "mistakes", int(ok), 1, m["id"], [] if ok else [m["type"]])
        ss[key + "_res"] = ok
    if key + "_res" in ss:
        (st.success("Верно!") if ss[key + "_res"] else st.error(f"Пока нет. Правильно: **{answer}**"))


def mistake_block(m, key):
    trio(m["wrong"], m["right"], esc(m["why"]) + (f"<br><b>ҚАЗ:</b> {esc(m['kz'])}" if m["kz"] else ""))
    mistake_exercise(m, key)


def page_mistakes():
    page_head("Не переводи дословно", "Ищем ошибки и объясняем каждое исправление понятным языком.")
    q = search_box("mist_form", "Напиши предложение, которое хочешь проверить", "Проверить", ss.get("mist_query", ""))
    if q is not None:
        ss.mist_query = q
        ss.pop("mist_ai", None)
        ss.mist_auto = True
    query = ss.get("mist_query", "").strip()
    if not query:
        mascot_says("Напиши предложение — я найду ошибки, объясню каждое исправление и дам упражнение. "
                    "Например: <i>Я скучаю по тебя</i>.")
    elif safe_input(query):
        local = kb.find_mistakes(query)
        if ss.pop("mist_auto", False):
            res = ai(brain.check_text, query)
            if res:
                ss.mist_ai = res
                pr.exercise(P, "mistakes_ai", res["score"], 5, query, [e.get("rule", "") for e in res["errors"]])
        if ss.get("mist_ai"):
            render_check(ss.mist_ai, query)
            feedback("mist_" + query, "ошибки")
        elif local:
            st.caption("ИИ сейчас недоступен — показываю объяснение из проверенной базы.")
        for m in local:
            st.markdown("##### :material/verified: Это типичная ошибка из нашей базы")
            mistake_block(m, "ml_" + m["id"])

    st.markdown("#### Типичные ошибки")
    types = sorted({m["type"] for m in kb.MISTAKES})
    for tab, t in zip(st.tabs(types), types):
        with tab:
            for m in [m for m in kb.MISTAKES if m["type"] == t]:
                with st.expander(f"{m['wrong']}  →  {m['right']}"):
                    mistake_block(m, "mc_" + m["id"])


def page_pictures():
    page_head("Слово в картинке", "Визуальный словарь: смотри на фото, слушай слово и запоминай без перевода.")
    c1, c2 = st.columns([2, 3])
    q = c1.text_input("Поиск", placeholder="Найти слово", label_visibility="collapsed", key="pic_q")
    log_prompt(q)
    q = kb.norm(q)
    cat = c2.pills("Тема", ["Все", *kb.WORD_CATEGORIES], default="Все", label_visibility="collapsed", key="pic_cat")
    words = [w for w in kb.WORDS if (cat in (None, "Все") or kb.WORD_CAT[w["word"]] == cat)
             and (not q or q in kb.norm(w["word"]) or q in kb.norm(w["kz"]))]
    fkey = f"{cat}|{q}"
    if not words:
        mascot_says("Такого слова нет в визуальном словаре. Найди его в «Умном словаре» или нарисуй ниже!")
    t1, t2, t3 = st.tabs([":material/style: Карточки", ":material/join_inner: Сопоставь", ":material/palette: Нарисуй слово"])
    with t1:
        if words:
            if ss.get("lesson_f") != fkey:
                ss.lesson_f, ss.lesson_i = fkey, 0
            i = ss.lesson_i % len(words)
            w = words[i]
            st.progress((i + 1) / len(words), text=f"{kb.WORD_CAT[w['word']]} · слово {i + 1} из {len(words)}")
            c1, c2 = st.columns([14, 1])
            c1.markdown(f"""<div class="card wc">{visual(images.ready(w['word']), w['word'])}<div>
<span class="chip amber">{esc(kb.WORD_CAT[w['word']])}</span><h2>{esc(w['word'].capitalize())}</h2>{kz_html(w['kz'], "Аудармасы")}
<p style="margin:6px 0;font-size:1.05rem">{esc(w['simple'])}</p>
<div class="example"><span class="lbl">Пример:</span> <i>{esc(w['example'])}</i></div></div></div>""", unsafe_allow_html=True)
            with c2:
                speak(f"{w['word']}. {w['example']}")
            b1, b2, b3 = st.columns(3)
            b1.button("Назад", width="stretch", icon=":material/arrow_back:",
                      on_click=lambda: ss.update(lesson_i=ss.lesson_i - 1))
            b2.button("В словарь", width="stretch", icon=":material/translate:", on_click=go, args=("dict",),
                      kwargs={"dict_query": w["word"]})
            if b3.button("Далее", type="primary", width="stretch", icon=":material/arrow_forward:"):
                pr.see_word(P, w["word"])
                ss.lesson_i += 1
                st.rerun()
            if st.button("Расскажи историю по картинке", icon=":material/auto_awesome:"):
                ss["pic_" + w["word"]] = ai(brain.picture_story, w["word"], w["simple"])
            if ss.get("pic_" + w["word"]):
                st.info(ss["pic_" + w["word"]])
                feedback("pic_" + w["word"], "картинки")
    with t2:
        pool = [w for w in words if images.ready(w["word"])]
        if len(pool) < 3:
            st.caption("Для задания нужно хотя бы 3 слова с картинками — выбери тему «Все».")
        else:
            ss.setdefault("match_seed", random.randint(0, 10**6))
            rnd = random.Random(ss.match_seed)
            picks = rnd.sample(pool, min(4, len(pool)))
            names = sorted(x["word"] for x in picks)
            st.write("Подбери к каждой картинке подходящее слово.")
            mkey = f"match_{ss.match_seed}_{fkey}"
            with st.form(mkey, border=False):
                for col, x in zip(st.columns(len(picks)), picks):
                    col.markdown(visual(images.ready(x["word"]), "картинка"), unsafe_allow_html=True)
                    col.selectbox("Слово", names, index=None, key=f"{mkey}_{x['word']}", placeholder="Выбери слово",
                                  label_visibility="collapsed")
                sent = st.form_submit_button("Проверить", type="primary", width="stretch")
            if sent:
                right = [ss.get(f"{mkey}_{x['word']}") == x["word"] for x in picks]
                for x, ok in zip(picks, right):
                    pr.answer_word(P, x["word"], ok)
                pr.exercise(P, "matching", sum(right), len(right), "Сопоставь слово и картинку")
                ss[mkey + "_res"] = right
            if ss.get(mkey + "_res"):
                right = ss[mkey + "_res"]
                for col, x, ok in zip(st.columns(len(picks)), picks, right):
                    (col.success if ok else col.error)(("Верно: " if ok else "Это: ") + x["word"])
                if all(right):
                    st.balloons()
            if st.button("Новое задание", icon=":material/refresh:"):
                ss.match_seed = random.randint(0, 10**6)
                st.rerun()
    with t3:
        st.write("Напиши любое русское слово или выражение — ИИ придумает ситуацию и нарисует картинку.")
        word = st.text_input("Слово для рисунка", max_chars=40, placeholder="Например: дружба, ломать голову",
                             key="draw_word").strip()
        if word and safe_input(word):
            base = kb.find_word(word)
            draw_block(base["word"] if base else word, base["simple"] if base else "", "draw_free")
    st.caption("Фотографии взяты из Openverse под свободными лицензиями Creative Commons, автор указан на фото. "
               "Если картинка не подходит к слову, скажи учителю.")


def next_speech_task():
    li, si = ss.sp_li + 1, ss.sp_si
    if li >= len(kb.LEVELS):
        li, si = 0, (si + 1) % len(kb.SITUATIONS)
    ss.sp_li, ss.sp_si = li, si


def page_speech():
    page_head("Собери свою речь", "Пять уровней: предложение → продолжение → ответ на вопрос → диалог → рассказ.")
    ss.setdefault("sp_si", 0)
    ss.setdefault("sp_li", 0)
    c1, c2 = st.columns([3, 2])
    si = c1.selectbox("Ситуация", range(len(kb.SITUATIONS)), format_func=lambda i: kb.SITUATIONS[i]["title"], key="sp_si")
    li = c2.selectbox("Уровень", range(len(kb.LEVELS)), format_func=lambda i: f"{i + 1}. {kb.LEVELS[i][0]}",
                      key="sp_li")
    s = kb.SITUATIONS[si]
    learned = [w for w in P["words"] if w not in s["words"]]
    word = s["words"][0]
    if li == 0:
        word = st.selectbox("Слово для предложения", s["words"] + learned)
    task = kb.LEVELS[li][1].format(word=word, starter=s["starter"], question=s["question"],
                                   words=", ".join(s["words"]))
    st.markdown(f"""<div class="card wc">{visual(images.ready(s['title']), s['title'])}<div>
<span class="chip violet">Уровень {li + 1} из {len(kb.LEVELS)} · {esc(kb.LEVELS[li][0])}</span>
<h2 style="font-size:1.5rem;margin-top:6px">{esc(s['title'])}</h2>
<p style="font-size:1.08rem"><span class="lbl">Ситуация:</span> {esc(s['context'])}</p>
<div class="example"><span class="lbl">Задание:</span> {esc(task)}</div></div></div>""", unsafe_allow_html=True)
    key = f"sp_{si}_{li}_{word}"
    text = st.text_area("Твой ответ", key=key, height=140 if li >= 3 else 90, placeholder="Напиши свой ответ здесь…")
    if (st.button("Проверить ответ", type="primary", icon=":material/task_alt:") and safe_input(text)
            and original_enough(text, "speech", f"{s['title']}. {task}")):
        res = ai(brain.check_text, text, task=f"{s['context']} {task}", word=word if li == 0 else None)
        if res:
            ss[key + "_res"] = (text, res)
            pr.exercise(P, "speech", res["score"], 5, f"{s['title']} — {kb.LEVELS[li][0]}",
                        [e.get("rule", "") for e in res["errors"]])
            if li == 0 and word in kb.WORD_INDEX:
                pr.answer_word(P, word, res["score"] >= 4)
    if ss.get(key + "_res"):
        render_check(*reversed(ss[key + "_res"]))
        feedback(key, "речь")
        st.button("Следующее задание", type="primary", on_click=next_speech_task, icon=":material/arrow_forward:")


SECTION_NAMES = {"dictionary": "Словарь", "phrases": "Фразеологизмы", "phrase_quiz": "Фразеологизмы (тест)",
                 "mistakes": "Ошибки", "mistakes_ai": "Ошибки (ИИ)", "speech": "Речь", "matching": "Картинки"}
ACH_ICONS = {"first_word": "eco", "ten_words": "menu_book", "mastered5": "star", "phrase": "extension",
             "phrase_pro": "school", "speech3": "record_voice_over", "sentences": "edit_note", "perfect": "workspace_premium"}


def ring(share, label):
    r, c = 70, 2 * 3.1416 * 70
    arc = (f'<circle cx="90" cy="90" r="{r}" fill="none" stroke="url(#g)" stroke-width="14" stroke-linecap="round" '
           f'stroke-dasharray="{c * share:.1f} {c:.1f}" transform="rotate(-90 90 90)"/>') if share > 0 else ""
    return f"""<svg viewBox="0 0 180 180" width="170" role="img" aria-label="{label}">
<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#7C3AED"/><stop offset="1" stop-color="#4F46E5"/></linearGradient></defs>
<circle cx="90" cy="90" r="{r}" fill="none" stroke="#E2E8F0" stroke-width="14"/>{arc}
<text x="90" y="92" text-anchor="middle" font-size="34" font-weight="800" fill="#0F172A" font-family="Inter">{share * 100:.0f}%</text>
<text x="90" y="116" text-anchor="middle" font-size="12" fill="#64748B" font-family="Inter">{label}</text></svg>"""


KZ_TZ = datetime.timezone(datetime.timedelta(hours=5))


def fmt_time(ts):
    return datetime.datetime.fromtimestamp(ts, KZ_TZ).strftime("%d.%m %H:%M") if ts else ""


def page_route():
    page_head("Мой словарный маршрут", "Твой прогресс, личный словарь и награды.")
    rep = pr.to_repeat(P, 50)
    with st.container(key="stats"):
        stats = [("menu_book", len(P["words"]), "Изучено слов", "#4F46E5", "#EEF2FF"),
                 ("verified", len(pr.mastered(P)), "Освоено слов", "#059669", "#ECFDF5"),
                 ("replay", len(rep), "Нужно повторить", "#B45309", "#FFFBEB")]
        for col, (i, n, l, fg, bg) in zip(st.columns(3), stats):
            col.markdown(f'<div class="stat"><div class="ic" style="background:{bg}">{mi(i, 26, fg)}</div>'
                         f'<div><div class="n">{n}</div><div class="l">{l}</div></div></div>', unsafe_allow_html=True)

    name, share, caption = level_box()
    with st.container(border=True):
        c1, c2 = st.columns([1, 3], vertical_alignment="center")
        c1.markdown(f'<div style="text-align:center">{ring(share, "до след. уровня")}</div>', unsafe_allow_html=True)
        with c2:
            st.markdown(f"#### Уровень: {name}")
            st.caption(caption)
            got = set(pr.achievements(P))
            st.markdown("".join(f'<div class="ach {"" if t in got else "off"}"><div class="m">{mi(ACH_ICONS.get(aid, "star"))}</div>'
                                f'{esc(" ".join(t.split()[1:]))}</div>' for aid, t, _ in pr.ACHIEVEMENTS),
                        unsafe_allow_html=True)

    t1, t2, t3, t4 = st.tabs([":material/bookmark: Мои слова", ":material/extension: Фразеологизмы",
                              ":material/assignment: Упражнения", ":material/history: История"])
    with t1:
        if not P["words"] and not P["saved"]:
            mascot_says("Здесь появятся твои слова. Открой «Умный словарь» и найди первое слово!")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Нужно повторить**")
            if not rep:
                st.caption("Пока нечего повторять.")
            for w in rep[:12]:
                st.button(f"Повторить «{w}»", key="rep_" + w, on_click=go, args=("dict",), kwargs={"dict_query": w},
                          icon=":material/replay:")
        with c2:
            st.markdown("**Мой словарь** (добавленные слова)")
            st.markdown(chips(P["saved"]), unsafe_allow_html=True)
            st.markdown("**Освоенные слова**")
            st.markdown(chips(pr.mastered(P), "green"), unsafe_allow_html=True)
            st.markdown("**Часто путаю**")
            st.markdown(chips(pr.confused(P), "red"), unsafe_allow_html=True)
    with t2:
        if P["phrases"]:
            st.dataframe([{"Выражение": k, "Значение": kb.PHRASE_INDEX[k]["meaning"] if k in kb.PHRASE_INDEX else "",
                           "Верно": v["ok"], "Ошибок": v["bad"]} for k, v in P["phrases"].items()],
                         width="stretch", hide_index=True)
        else:
            st.caption("Ты ещё не открывал фразеологизмы.")
    with t3:
        if P["exercises"]:
            st.dataframe([{"Раздел": SECTION_NAMES.get(e["section"], e["section"]), "Задание": e["title"],
                           "Баллы": f"{e['score']} / {e['max']}", "Когда": fmt_time(e.get("time"))}
                          for e in reversed(P["exercises"][-50:])], width="stretch", hide_index=True)
        else:
            st.caption("Пока нет выполненных упражнений.")
        if P["mistake_types"]:
            st.markdown("**Мои ошибки по типам**")
            st.bar_chart({k or "другое": v for k, v in P["mistake_types"].items()}, color="#4F46E5")
    with t4:
        events = [(s["last"], f"Слово «{w}»") for w, s in P["words"].items() if s["last"]]
        events += [(e.get("time", 0), f"{SECTION_NAMES.get(e['section'], e['section'])}: {e['title']} — "
                                      f"{e['score']}/{e['max']}") for e in P["exercises"]]
        by_day = {}
        for ts, text in sorted(events, reverse=True)[:60]:
            by_day.setdefault(datetime.datetime.fromtimestamp(ts, KZ_TZ).strftime("%d.%m.%Y"), []).append(text)
        if not by_day:
            st.caption("История занятий пока пуста.")
        for day, items in by_day.items():
            st.markdown(f"**{day}**  \n" + "  \n".join(items))

    st.markdown("#### Сохранение")
    st.caption("Прогресс сохраняется автоматически в твоём аккаунте — войди с логином и паролем на любом "
               "устройстве и продолжай. Файл прогресса — запасная копия. Если компьютер общий, "
               "в конце занятия нажми «Выйти».")
    c1, c2, c3 = st.columns(3)
    c1.download_button("Скачать мой прогресс", pr.dump(P), f"soz_kopiri_{ss.user}.json", "application/json",
                       width="stretch", icon=":material/download:")
    up = c2.file_uploader("Загрузить файл прогресса", type="json", label_visibility="collapsed")
    with c3.popover("Удалить мой аккаунт", icon=":material/delete:", width="stretch"):
        st.caption("Аккаунт, прогресс и запросы будут удалены без возможности восстановления.")
        if st.button("Да, удалить", type="primary", disabled=ss.role != "student"):
            DB.delete(ss.user)
            log_out()
            st.rerun()
    if up and ss.get("loaded_file") != up.file_id:
        try:
            ss.progress = pr.load(up.getvalue().decode("utf-8")) | {"name": ss.user, "grade": P["grade"]}
            ss.loaded_file = up.file_id
            st.success("Прогресс загружен!")
            st.rerun()
        except (ValueError, UnicodeDecodeError) as e:
            st.error(str(e) if isinstance(e, ValueError) and str(e).startswith(("Это", "Файл")) else
                     "Не удалось прочитать файл.")

    if ss.feedback:
        st.markdown("#### Оценки ответов ИИ (для тестирования)")
        good = sum(f["rating"] for f in ss.feedback)
        st.write(f"Понравилось: {good} · Не понравилось: {len(ss.feedback) - good}")
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=["section", "rating", "item"])
        w.writeheader()
        w.writerows(ss.feedback)
        st.download_button("Скачать оценки (CSV)", buf.getvalue(), "feedback.csv", "text/csv", icon=":material/download:")


QUICK = [("Объясни слово", "Объясни слово «искренний»."),
         ("Проверь предложение", "Проверь предложение: Моя брат хороший."),
         ("Придумай пример", "Придумай пример со словом «доброта»."),
         ("Помоги с грамматикой", "Помоги с грамматикой: когда говорят «мой», а когда «моя»?")]
QUICK_ICONS = [":material/translate:", ":material/spellcheck:", ":material/lightbulb:", ":material/menu_book:"]


def page_assistant():
    page_head("ИИ-помощник Көпір", crumbs=("5–6 класс", "Учитель русского языка", "Gemini AI"))
    ss.setdefault("chat", [])
    c1, c2 = st.columns([6, 1], vertical_alignment="center")
    c1.markdown(f'<div class="chatcard"><div class="ic">{mi("forum", 22, "#fff")}</div><div><b>Көпір — учитель русского языка</b>'
                f'<div class="on">Подключён к модели Gemini через сервер</div></div></div>', unsafe_allow_html=True)
    if ss.chat and c2.button("Очистить", icon=":material/restart_alt:", width="stretch"):
        ss.chat = []
        st.rerun()
    if not ss.chat:
        mascot_says("<b>Сәлем!</b> Я Көпір. Объясню слово, исправлю ошибку, придумаю пример или упражнение. "
                    "Пиши по-русски или по-казахски — или выбери готовый вопрос ниже.", 90)
    for i, m in enumerate(ss.chat):
        with st.chat_message("user" if m["role"] == "user" else "assistant",
                             avatar=":material/person:" if m["role"] == "user" else ":material/smart_toy:"):
            if m.get("intent"):
                st.caption("Тип запроса: " + brain.INTENTS[m["intent"]])
            st.markdown(m["text"])
            if m["role"] == "model":
                msg_actions(m["text"])
            if m["role"] == "model":
                feedback(f"chat_{i}", "помощник")
    with st.container(key="quick"):
        for col, (label, ex), icon in zip(st.columns(len(QUICK)), QUICK, QUICK_ICONS):
            col.button(label, key="ex_" + label, width="stretch", on_click=go, args=("chat",),
                       kwargs={"chat_pending": ex}, help=ex, icon=icon)

    q = st.chat_input("Спроси что угодно о русском языке…") or ss.pop("chat_pending", None)
    if q and safe_input(q):
        intent = brain.route(q)
        ss.chat.append({"role": "user", "text": q, "intent": intent})
        local = kb.find_mistakes(q) if intent == "mistake" else []
        prefix = "".join(f"**Из базы ошибок:** «{m['wrong']}» → **«{m['right']}»**. {m['why']}\n\n"
                         f"Попробуй сам: {m['exercise'][0]}\n\n" for m in local)
        history = [{"role": m["role"], "text": m["text"]} for m in ss.chat[:-1]]
        answer = prefix if local else ai(brain.chat, q, history)
        if answer:
            ss.chat.append({"role": "model", "text": answer})
        st.rerun()
    st.caption("Ответы ИИ могут содержать ошибки — сверяй их с учебником и учителем. Не пиши своё имя, адрес и телефон.")


def page_about():
    page_head("О проекте")
    st.markdown(f"""
**СӨЗ КӨПІРІ — Мост слов** — образовательный сайт с искусственным интеллектом для учащихся 5–6 классов
казахских школ, изучающих русский язык. Путь ученика: *незнакомое слово → значение → пример → упражнение →
своё предложение → самостоятельная речь.*

**Как работает ИИ.** Запрос сначала обрабатывает интеллектуальный модуль: правила определяют тип запроса
(слово, фразеологизм, типичная ошибка, предложение, вопрос), затем подключается проверенная база
({len(kb.WORDS)} слов, {len(kb.PHRASES)} фразеологизмов, {len(kb.MISTAKES)} типичных ошибок, {len(kb.SITUATIONS)} речевых ситуаций).
Если ответа нет в базе, используется языковая модель Google Gemini с системной инструкцией «терпеливого учителя»;
найденные в базе материалы передаются модели как опора. Ответы ИИ помечаются, ответы из базы — отмечены как проверенные.
Чат помнит контекст текущего разговора.

**Картинки.** Иллюстрации к фразеологизмам и речевым ситуациям нарисованы командой (векторная графика,
главный герой — Көпір). Фотографии к словам подобраны командой в Openverse (лицензии Creative Commons, автор и лицензия
указаны на каждом фото). Где подходящего фото нет, используется иллюстрация, созданная ИИ (Pollinations). По кнопке
«Нарисуй» Gemini придумывает сцену, а Pollinations рисует новую картинку. Озвучивание — встроенный голос браузера.

**Безопасность и данные.** Личные данные (ИИН, телефон, e-mail) блокируются до отправки в ИИ; для входа нужны имя, класс, логин и пароль — фамилия и контакты не нужны;
пароли хранятся только в виде хэша (PBKDF2), прогресс и запросы учеников — в закрытом хранилище, их видит
только учитель-администратор; ключ API хранится на сервере; помощник отвечает только на темы русского языка.

**Авторы:** Ақжол Жанат, Анвар Динара, Ибрагим Қызжібек, Иристаева Лобар — группа 6В01704 24-111, 3 курс,
ОП 6B01704 «Русский язык и литература в школах с нерусским языком обучения», КазНацЖенПУ.
**Руководитель:** Тазабекова Парасат Кадыркуловна. Дисциплина «Основы искусственного интеллекта», 2026.
""")
    with st.expander("Авторы фотографий", icon=":material/photo_camera:"):
        for key, c in sorted(images.CREDITS.items()):
            name = images.PROMPTS.get(key, {}).get("ru", key)
            st.markdown(f"- **{name}** — {c['creator'] or 'автор неизвестен'}, {c['license']}, [источник]({c['source']})")


PAGE_NAMES = {"home": "Главная", "dict": "Словарь", "phrases": "Фразеологизмы", "mistakes": "Ошибки",
              "pictures": "Картинки", "speech": "Речь", "route": "Маршрут", "chat": "ИИ-чат"}


def student_rows(students):
    rows = []
    for login, user, p, prompts in students:
        p = p or pr.new()
        last = max(pr.last_active(p), max((q["time"] for q in prompts), default=0))
        rows.append({"Логин": login, "Имя": user["name"], "Класс": user["grade"],
                     "Уровень": pr.level(p)[0].split(" · ")[0], "XP": p["xp"], "Слов": len(p["words"]),
                     "Освоено": len(pr.mastered(p)), "Фразеол.": len(p["phrases"]), "Упражнений": len(p["exercises"]),
                     "Запросов": len(prompts), "Наград": len(pr.achievements(p)),
                     "Последнее занятие": fmt_time(last) if last else "—",
                     "Регистрация": fmt_time(user.get("created"))})
    return sorted(rows, key=lambda r: -r["XP"])


def prompt_rows(students):
    rows = [{"Когда": q["time"], "Логин": login, "Имя": user["name"], "Раздел": PAGE_NAMES.get(q["section"], q["section"]),
             "Запрос": q["text"], "Заблокирован": q.get("blocked", "")}
            for login, user, _, prompts in students for q in prompts]
    return sorted(rows, key=lambda r: -r["Когда"])


VERDICTS = {"copy": "Почти копия", "similar": "Частично", "ok": "Своими словами"}


def work_rows(works):
    rows = [{"Когда": w["time"], "Логин": login, "Имя": user["name"],
             "Раздел": SECTION_NAMES.get(w["section"], w["section"]),
             "Совпадение, %": round(w["score"] * 100), "Вывод": VERDICTS[originality.verdict(w["score"])],
             "Источник": (f"ученик {w['who']}" if w["who"] else re.sub(r"^примером к \S+ ", "пример: ", w["source"]))
             if w["score"] else "—",
             "Ответ": w["text"], "Задание": w["task"]}
            for login, user, w in works]
    return sorted(rows, key=lambda r: -r["Когда"])


def csv_text(rows):
    buf = io.StringIO()
    if rows:
        w = csv.DictWriter(buf, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    return "\ufeff" + buf.getvalue()


def admin_student(login, user, p, prompts, works=()):
    p = p or pr.new()
    name, nxt = pr.level(p)
    st.markdown(f"#### {esc(user['name'])} · {esc(user['grade'])} · логин `{login}`")
    with st.container(key="stats_student"):
        for col, (n, label) in zip(st.columns(4), [(p["xp"], "XP"), (len(p["words"]), "Слов"),
                                                   (len(pr.mastered(p)), "Освоено"), (len(prompts), "Запросов")]):
            col.markdown(f'<div class="stat"><div><div class="n">{n}</div><div class="l">{label}</div></div></div>',
                         unsafe_allow_html=True)
    st.markdown(f"**Уровень:** {esc(name)} · **Награды:** {esc(', '.join(' '.join(t.split()[1:]) for t in pr.achievements(p)) or 'пока нет')}")
    c1, c2 = st.columns(2)
    with c1:
        st.markdown("**Освоенные слова**")
        st.markdown(chips(pr.mastered(p), "green") or "—", unsafe_allow_html=True)
        st.markdown("**Часто путает**")
        st.markdown(chips(pr.confused(p), "red") or "—", unsafe_allow_html=True)
        st.markdown("**Личный словарь**")
        st.markdown(chips(p["saved"]) or "—", unsafe_allow_html=True)
    with c2:
        if p["mistake_types"]:
            st.markdown("**Ошибки по типам**")
            st.bar_chart({k or "другое": v for k, v in p["mistake_types"].items()}, color="#4F46E5", height=220)
    if p["exercises"]:
        st.markdown("**Упражнения**")
        st.dataframe([{"Раздел": SECTION_NAMES.get(e["section"], e["section"]), "Задание": e["title"],
                       "Баллы": f"{e['score']} / {e['max']}", "Когда": fmt_time(e.get("time"))}
                      for e in reversed(p["exercises"])], width="stretch", hide_index=True, height=240)
    st.markdown("**Антиплагиат: ответы ученика**")
    if works:
        st.dataframe([{k: v for k, v in r.items() if k not in ("Логин", "Имя")} | {"Когда": fmt_time(r["Когда"])}
                      for r in work_rows(works)], width="stretch", hide_index=True, height=240)
    else:
        st.caption("Письменных ответов пока нет.")
    st.markdown("**Запросы ученика**")
    if prompts:
        st.dataframe([{"Когда": fmt_time(q["time"]), "Раздел": PAGE_NAMES.get(q["section"], q["section"]),
                       "Запрос": q["text"], "Заблокирован": q.get("blocked", "")} for q in reversed(prompts)],
                     width="stretch", hide_index=True, height=280)
    else:
        st.caption("Запросов пока нет.")

    st.markdown("**Управление аккаунтом**")
    c1, c2 = st.columns(2)
    with c1.form(f"pw_{login}", border=True):
        new_pw = st.text_input("Новый пароль ученику", type="password", max_chars=64)
        if st.form_submit_button("Задать пароль", icon=":material/key:"):
            if len(new_pw) < 6:
                st.error("Пароль должен быть не короче 6 символов.")
            else:
                DB.set_password(login, new_pw)
                st.success("Пароль изменён. Ученик войдёт с новым паролем, старые входы сброшены.")
    with c2.popover("Удалить ученика", icon=":material/delete:"):
        st.caption(f"Аккаунт «{login}», прогресс и запросы будут удалены навсегда.")
        if st.button("Да, удалить", type="primary", key=f"del_{login}"):
            DB.delete(login)
            ss.pop("adm_pick", None)
            st.rerun()


def page_admin():
    page_head("Админ-панель", "Ученики, их прогресс и все запросы к помощнику.", crumbs=("Администратор",))
    students = DB.students()
    prompts = prompt_rows(students)
    works = DB.works()
    today = datetime.datetime.now(KZ_TZ).date()
    active = {r["Логин"] for r in prompts if datetime.datetime.fromtimestamp(r["Когда"], KZ_TZ).date() == today}
    with st.container(key="stats"):
        stats = [("group", len(students), "Учеников", "#4F46E5", "#EEF2FF"),
                 ("today", len(active), "Активны сегодня", "#059669", "#ECFDF5"),
                 ("chat", len(prompts), "Запросов всего", "#7C3AED", "#F5F3FF"),
                 ("block", sum(bool(r["Заблокирован"]) for r in prompts), "Заблокировано", "#BE123C", "#FFF1F2")]
        for col, (i, n, l, fg, bg) in zip(st.columns(4), stats):
            col.markdown(f'<div class="stat"><div class="ic" style="background:{bg}">{mi(i, 26, fg)}</div>'
                         f'<div><div class="n">{n}</div><div class="l">{l}</div></div></div>', unsafe_allow_html=True)
    if not DB.backend.persistent:
        st.warning(f"Данные сейчас хранятся в: {DB.backend.label}. На Streamlit Cloud они пропадут при перезапуске "
                   "сервера — добавьте в секреты DATA_GITHUB_TOKEN и DATA_GITHUB_REPO.", icon=":material/warning:")
    if DB.error:
        st.error(f"Последняя запись в хранилище не удалась: {DB.error}. Повторим автоматически.")
    c1, c2 = st.columns([4, 1], vertical_alignment="center")
    c1.caption(f"Хранилище: {DB.backend.label}. Изменения записываются раз в {sto.FLUSH_EVERY} с.")
    if c2.button("Сохранить сейчас", icon=":material/save:", width="stretch"):
        DB.flush()
        st.toast("Сохранено" if not DB.error else DB.error)

    t1, t2, t4, t3 = st.tabs([":material/group: Ученики", ":material/forum: Запросы", ":material/plagiarism: Антиплагиат",
                              ":material/person_search: Карточка ученика"])
    with t1:
        rows = student_rows(students)
        if not rows:
            mascot_says("Пока никто не зарегистрировался. Ученики создают аккаунт на стартовом экране.")
        else:
            grade = st.pills("Класс", ["Все", *pr.GRADES], default="Все", key="adm_grade")
            rows = [r for r in rows if grade in (None, "Все") or r["Класс"] == grade]
            st.dataframe(rows, width="stretch", hide_index=True)
            st.download_button("Скачать таблицу (CSV)", csv_text(rows), "students.csv", "text/csv",
                               icon=":material/download:")
    with t2:
        c1, c2, c3 = st.columns([2, 2, 3])
        who = c1.multiselect("Ученик", sorted({r["Логин"] for r in prompts}), placeholder="Все ученики")
        where = c2.multiselect("Раздел", sorted({r["Раздел"] for r in prompts}), placeholder="Все разделы")
        q = c3.text_input("Поиск по тексту", placeholder="Например: баклуши").strip().lower()
        only_bad = st.toggle("Только заблокированные (личные данные, слишком длинный текст)")
        rows = [r | {"Когда": fmt_time(r["Когда"])} for r in prompts
                if (not who or r["Логин"] in who) and (not where or r["Раздел"] in where)
                and (not q or q in r["Запрос"].lower()) and (not only_bad or r["Заблокирован"])]
        st.caption(f"Показано: {len(rows)} из {len(prompts)}")
        st.dataframe(rows, width="stretch", hide_index=True, height=480)
        st.download_button("Скачать запросы (CSV)", csv_text(rows), "prompts.csv", "text/csv",
                           icon=":material/download:")
    with t3:
        if not students:
            st.caption("Учеников пока нет.")
        else:
            by_login = {s[0]: s for s in students}
            pick = st.selectbox("Ученик", sorted(by_login, key=lambda k: by_login[k][1]["name"]), key="adm_pick",
                                format_func=lambda k: f"{by_login[k][1]['name']} ({k}, {by_login[k][1]['grade']})")
            admin_student(*by_login[pick], [w for w in works if w[0] == pick])
    with t4:
        st.caption(f"Каждый письменный ответ (своё предложение, фразеологизм, «Собери свою речь») сравнивается с примерами "
                   f"из базы, примерами, которые ученик видел, и ответами других учеников. От {round(originality.COPY * 100)} % "
                   "совпадения ответ не проверяется ИИ и не даёт баллов; ученик видит просьбу написать своими словами.")
        rows = work_rows(works)
        c1, c2 = st.columns([2, 3])
        who = c1.multiselect("Ученик", sorted({r["Логин"] for r in rows}), placeholder="Все ученики", key="pl_who")
        kinds = c2.pills("Вывод", list(VERDICTS.values()), selection_mode="multi",
                         default=[VERDICTS["copy"], VERDICTS["similar"]], key="pl_kind")
        rows = [r | {"Когда": fmt_time(r["Когда"])} for r in rows
                if (not who or r["Логин"] in who) and (not kinds or r["Вывод"] in kinds)]
        st.caption(f"Показано: {len(rows)} из {len(works)}")
        st.dataframe(rows, width="stretch", hide_index=True, height=min(480, 38 + 35 * max(len(rows), 1)),
                     column_config={"Совпадение, %": st.column_config.ProgressColumn(min_value=0, max_value=100,
                                                                                    format="%d %%", width=130),
                                    "Вывод": st.column_config.TextColumn(width=140),
                                    "Ответ": st.column_config.TextColumn(width="large"),
                                    "Задание": st.column_config.TextColumn(width="medium")})
        st.download_button("Скачать отчёт (CSV)", csv_text(rows), "originality.csv", "text/csv",
                           icon=":material/download:")


PAGES = {"home": ("Главная", "home", page_home), "dict": ("Умный словарь", "translate", page_dictionary),
         "phrases": ("Фразеологизмы", "extension", page_phrases),
         "mistakes": ("Не переводи дословно", "spellcheck", page_mistakes),
         "pictures": ("Слово в картинке", "photo_library", page_pictures),
         "speech": ("Собери свою речь", "record_voice_over", page_speech),
         "route": ("Мой маршрут", "trending_up", page_route), "chat": ("ИИ-помощник", "smart_toy", page_assistant),
         "about": ("О проекте", "info", page_about)}
MOBILE = {"home": "Главная", "dict": "Словарь", "chat": "ИИ-чат", "phrases": "Фразеологизмы", "mistakes": "Ошибки",
          "pictures": "Картинки", "speech": "Речь", "route": "Прогресс"}

if ss.role == "admin":
    PAGES = {"admin": ("Админ-панель", "admin_panel_settings", page_admin), **PAGES}
    MOBILE = {"admin": "Админ", **MOBILE}

if not ss.started:
    page_welcome()
    sync_session()
    st.stop()

with st.sidebar:
    st.markdown(f'<div class="brand"><div class="logo">{LOGO}</div><div><b>СӨЗ КӨПІРІ</b>'
                f'<span>Мост слов · 5–6 класс</span></div></div>', unsafe_allow_html=True)
    for pid, (label, icon, _) in PAGES.items():
        st.button(label, key="nav_" + pid, icon=f":material/{icon}:", width="stretch", on_click=go, args=(pid,),
                  type="primary" if ss.page == pid else "secondary")
    st.markdown(f'<div class="side-foot"><div class="av">{mi("person", 20, "#fff")}</div><div><div class="n">{esc(P["name"] or ss.user)}</div>'
                f'<div class="s">{esc(P["grade"] or "ученик") + " · " + esc(pr.level(P)[0].split(" · ")[0]) if ss.role == "student" else "администратор"}</div></div>'
                f'<div class="xp">{mi("star", 16)} {P["xp"]}</div></div>', unsafe_allow_html=True)
    st.button("Выйти", key="logout", icon=":material/logout:", width="stretch", on_click=log_out)

st.markdown(f'<div class="mhead"><div class="brand" style="border:none;padding:0;margin:0"><div class="logo" style="width:38px;height:38px">{LOGO}</div>'
            f'<div><b>СӨЗ КӨПІРІ</b><span>{esc(P["name"] or ss.user)} · {esc(P["grade"] or "ученик") if ss.role == "student" else "администратор"}</span></div></div>'
            f'<div class="xp">{mi("star", 16)} {P["xp"]}</div></div>', unsafe_allow_html=True)
with st.container(key="mnav"):
    for col, (pid, label) in zip(st.columns(len(MOBILE)), MOBILE.items()):
        col.button(label, key="m_" + pid, icon=f":material/{PAGES[pid][1]}:", on_click=go, args=(pid,),
                   type="primary" if ss.page == pid else "secondary")

with st.container(key="topbar"):
    c1, c2, c3, c4 = st.columns([1.3, 5, 1.6, 1.2], vertical_alignment="center")
    if ss.page != "home":
        c1.button("Назад", key="back", icon=":material/arrow_back:", on_click=go_back, width="stretch")
    c2.markdown(f'<div class="crumbs" style="color:#334155">{mi("verified_user", 18, "#059669")} '
                f'Школа с нерусским языком обучения (Қазақстан)</div>', unsafe_allow_html=True)
    if ss.page != "home":
        c3.button("На главную", key="tohome", icon=":material/home:", on_click=go, args=("home",), width="stretch")
    c4.button("Выйти", key="logout_top", icon=":material/logout:", on_click=log_out, width="stretch")

PAGES.get(ss.page, PAGES["home"])[2]()
st.markdown('<div class="note">СӨЗ КӨПІРІ — учебный прототип. ИИ может ошибаться: проверяй ответы с учителем. '
            'Не вводи личные данные.</div>', unsafe_allow_html=True)
save_progress()
sync_session()
