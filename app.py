"""СӨЗ КӨПІРІ — Мост слов. ИИ-помощник по русскому языку для 5–6 классов казахских школ."""
import base64
import csv
import datetime
import html
import io
import json
import random

import streamlit as st
import streamlit.components.v1 as components
from streamlit_js_eval import streamlit_js_eval

import brain
import guard
import images
import kb
import progress as pr
from llm import LLMError

st.set_page_config(page_title="СӨЗ КӨПІРІ — Мост слов", page_icon="📗", layout="wide",
                   initial_sidebar_state="collapsed")

ss = st.session_state
ss.setdefault("page", "home")
ss.setdefault("started", False)
ss.setdefault("progress", pr.new())
ss.setdefault("cards", {})
ss.setdefault("drawn", {})
ss.setdefault("feedback", [])
ss.setdefault("ai_calls", 0)
AI_LIMIT = 80
DAILY_GOAL = 5
STORE = "soz_kopiri_progress"

# Палитра: мятный, молочный, светло-жёлтый, нежно-голубой. Мятный для кнопок взят темнее, чтобы белый текст читался.
st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap');
:root { --mint:#12876F; --mint2:#2BB59A; --mint-l:#DDF5EC; --milk:#FFFBF3; --yellow:#F5C443; --yellow-l:#FFF3C4;
        --blue:#3B82C4; --blue-l:#E3F1FF; --red:#C83A3A; --red-l:#FDECEC; --ink:#23313F; --muted:#5F6B76;
        --line:#EDE6D8; }
html, body, [class*="css"], .stMarkdown, button, input, textarea, select {
  font-family: 'Inter', 'Apple Color Emoji', 'Segoe UI Emoji', 'Noto Color Emoji', sans-serif; }
.stApp { background: var(--milk); }
[data-testid="stSidebar"], [data-testid="stSidebarCollapsedControl"], [data-testid="collapsedControl"] { display:none; }
.block-container { padding-top: 3.4rem; max-width: 1100px; }
h1, h2, h3, h4 { color: var(--ink); letter-spacing: -.01em; }
.stButton > button, .stFormSubmitButton > button, .stDownloadButton > button {
  border-radius: 14px; min-height: 2.9rem; font-weight: 600; height: auto; }
.stButton > button[kind="secondary"], .stDownloadButton > button { border: 1.5px solid #CDE9DF; color: var(--mint); background:#fff; }
.stButton > button[kind="secondary"]:hover { background: var(--mint-l); border-color: var(--mint); color: var(--mint); }
.stButton > button p { white-space: normal; }
[data-testid="stTextInput"] input, textarea { border-radius: 14px !important; background:#fff !important; }
[data-testid="stTabs"] button[role="tab"] p { font-weight: 600; }
[data-testid="stHeaderActionElements"] { display:none; }
[data-testid="stVerticalBlockBorderWrapper"] { border-radius: 20px; }

[role="radiogroup"] { gap: 8px; }
[role="radiogroup"] > label { border: 1.5px solid var(--line); border-radius: 14px; padding: 10px 14px;
  background: #fff; width: 100%; margin: 0; }
[role="radiogroup"] > label:has(input:checked) { border-color: var(--mint); background: var(--mint-l); }

.card { background:#fff; border:1px solid var(--line); border-radius:22px; padding:18px 22px; margin:8px 0 14px;
        box-shadow:0 6px 18px rgba(35,49,63,.06); }
.card h2 { margin:0; color:var(--ink); font-size:2rem; font-weight:800; }
img.pic { width:100%; border-radius:18px; display:block; aspect-ratio:4/3; object-fit:cover; }
.wc { display:grid; grid-template-columns:minmax(0,2fr) minmax(0,3fr); gap:22px; align-items:start; }
.muted { color:var(--muted); font-size:.95rem; }
.kz { background:var(--yellow-l); border-radius:12px; padding:6px 12px; display:inline-block; margin:8px 0; color:#5B4300; }
.chip { display:inline-block; background:var(--blue-l); color:#1F5D96; border-radius:999px; padding:3px 12px;
        margin:3px 4px 3px 0; font-size:.92rem; font-weight:500; }
.chip.red { background:var(--red-l); color:var(--red); } .chip.green { background:var(--mint-l); color:#0B6B57; }
.scene { font-size:3.2rem; line-height:1.2; text-align:center; }
.example { background:var(--blue-l); border-radius:14px; padding:10px 14px; margin:6px 0; }
.badge { font-size:.8rem; border-radius:8px; padding:3px 9px; background:var(--mint-l); color:#0B6B57; font-weight:600; }
.badge.ai { background:var(--yellow-l); color:#7A5B00; }
.note { font-size:.85rem; color:var(--muted); border-top:1px solid var(--line); margin-top:28px; padding-top:8px; }
.ornament { height:18px; margin:14px 0 4px; opacity:.6; background-repeat:repeat-x; background-size:36px 18px;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='36' height='18'%3E%3Cpath d='M0 9h6c3 0 3-6 6-6s3 6 6 6 3-6 6-6 3 6 6 6h6M12 15c3 0 6-3 6-6 0 3 3 6 6 6' fill='none' stroke='%2312876F' stroke-width='1.6'/%3E%3C/svg%3E"); }

/* три блока проверки: Неправильно / Правильно / Почему так? */
.trio { display:grid; grid-template-columns:repeat(3, minmax(0,1fr)); gap:12px; margin:8px 0 12px; }
.trio > div { border-radius:18px; padding:14px 16px; }
.trio .t { font-weight:700; font-size:.9rem; margin-bottom:6px; }
.trio .bad { background:var(--red-l); color:#7A1F1F; } .trio .bad .v { text-decoration:line-through; text-decoration-color:rgba(200,58,58,.5); }
.trio .ok { background:var(--mint-l); color:#0B5444; } .trio .ok .v { font-weight:700; }
.trio .why { background:var(--yellow-l); color:#4A3A00; }
.trio .v { font-size:1.08rem; }

.topbar { display:flex; align-items:center; gap:10px; margin-bottom:6px; }
.topbar b { font-size:1.15rem; color:var(--mint); } .topbar span { color:var(--muted); font-size:.9rem; }
.st-key-topnav [data-testid="stHorizontalBlock"] { flex-wrap:nowrap; overflow-x:auto; gap:6px; padding-bottom:4px; scrollbar-width:thin; }
.st-key-topnav [data-testid="stColumn"] { min-width:max-content !important; flex:0 0 auto !important; width:auto !important; }
.st-key-topnav .stButton > button { min-height:2.4rem; padding:4px 14px; border-radius:999px; font-size:.92rem; border:1px solid var(--line); color:var(--ink); }
.st-key-topnav .stButton > button[kind="primary"] { color:#fff; border-color:var(--mint); }

.hero { display:grid; grid-template-columns:minmax(0,3fr) minmax(0,2fr); gap:20px; align-items:center;
        background:linear-gradient(120deg, var(--mint-l), var(--yellow-l) 55%, var(--blue-l)); border-radius:28px; padding:24px 28px; margin:6px 0 16px; }
.hero h1 { margin:6px 0 0; font-size:2.3rem; color:var(--ink); font-weight:800; line-height:1.1; }
.hero h1 em { font-style:normal; color:var(--mint); }
.hero .sub { color:var(--mint); font-weight:700; font-size:1.25rem; margin-top:6px; }
.hero p { margin:8px 0 0; color:#3E4C59; }
.hero img { width:100%; border-radius:20px; aspect-ratio:16/9; object-fit:cover; }

.level { background:linear-gradient(120deg, #12876F, #2BB59A); color:#fff; border-radius:22px; padding:18px 22px;
         box-shadow:0 8px 20px rgba(18,135,111,.22); height:100%; }
.level .t { opacity:.9; font-size:.95rem; } .level .v { font-size:1.5rem; font-weight:800; margin:2px 0 10px; }
.bar { background:rgba(255,255,255,.35); border-radius:99px; height:10px; overflow:hidden; }
.bar > div { background:var(--yellow); height:100%; border-radius:99px; }
.bar.light { background:#EFE9DC; } .bar.light > div { background:var(--mint2); }
.goal { background:#fff; border:1px solid var(--line); border-radius:22px; padding:16px 20px; height:100%; }

.sec { background:#fff; border:1px solid var(--line); border-radius:22px; overflow:hidden; box-shadow:0 6px 16px rgba(35,49,63,.05); }
.sec img { width:100%; aspect-ratio:16/10; object-fit:cover; display:block; }
.sec .ph { aspect-ratio:16/10; display:flex; align-items:center; justify-content:center; font-size:3.4rem; }
.sec .b { padding:12px 16px 4px; } .sec .b b { font-size:1.08rem; color:var(--ink); } .sec .b div { color:var(--muted); font-size:.92rem; margin-top:2px; min-height:2.6em; }
.st-key-aibtn .stButton > button { min-height:4rem; font-size:1.1rem; border-radius:20px;
  background:linear-gradient(120deg, #3B82C4, #12876F) !important; color:#fff; border:none; box-shadow:0 8px 20px rgba(59,130,196,.25); }

.stat { background:#fff; border:1px solid var(--line); border-radius:20px; padding:16px; text-align:center; height:100%; }
.stat .i { font-size:1.6rem; } .stat .n { font-size:1.9rem; font-weight:800; color:var(--ink); } .stat .l { color:var(--muted); font-size:.9rem; }
.stat.mint { background:var(--mint-l); border-color:#C6EBDD; } .stat.yellow { background:var(--yellow-l); border-color:#F6E3A1; }
.stat.blue { background:var(--blue-l); border-color:#C9E0F5; }
.ach { display:inline-flex; flex-direction:column; align-items:center; width:96px; margin:6px; text-align:center;
       font-size:.8rem; color:var(--ink); vertical-align:top; }
.ach .m { width:60px; height:60px; border-radius:20px; display:flex; align-items:center; justify-content:center;
          font-size:1.7rem; background:linear-gradient(135deg,#FFE9A3,#F5C443); box-shadow:0 3px 8px rgba(245,196,67,.4); margin-bottom:4px; }
.ach.off .m { background:#F1ECE1; box-shadow:none; filter:grayscale(1); opacity:.55; }

.bubble { background:#fff; border:1px solid var(--line); border-radius:18px 18px 18px 4px; padding:14px 18px; color:var(--ink); }
.st-key-quick .stButton > button { border-radius:999px; }

@media (max-width: 760px) {
  .block-container { padding: 3.2rem 1rem 2rem; }
  .hero { grid-template-columns:1fr; padding:18px; } .hero h1 { font-size:1.7rem; } .hero img { max-height:150px; }
  .card h2 { font-size:1.6rem; } .wc, .trio { grid-template-columns:1fr; }
  .st-key-stats [data-testid="stHorizontalBlock"] { flex-wrap:nowrap; gap:8px; }
  .st-key-stats [data-testid="stColumn"] { min-width:0 !important; flex:1 1 0 !important; width:auto !important; }
  .stat { padding:10px 6px; } .stat .n { font-size:1.4rem; } .stat .l { font-size:.75rem; }
}
</style>""", unsafe_allow_html=True)

LOGO = """<svg width="{w}" viewBox="0 0 120 80" role="img" aria-label="СӨЗ КӨПІРІ">
<g stroke="#F5C443" stroke-width="4" stroke-linecap="round"><line x1="38.7" y1="34.3" x2="30.1" y2="32.0"/>
<line x1="42.4" y1="26.8" x2="35.2" y2="21.3"/><line x1="48.7" y1="21.1" x2="44.0" y2="13.4"/>
<line x1="56.6" y1="18.3" x2="55.2" y2="9.4"/><line x1="64.9" y1="18.6" x2="67.0" y2="9.8"/>
<line x1="72.6" y1="22.0" x2="77.8" y2="14.6"/><line x1="78.5" y1="28.0" x2="86.0" y2="23.1"/>
<line x1="81.6" y1="35.8" x2="90.4" y2="34.1"/></g>
<circle cx="60" cy="42" r="15" fill="#F5C443"/>
<path d="M60 74 C46 62 26 60 6 66 V42 C26 36 46 38 60 50 Z" fill="#12876F"/>
<path d="M60 74 C74 62 94 60 114 66 V42 C94 36 74 38 60 50 Z" fill="#2BB59A"/>
<path d="M60 50 V74" stroke="#fff" stroke-width="2"/></svg>"""

# Көпір — персонаж-помощник, появляется на главной, в чате, в пустых состояниях и после проверок.
MASCOT = """<svg width="{w}" viewBox="0 0 120 120" role="img" aria-label="Көпір">
<line x1="60" y1="14" x2="60" y2="26" stroke="#12876F" stroke-width="4"/><circle cx="60" cy="11" r="6" fill="#F5C443"/>
<rect x="22" y="26" width="76" height="56" rx="26" fill="#fff" stroke="#BFE6D8" stroke-width="3"/>
<rect x="32" y="38" width="56" height="32" rx="16" fill="#12876F"/>
<circle cx="48" cy="54" r="6" fill="#BDF3E3"/><circle cx="72" cy="54" r="6" fill="#BDF3E3"/>
<path d="M52 63 Q60 68 68 63" stroke="#BDF3E3" stroke-width="3" fill="none" stroke-linecap="round"/>
<rect x="14" y="46" width="10" height="18" rx="5" fill="#2BB59A"/><rect x="96" y="46" width="10" height="18" rx="5" fill="#2BB59A"/>
<rect x="34" y="84" width="52" height="28" rx="14" fill="#fff" stroke="#BFE6D8" stroke-width="3"/>
<path d="M46 96 H74" stroke="#F5C443" stroke-width="4" stroke-linecap="round"/></svg>"""

esc = html.escape


# ---------- хранение прогресса в браузере ----------

def load_storage():
    """Прогресс автоматически подхватывается из localStorage этого браузера (на сервере не хранится)."""
    if ss.get("ls_loaded"):
        return
    raw = streamlit_js_eval(js_expressions=f"localStorage.getItem('{STORE}') || ''", key="ls_load")
    if raw is None:
        return
    ss.ls_loaded = True
    if raw:
        try:
            ss.progress = pr.load(raw)
            ss.ls_saved = raw
            ss.started = True
        except ValueError:
            pass
        st.rerun()


def save_storage():
    if not ss.get("ls_loaded"):
        return
    raw = pr.dump(ss.progress)
    if raw != ss.get("ls_saved"):
        streamlit_js_eval(js_expressions=f"localStorage.setItem('{STORE}', {json.dumps(raw)})",
                          key=f"ls_save_{hash(raw)}")
        ss.ls_saved = raw


def wipe_storage():
    streamlit_js_eval(js_expressions=f"localStorage.removeItem('{STORE}')", key=f"ls_wipe_{random.random()}")
    ss.progress = pr.new()
    ss.ls_saved = pr.dump(ss.progress)


load_storage()
P = ss.progress


# ---------- общие компоненты ----------

@st.cache_data(show_spinner=False)
def b64(path):
    return base64.b64encode(path.read_bytes()).decode()


def visual(path, alt, scene="", size="3.2rem"):
    """Готовая картинка, а если её нет — эмодзи-сцена."""
    if path:
        return f'<img class="pic" src="data:image/jpeg;base64,{b64(path)}" alt="{esc(alt)}">'
    return f'<div class="scene" style="font-size:{size}">{esc(scene)}</div>' if scene else ""


def go(page, **values):
    ss.page = page
    for k, v in values.items():
        ss[k] = v


def ai(fn, *args, spinner="Көпір думает…", **kw):
    """Единая точка вызова ИИ: лимит, индикатор ожидания, понятная ошибка."""
    if ss.ai_calls >= AI_LIMIT:
        st.warning("На сегодня запросов к ИИ достаточно. Отдохни и повтори слова в разделе «Мой маршрут» 🙂")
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
    if err:
        st.warning(err)
    return err is None


def speak(text):
    """Озвучивание голосом браузера (русский), без отправки данных на сервер."""
    components.html(f"""<style>body{{margin:0}}</style><button id="b" title="Послушать произношение"
style="width:46px;height:46px;border-radius:50%;border:none;background:#12876F;color:#fff;font-size:20px;cursor:pointer">🔊</button>
<script>document.getElementById('b').onclick=()=>{{const u=new SpeechSynthesisUtterance({json.dumps(text)});
u.lang='ru-RU';u.rate=.85;speechSynthesis.cancel();speechSynthesis.speak(u);}};</script>""", height=50)


def feedback(key, section):
    """Оценка ответа ИИ учеником: собирается для анализа качества."""
    done = ss.get("fb_" + key)
    c1, c2, c3 = st.columns([1, 1, 6])
    if done:
        c3.caption("Спасибо за оценку! " + done)
        return
    if c1.button("👍", key="up_" + key, help="Ответ понятный и верный"):
        ss.feedback.append({"section": section, "rating": 1, "item": key[:60]})
        ss["fb_" + key] = "👍"
        st.rerun()
    if c2.button("👎", key="down_" + key, help="Есть ошибка или непонятно"):
        ss.feedback.append({"section": section, "rating": 0, "item": key[:60]})
        ss["fb_" + key] = "👎"
        st.rerun()


def chips(items, cls=""):
    return "".join(f'<span class="chip {cls}">{esc(i)}</span>' for i in items) or '<span class="muted">—</span>'


def mascot_says(text, w=86):
    c1, c2 = st.columns([1, 7], vertical_alignment="center")
    c1.markdown(MASCOT.format(w=w), unsafe_allow_html=True)
    c2.markdown(f'<div class="bubble">{text}</div>', unsafe_allow_html=True)


def word_card_html(c, source, picture=None):
    badge = ('<span class="badge">✅ из проверенной базы</span>' if source == "base"
             else '<span class="badge ai">✨ создано ИИ — сверь с учителем</span>')
    scene = "" if picture else visual(None, "", c.get("scene", ""))
    extra = "".join(f'<div class="example"><b>Ещё пример:</b> <i>{esc(e)}</i></div>' for e in ss.get("ex_" + c["word"], []))
    return f"""<div class="card{' wc' if picture else ''}">{visual(picture, c['word'])}<div>
<div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap">
<div><h2>{esc(c['word'].capitalize())}</h2><div class="muted">{esc(c['pos'])}</div>
<div class="kz">🇰🇿 Қазақша: <b>{esc(c['kz'])}</b></div></div>{scene}</div>
<p style="font-size:1.1rem;margin:8px 0 4px"><b>Простыми словами:</b> {esc(c['simple'])}</p>
<div class="example"><b>Пример:</b> <i>{esc(c['example'])}</i></div>{extra}
<p style="margin-top:10px"><b>Синонимы:</b> {chips(c.get('syn', []), 'green')}<br><b>Антонимы:</b> {chips(c.get('ant', []), 'red')}<br>
<b>Словосочетания:</b> {chips(c.get('coll', []))}</p>{badge}</div></div>"""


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
            st.info("💡 " + explain)
        n = sum(done)
        if len(done) > 1:
            st.metric("Результат", f"{n} из {len(done)}")
        if n == len(done):
            st.balloons()


def reset(prefix):
    for k in [k for k in ss if k.startswith(prefix)]:
        del ss[k]


def trio(wrong, right, why_html):
    st.markdown(f"""<div class="trio"><div class="bad"><div class="t">❌ Неправильно</div><div class="v">{esc(wrong)}</div></div>
<div class="ok"><div class="t">✅ Правильно</div><div class="v">{esc(right)}</div></div>
<div class="why"><div class="t">💡 Почему так?</div>{why_html}</div></div>""", unsafe_allow_html=True)


def why_html(errors):
    return "".join(f'<div style="margin-bottom:6px"><b>{esc(e["wrong"])} → {esc(e.get("right", ""))}</b>'
                   f'{" · " + esc(e["rule"]) if e.get("rule") else ""}<br>{esc(e.get("why", ""))}'
                   f'{"<br>🇰🇿 " + esc(e["kz"]) if e.get("kz") else ""}</div>' for e in errors)


def render_check(res, original):
    """Результат проверки: что получилось, ошибки (три блока), исправленный вариант, упражнение."""
    stars = "⭐" * res["score"] + "☆" * (5 - res["score"])
    st.markdown(f"### {stars}")
    if res.get("praise"):
        st.success("👏 Что получилось: " + res["praise"])
    if res["errors"]:
        trio(original, res.get("corrected", ""), why_html(res["errors"]))
    else:
        mascot_says("<b>Ошибок не найдено!</b> Так держать 🎉", 70)
    if res.get("tip"):
        st.info("💡 Совет: " + res["tip"])
    pr_ = res.get("practice") or {}
    if pr_.get("task"):
        st.markdown(f"**🏋️ Закрепим правило:** {pr_['task']}")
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
    if st.button("🎨 Нарисовать картинку с ИИ", key=key):
        data = ai(draw_word, word, meaning, spinner="Художник рисует… это может занять до минуты")
        if data:
            ss.drawn[word] = data
    if word in ss.drawn:
        st.image(ss.drawn[word], width="stretch",
                 caption="✨ Картинку нарисовал ИИ — она может быть неточной. Похоже на значение слова?")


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
        sent = c2.form_submit_button(button, type="primary", width="stretch")
    return q.strip() if sent else None


# ---------- разделы ----------

SECTIONS = [("dict", "📘", "Умный словарь", "Перевод, толкование, примеры и упражнения", "любопытный"),
            ("phrases", "🧩", "Мир фразеологизмов", "Устойчивые выражения с казахскими пояснениями", "ломать голову"),
            ("mistakes", "✏️", "Не переводи дословно", "Найди ошибку и узнай, почему так нельзя", "объяснять"),
            ("pictures", "🖼️", "Слово в картинке", "Визуальный словарь по темам", "природа"),
            ("speech", "🗣️", "Собери свою речь", "От предложения до рассказа", "рассказывать"),
            ("route", "🧭", "Мой словарный маршрут", "Прогресс, личный словарь, награды", "стремиться")]


def page_welcome():
    hero = images.IMG_DIR / "welcome.jpg"
    c1, c2 = st.columns([1, 1], vertical_alignment="center")
    with c1:
        st.markdown(f"""<div style="text-align:center">{LOGO.format(w=150)}
<h1 style="color:#12876F;font-size:3rem;font-weight:800;margin:0;letter-spacing:.02em">СӨЗ КӨПІРІ</h1>
<div style="font-size:1.4rem;font-weight:600;color:#23313F">Мост слов</div>
<div style="font-size:1.15rem;font-weight:700;color:#3B82C4;margin-top:10px">Русский без барьеров</div>
<p style="color:#5F6B76;font-size:1.05rem;margin:10px auto 16px;max-width:420px">Незнакомое слово → понятное объяснение →
пример → упражнение → своя речь. Помогает ИИ-помощник Көпір.</p></div>""", unsafe_allow_html=True)
        st.button("Начать", type="primary", width="stretch", on_click=lambda: ss.update(started=True))
        st.caption("Регистрация не нужна. Мы не спрашиваем имя, телефон и адрес. "
                   "Прогресс сохраняется в этом браузере автоматически.")
    with c2:
        if hero.exists():
            st.image(str(hero), width="stretch")
        else:
            st.markdown(f'<div style="text-align:center">{MASCOT.format(w=220)}</div>', unsafe_allow_html=True)
    st.markdown('<div class="ornament"></div>', unsafe_allow_html=True)


def page_home():
    hero = images.IMG_DIR / "hero.jpg"
    art = (f'<img src="data:image/jpeg;base64,{b64(hero)}" alt="Казахстан: горы и город">' if hero.exists()
           else f'<div style="text-align:center">{MASCOT.format(w=180)}</div>')
    st.markdown(f"""<div class="hero"><div>{LOGO.format(w=64)}<h1><em>СӨЗ КӨПІРІ</em> — Мост слов</h1>
<div class="sub">Русский без барьеров</div>
<p>Сайт для учеников 5–6 классов: узнавай новые русские слова, понимай фразеологизмы, исправляй ошибки и учись
говорить сам. Көпір — твой ИИ-помощник — всегда объяснит простыми словами и подскажет по-казахски.</p></div>{art}</div>""",
                unsafe_allow_html=True)

    st.markdown("#### 🔎 Какое слово ты хочешь узнать?")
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
    c2.markdown(f"""<div class="goal"><b>🎯 Цель на сегодня</b><div class="muted" style="margin:4px 0 10px">
Изучи {DAILY_GOAL} новых слов · {min(done, DAILY_GOAL)} / {DAILY_GOAL}</div>
<div class="bar light"><div style="width:{min(done / DAILY_GOAL, 1) * 100:.0f}%"></div></div></div>""",
                unsafe_allow_html=True)

    st.markdown("#### Выбери раздел")
    for row in range(0, len(SECTIONS), 3):
        for col, (pid, icon, title, desc, pic) in zip(st.columns(3), SECTIONS[row:row + 3]):
            path = images.ready(pic)
            art = (f'<img src="data:image/jpeg;base64,{b64(path)}" alt="{esc(title)}">' if path
                   else f'<div class="ph" style="background:var(--mint-l)">{icon}</div>')
            col.markdown(f'<div class="sec">{art}<div class="b"><b>{icon} {esc(title)}</b><div>{esc(desc)}</div></div></div>',
                         unsafe_allow_html=True)
            col.button("Открыть →", key="sec_" + pid, width="stretch", on_click=go, args=(pid,))
    st.write("")
    with st.container(key="aibtn"):
        st.button("🤖  ИИ-помощник Көпір — спроси что угодно о русском языке", width="stretch", on_click=go,
                  args=("chat",))

    rep = pr.to_repeat(P, 4)
    if rep:
        st.markdown("#### 🔁 Повтори")
        for col, w in zip(st.columns(len(rep)), rep):
            col.button(w, key="hrep_" + w, width="stretch", on_click=go, args=("dict",), kwargs={"dict_query": w})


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
    st.header("📘 Умный словарь")
    st.caption("Незнакомое слово → значение → пример → упражнение → своё предложение")
    q = search_box("dict_form", "Введи любое русское слово", "Найти", ss.get("dict_query", ""))
    if q is not None:
        ss.dict_query = q
    with st.expander(f"Слова из проверенной базы ({len(kb.WORDS)})"):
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
    c1, c2 = st.columns([12, 1])
    c1.markdown(word_card_html(card, source, picture), unsafe_allow_html=True)
    with c2:
        speak(f"{word}. {card['example']}")

    mode_key = "dmode_" + key
    saved = word in P["saved"]
    b = st.columns(4)
    if b[0].button("🪄 Объясни проще", width="stretch"):
        ss[mode_key] = "simple"
        if not ss.get("simple_" + key):
            ss["simple_" + key] = ai(brain.simpler, card)
    if b[1].button("🔄 Другой пример", width="stretch"):
        ex = ai(brain.another_example, card, ss.get("ex_" + word, []))
        if ex:
            ss.setdefault("ex_" + word, []).append(ex)
            st.rerun()
    if b[2].button("✅ Проверь себя", width="stretch"):
        ss[mode_key] = "quiz"
    if b[3].button("✓ В моём словаре" if saved else "➕ Добавить в мой словарь", width="stretch", disabled=saved,
                   type="secondary" if saved else "primary"):
        pr.save_word(P, word)
        st.toast(f"«{word}» добавлено в твой словарь 📒")
        st.rerun()

    mode = ss.get(mode_key)
    if mode == "simple" and ss.get("simple_" + key):
        with st.container(border=True):
            st.markdown("**🪄 Ещё проще:**")
            st.write(ss["simple_" + key])
            feedback("simple_" + key, "словарь")
    if mode == "quiz":
        with st.container(border=True):
            qkey = "dq_" + key
            options_quiz(qkey, dict_quiz_questions(card), lambda r: pr.answer_word(P, word, all(r)))
            if ss.get(qkey + "_done") and st.button("Пройти ещё раз"):
                reset(qkey)
                st.rerun()

    with st.expander("✍️ Составь своё предложение — ИИ проверит"):
        text = st.text_area("Предложение", key="mine_" + key, label_visibility="collapsed", height=80,
                            placeholder=f"Предложение со словом «{word}»")
        if st.button("Проверить предложение", type="primary", key="mine_btn") and safe_input(text):
            res = ai(brain.check_text, text, task=f"Составить предложение со словом «{word}»", word=word)
            if res:
                ss["mine_res_" + key] = (text, res)
                pr.answer_word(P, word, res["score"] >= 4)
                pr.exercise(P, "dictionary", res["score"], 5, word, [e.get("rule", "") for e in res["errors"]])
        if ss.get("mine_res_" + key):
            render_check(ss["mine_res_" + key][1], ss["mine_res_" + key][0])
            feedback("mine_" + key, "словарь")
    with st.expander("🎨 Нарисуй картинку к слову (ИИ)"):
        st.caption("Дополнительная функция: если художник занят, остальное работает как обычно.")
        draw_block(word, card["simple"], "draw_dict")


def phrase_detail(name):
    p = kb.PHRASE_INDEX[name]
    picture = images.ready(name)
    scene = "" if picture else visual(None, "", p["scene"])
    c1, c2 = st.columns([12, 1])
    c1.markdown(f"""<div class="card{' wc' if picture else ''}">{visual(picture, name)}<div>
<div style="display:flex;justify-content:space-between;flex-wrap:wrap"><div><span class="chip">{esc(kb.PHRASE_CAT[name])}</span>
<h2>{esc(p['phrase'].capitalize())}</h2><p style="font-size:1.1rem;margin:6px 0"><b>Значение:</b> {esc(p['meaning'])}</p>
<div class="kz">🇰🇿 Қазақша: <b>{esc(p['kz'])}</b></div></div>{scene}</div>
<div class="example"><b>Пример:</b> <i>{esc(p['example'])}</i></div><span class="badge">✅ из проверенной базы</span></div></div>""",
                unsafe_allow_html=True)
    with c2:
        speak(f"{p['phrase']}. {p['example']}")
    if name not in P["phrases"]:
        P["phrases"][name] = {"ok": 0, "bad": 0}

    t1, t2 = st.tabs(["✅ Проверь себя", "✍️ Моё предложение"])
    with t1:
        rnd = random.Random(name)
        others = rnd.sample([x for x in kb.PHRASES if x["phrase"] != name], 2)
        opts = [p["meaning"]] + [o["meaning"] for o in others]
        rnd.shuffle(opts)
        options_quiz("pq_" + name, [(f"Что значит «{name}»?", opts, p["meaning"])],
                     lambda r: (pr.answer_phrase(P, name, r[0]),
                                pr.exercise(P, "phrase_quiz", int(r[0]), 1, name)),
                     explain=f"«{p['phrase'].capitalize()}» значит «{p['meaning']}». Например: {p['example']}")
        if ss.get("pq_" + name + "_done") and st.button("Ещё раз", key="pq_again"):
            reset("pq_" + name)
            st.rerun()
    with t2:
        st.write(f"Придумай ситуацию и составь предложение с выражением **«{name}»**.")
        text = st.text_area("Предложение", key="ph_" + name, label_visibility="collapsed", height=80)
        if st.button("Проверить", type="primary", key="ph_btn") and safe_input(text):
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
    st.header("🧩 Мир фразеологизмов")
    st.caption("Устойчивые выражения нельзя переводить по словам — их значение нужно запомнить целиком.")
    if ss.get("phrase_open"):
        st.button("← Все выражения", on_click=lambda: ss.pop("phrase_open", None))
        phrase_detail(ss.phrase_open)
        return
    c1, c2 = st.columns([2, 3])
    q = kb.norm(c1.text_input("Поиск", placeholder="🔎 Найти выражение", label_visibility="collapsed"))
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
            art = (f'<img src="data:image/jpeg;base64,{b64(path)}" alt="{esc(p["phrase"])}">' if path
                   else f'<div class="ph" style="background:var(--yellow-l)">{esc(p["scene"])}</div>')
            done = "✅ " if P["phrases"].get(p["phrase"], {}).get("ok") else ""
            col.markdown(f'<div class="sec">{art}<div class="b"><b>{done}{esc(p["phrase"].capitalize())}</b>'
                         f'<div>{esc(kb.PHRASE_CAT[p["phrase"]])}</div></div></div>', unsafe_allow_html=True)
            col.button("Узнать значение", key="po_" + p["phrase"], width="stretch", on_click=go,
                       args=("phrases",), kwargs={"phrase_open": p["phrase"]})


def mistake_exercise(m, key):
    task, answer = m["exercise"]
    c1, c2 = st.columns([3, 1], vertical_alignment="bottom")
    given = c1.text_input("🏋️ Попробуй сам: " + task, key=key)
    if c2.button("Проверить", key=key + "_btn") and given.strip():
        ok = brain.answer_ok(given, answer)
        pr.exercise(P, "mistakes", int(ok), 1, m["id"], [] if ok else [m["type"]])
        ss[key + "_res"] = ok
    if key + "_res" in ss:
        (st.success("Верно! 🎉") if ss[key + "_res"] else st.error(f"Пока нет. Правильно: **{answer}**"))


def mistake_block(m, key):
    trio(m["wrong"], m["right"], esc(m["why"]) + (f"<br>🇰🇿 {esc(m['kz'])}" if m["kz"] else ""))
    mistake_exercise(m, key)


def page_mistakes():
    st.header("✏️ Не переводи дословно")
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
            st.markdown("##### ✅ Это типичная ошибка из нашей базы")
            mistake_block(m, "ml_" + m["id"])

    st.subheader("📚 Типичные ошибки")
    types = sorted({m["type"] for m in kb.MISTAKES})
    for tab, t in zip(st.tabs(types), types):
        with tab:
            for m in [m for m in kb.MISTAKES if m["type"] == t]:
                with st.expander(f"❌ {m['wrong']}  →  ✔ {m['right']}"):
                    mistake_block(m, "mc_" + m["id"])


def page_pictures():
    st.header("🖼️ Слово в картинке")
    st.caption("Визуальный словарь: смотри на картинку, слушай слово и запоминай без перевода.")
    c1, c2 = st.columns([2, 3])
    q = kb.norm(c1.text_input("Поиск", placeholder="🔎 Найти слово", label_visibility="collapsed", key="pic_q"))
    cat = c2.pills("Тема", ["Все", *kb.WORD_CATEGORIES], default="Все", label_visibility="collapsed", key="pic_cat")
    words = [w for w in kb.WORDS if (cat in (None, "Все") or kb.WORD_CAT[w["word"]] == cat)
             and (not q or q in kb.norm(w["word"]) or q in kb.norm(w["kz"]))]
    fkey = f"{cat}|{q}"
    if not words:
        mascot_says("Такого слова нет в визуальном словаре. Найди его в «Умном словаре» или нарисуй ниже!")
    t1, t2, t3 = st.tabs(["👀 Карточки", "🧩 Сопоставь", "🎨 Нарисуй слово"])
    with t1:
        if words:
            if ss.get("lesson_f") != fkey:
                ss.lesson_f, ss.lesson_i = fkey, 0
            i = ss.lesson_i % len(words)
            w = words[i]
            st.progress((i + 1) / len(words), text=f"{kb.WORD_CAT[w['word']]} · слово {i + 1} из {len(words)}")
            picture = images.ready(w["word"])
            c1, c2 = st.columns([12, 1])
            c1.markdown(f"""<div class="card{' wc' if picture else ''}">{visual(picture, w['word'], w['scene'], "5rem")}<div>
<h2>{esc(w['word'].capitalize())}</h2><div class="kz">🇰🇿 {esc(w['kz'])}</div>
<p style="margin:6px 0;font-size:1.05rem">{esc(w['simple'])}</p><div class="example"><b>Пример:</b> <i>{esc(w['example'])}</i></div></div></div>""",
                        unsafe_allow_html=True)
            with c2:
                speak(f"{w['word']}. {w['example']}")
            b1, b2, b3 = st.columns(3)
            b1.button("← Назад", width="stretch", on_click=lambda: ss.update(lesson_i=ss.lesson_i - 1))
            b2.button("📘 В словарь", width="stretch", on_click=go, args=("dict",), kwargs={"dict_query": w["word"]})
            if b3.button("Далее →", type="primary", width="stretch"):
                pr.see_word(P, w["word"])
                ss.lesson_i += 1
                st.rerun()
            if st.button("✨ Расскажи историю по картинке"):
                ss["pic_" + w["word"]] = ai(brain.picture_story, w["word"], w["simple"])
            if ss.get("pic_" + w["word"]):
                st.info(ss["pic_" + w["word"]])
                feedback("pic_" + w["word"], "картинки")
    with t2:
        pool = [w for w in words if images.ready(w["word"])] or words
        if len(pool) < 3:
            st.caption("Для задания нужно хотя бы 3 слова — выбери тему «Все».")
        else:
            ss.setdefault("match_seed", random.randint(0, 10**6))
            rnd = random.Random(ss.match_seed)
            picks = rnd.sample(pool, min(4, len(pool)))
            names = sorted(x["word"] for x in picks)
            st.write("Подбери к каждой картинке подходящее слово.")
            mkey = f"match_{ss.match_seed}_{fkey}"
            with st.form(mkey, border=False):
                for col, x in zip(st.columns(len(picks)), picks):
                    col.markdown(visual(images.ready(x["word"]), "картинка", x["scene"], "4rem"), unsafe_allow_html=True)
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
                    (col.success if ok else col.error)(("✔ " if ok else "Это: ") + x["word"])
                if all(right):
                    st.balloons()
            if st.button("Новое задание ➡️"):
                ss.match_seed = random.randint(0, 10**6)
                st.rerun()
    with t3:
        st.write("Напиши любое русское слово или выражение — ИИ придумает ситуацию и нарисует картинку.")
        word = st.text_input("Слово для рисунка", max_chars=40, placeholder="Например: дружба, ломать голову",
                             key="draw_word").strip()
        if word and safe_input(word):
            base = kb.find_word(word)
            draw_block(base["word"] if base else word, base["simple"] if base else "", "draw_free")
    st.caption("Картинки нарисованы ИИ (Pollinations) и могут быть неточными — если картинка не подходит к слову, "
               "скажи учителю. Новые рисунки появляются только по кнопке и не сохраняются на сервере.")


def next_speech_task():
    li, si = ss.sp_li + 1, ss.sp_si
    if li >= len(kb.LEVELS):
        li, si = 0, (si + 1) % len(kb.SITUATIONS)
    ss.sp_li, ss.sp_si = li, si


def page_speech():
    st.header("🗣️ Собери свою речь")
    st.caption("Пять уровней: предложение → продолжение → ответ на вопрос → диалог → рассказ.")
    ss.setdefault("sp_si", 0)
    ss.setdefault("sp_li", 0)
    titles = [f"{s['scene']} {s['title']}" for s in kb.SITUATIONS]
    c1, c2 = st.columns([3, 2])
    si = c1.selectbox("Ситуация", range(len(titles)), format_func=lambda i: titles[i], key="sp_si")
    li = c2.selectbox("Уровень", range(len(kb.LEVELS)), format_func=lambda i: f"{i + 1}. {kb.LEVELS[i][0]}",
                      key="sp_li")
    s = kb.SITUATIONS[si]
    learned = [w for w in P["words"] if w not in s["words"]]
    word = s["words"][0]
    if li == 0:
        word = st.selectbox("Слово для предложения", s["words"] + learned)
    task = kb.LEVELS[li][1].format(word=word, starter=s["starter"], question=s["question"],
                                   words=", ".join(s["words"]))
    picture = images.ready(s["title"])
    pc, tc = st.columns([2, 3], vertical_alignment="center") if picture else (None, st.container())
    if pc:
        pc.markdown(visual(picture, s["title"]), unsafe_allow_html=True)
    tc.markdown(f'<div class="card">{"" if picture else visual(None, "", s["scene"])}'
                f'<p style="font-size:1.15rem"><b>Ситуация:</b> {esc(s["context"])}</p>'
                f'<p style="font-size:1.05rem"><b>Задание:</b> {esc(task)}</p></div>', unsafe_allow_html=True)
    key = f"sp_{si}_{li}_{word}"
    text = st.text_area("Твой ответ", key=key, height=140 if li >= 3 else 90, placeholder="Напиши свой ответ здесь…")
    if st.button("Проверить ответ ✍️", type="primary") and safe_input(text):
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
        st.button("Следующее задание →", type="primary", on_click=next_speech_task)


SECTION_NAMES = {"dictionary": "Словарь", "phrases": "Фразеологизмы", "phrase_quiz": "Фразеологизмы (тест)",
                 "mistakes": "Ошибки", "mistakes_ai": "Ошибки (ИИ)", "speech": "Речь", "matching": "Картинки"}


def ring(share, label):
    r, c = 70, 2 * 3.1416 * 70
    arc = (f'<circle cx="90" cy="90" r="{r}" fill="none" stroke="url(#g)" stroke-width="14" stroke-linecap="round" '
           f'stroke-dasharray="{c * share:.1f} {c:.1f}" transform="rotate(-90 90 90)"/>') if share > 0 else ""
    return f"""<svg viewBox="0 0 180 180" width="170" role="img" aria-label="{label}">
<defs><linearGradient id="g" x1="0" x2="1"><stop offset="0" stop-color="#F5C443"/><stop offset="1" stop-color="#12876F"/></linearGradient></defs>
<circle cx="90" cy="90" r="{r}" fill="none" stroke="#EFE9DC" stroke-width="14"/>{arc}
<text x="90" y="92" text-anchor="middle" font-size="34" font-weight="800" fill="#23313F" font-family="Inter">{share * 100:.0f}%</text>
<text x="90" y="116" text-anchor="middle" font-size="12" fill="#5F6B76" font-family="Inter">{label}</text></svg>"""


def fmt_time(ts):
    return datetime.datetime.fromtimestamp(ts).strftime("%d.%m %H:%M") if ts else ""


def page_route():
    st.header("🧭 Мой словарный маршрут")
    rep = pr.to_repeat(P, 50)
    with st.container(key="stats"):
        stats = [("📘", len(P["words"]), "Изучено слов", "blue"), ("⭐", len(pr.mastered(P)), "Освоено слов", "mint"),
                 ("🔁", len(rep), "Нужно повторить", "yellow")]
        for col, (i, n, l, cls) in zip(st.columns(3), stats):
            col.markdown(f'<div class="stat {cls}"><div class="i">{i}</div><div class="n">{n}</div><div class="l">{l}</div></div>',
                         unsafe_allow_html=True)

    name, share, caption = level_box()
    c1, c2 = st.columns([1, 3], vertical_alignment="center")
    c1.markdown(f'<div style="text-align:center">{ring(share, "до след. уровня")}</div>', unsafe_allow_html=True)
    with c2:
        st.markdown(f"#### Уровень: {name}")
        st.caption(caption)
        got = set(pr.achievements(P))
        st.markdown("".join(f'<div class="ach {"" if t in got else "off"}"><div class="m">{t.split()[0]}</div>'
                            f'{esc(" ".join(t.split()[1:]))}</div>' for _, t, _ in pr.ACHIEVEMENTS),
                    unsafe_allow_html=True)

    t1, t2, t3, t4 = st.tabs(["📒 Мои слова", "🧩 Фразеологизмы", "📝 Упражнения", "🕓 История"])
    with t1:
        if not P["words"] and not P["saved"]:
            mascot_says("Здесь появятся твои слова. Открой «Умный словарь» и найди первое слово!")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**🔁 Нужно повторить**")
            if not rep:
                st.caption("Пока нечего повторять.")
            for w in rep[:12]:
                st.button(f"Повторить «{w}»", key="rep_" + w, on_click=go, args=("dict",), kwargs={"dict_query": w})
        with c2:
            st.markdown("**📒 Мой словарь** (добавленные слова)")
            st.markdown(chips(P["saved"]), unsafe_allow_html=True)
            st.markdown("**✅ Освоенные слова**")
            st.markdown(chips(pr.mastered(P), "green"), unsafe_allow_html=True)
            st.markdown("**⚠️ Часто путаю**")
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
            st.bar_chart({k or "другое": v for k, v in P["mistake_types"].items()}, color="#12876F")
    with t4:
        events = [(s["last"], f"📘 Слово «{w}»") for w, s in P["words"].items() if s["last"]]
        events += [(e.get("time", 0), f"📝 {SECTION_NAMES.get(e['section'], e['section'])}: {e['title']} — "
                                      f"{e['score']}/{e['max']}") for e in P["exercises"]]
        by_day = {}
        for ts, text in sorted(events, reverse=True)[:60]:
            by_day.setdefault(datetime.datetime.fromtimestamp(ts).strftime("%d.%m.%Y"), []).append(text)
        if not by_day:
            st.caption("История занятий пока пуста.")
        for day, items in by_day.items():
            st.markdown(f"**{day}**  \n" + "  \n".join(items))

    st.subheader("💾 Сохранение")
    st.caption("Прогресс автоматически сохраняется в этом браузере и останется после выхода с сайта. "
               "Чтобы продолжить на другом устройстве — скачай файл и загрузи его там. "
               "Если компьютер общий (например, в школе), нажми «Стереть мои данные» в конце занятия.")
    c1, c2, c3 = st.columns(3)
    c1.download_button("⬇️ Скачать мой прогресс", pr.dump(P), "soz_kopiri_progress.json", "application/json",
                       width="stretch")
    up = c2.file_uploader("Загрузить файл прогресса", type="json", label_visibility="collapsed")
    if c3.button("🗑️ Стереть мои данные на этом устройстве", width="stretch"):
        wipe_storage()
        st.rerun()
    if up and ss.get("loaded_file") != up.file_id:
        try:
            ss.progress = pr.load(up.getvalue().decode("utf-8"))
            ss.loaded_file = up.file_id
            st.success("Прогресс загружен!")
            st.rerun()
        except (ValueError, UnicodeDecodeError) as e:
            st.error(str(e) if isinstance(e, ValueError) and str(e).startswith(("Это", "Файл")) else
                     "Не удалось прочитать файл.")

    if ss.feedback:
        st.subheader("📝 Оценки ответов ИИ (для тестирования)")
        good = sum(f["rating"] for f in ss.feedback)
        st.write(f"👍 {good} · 👎 {len(ss.feedback) - good}")
        buf = io.StringIO()
        w = csv.DictWriter(buf, fieldnames=["section", "rating", "item"])
        w.writeheader()
        w.writerows(ss.feedback)
        st.download_button("⬇️ Скачать оценки (CSV)", buf.getvalue(), "feedback.csv", "text/csv")


QUICK = [("💡 Объясни слово", "Объясни слово «искренний»."),
         ("✏️ Проверь предложение", "Проверь предложение: Моя брат хороший."),
         ("📝 Придумай пример", "Придумай пример со словом «доброта»."),
         ("📚 Помоги с грамматикой", "Помоги с грамматикой: когда говорят «мой», а когда «моя»?")]


def page_assistant():
    st.header("🤖 ИИ-помощник Көпір")
    ss.setdefault("chat", [])
    mascot_says("<b>Сәлем! 👋</b> Я Көпір — учитель русского языка. Объясню слово, исправлю ошибку, придумаю пример "
                "или упражнение. Пиши по-русски или по-казахски — или выбери готовый вопрос:", 96)
    with st.container(key="quick"):
        for col, (label, ex) in zip(st.columns(len(QUICK)), QUICK):
            col.button(label, key="ex_" + label, width="stretch", on_click=go, args=("chat",),
                       kwargs={"chat_pending": ex}, help=ex)
    for i, m in enumerate(ss.chat):
        with st.chat_message("user" if m["role"] == "user" else "assistant", avatar=None if m["role"] == "user" else "🤖"):
            if m.get("intent"):
                st.caption("Тип запроса: " + brain.INTENTS[m["intent"]])
            st.markdown(m["text"])
            if m["role"] == "model":
                feedback(f"chat_{i}", "помощник")
    if ss.chat and st.button("🧹 Начать новый разговор"):
        ss.chat = []
        st.rerun()

    q = st.chat_input("Напиши сообщение…") or ss.pop("chat_pending", None)
    if q and safe_input(q):
        intent = brain.route(q)
        ss.chat.append({"role": "user", "text": q, "intent": intent})
        local = kb.find_mistakes(q) if intent == "mistake" else []
        prefix = "".join(f"✅ **Из базы ошибок:** «{m['wrong']}» → **«{m['right']}»**. {m['why']}\n\n"
                         f"Попробуй сам: {m['exercise'][0]}\n\n" for m in local)
        history = [{"role": m["role"], "text": m["text"]} for m in ss.chat[:-1]]
        answer = prefix if local else ai(brain.chat, q, history)
        if answer:
            ss.chat.append({"role": "model", "text": answer})
        st.rerun()
    st.caption("ℹ️ Ответы ИИ могут содержать ошибки — сверяй их с учебником и учителем. "
               "Не пиши своё имя, адрес и телефон.")


def page_about():
    st.header("ℹ️ О проекте")
    st.markdown(f"""
**СӨЗ КӨПІРІ — Мост слов** — образовательный сайт с искусственным интеллектом для учащихся 5–6 классов
казахских школ, изучающих русский язык. Путь ученика: *незнакомое слово → значение → пример → упражнение →
своё предложение → самостоятельная речь.*

**Как работает ИИ.** Запрос сначала обрабатывает интеллектуальный модуль: правила определяют тип запроса
(слово, фразеологизм, типичная ошибка, предложение, вопрос), затем подключается проверенная база
({len(kb.WORDS)} слов, {len(kb.PHRASES)} фразеологизмов, {len(kb.MISTAKES)} типичных ошибок, {len(kb.SITUATIONS)} речевых ситуаций).
Если ответа нет в базе, используется языковая модель Google Gemini с системной инструкцией «терпеливого учителя»;
найденные в базе материалы передаются модели как опора. Ответы ИИ помечаются, ответы из базы — отмечены ✅.
Чат помнит контекст текущего разговора.

**Картинки.** Иллюстрации к словам, фразеологизмам и ситуациям заранее сгенерированы ИИ (Pollinations)
и проходят проверку командой; если картинки нет, показывается эмодзи-сцена. По кнопке «🎨 Нарисуй» Gemini
придумывает сцену, а Pollinations рисует новую картинку. Озвучивание — встроенный голос браузера.

**Безопасность и данные.** Личные данные (ИИН, телефон, e-mail) блокируются до отправки в ИИ; регистрация не нужна;
прогресс хранится только в браузере ученика (localStorage) и в файле, который он сам скачивает; ключ API хранится
на сервере; помощник отвечает только на темы русского языка.

**Авторы:** Ақжол Жанат, Анвар Динара, Ибрагим Қызжібек, Иристаева Лобар — группа 6В01704 24-111, 3 курс,
ОП 6B01704 «Русский язык и литература в школах с нерусским языком обучения», КазНацЖенПУ.
**Руководитель:** Тазабекова Парасат Кадыркуловна. Дисциплина «Основы искусственного интеллекта», 2026.
""")


PAGES = {"home": ("🏠 Главная", page_home), "dict": ("📘 Словарь", page_dictionary),
         "phrases": ("🧩 Фразеологизмы", page_phrases), "mistakes": ("✏️ Не дословно", page_mistakes),
         "pictures": ("🖼️ Картинки", page_pictures), "speech": ("🗣️ Речь", page_speech),
         "route": ("🧭 Мой маршрут", page_route), "chat": ("🤖 ИИ-помощник", page_assistant)}

if not ss.started:
    page_welcome()
    save_storage()
    st.stop()

st.markdown(f'<div class="topbar">{LOGO.format(w=46)}<div><b>СӨЗ КӨПІРІ</b> <span>· Мост слов</span></div>'
            f'<div style="margin-left:auto" class="muted">⭐ {P["xp"]} XP</div></div>', unsafe_allow_html=True)
with st.container(key="topnav"):
    for col, (pid, (label, _)) in zip(st.columns(len(PAGES)), PAGES.items()):
        col.button(label, key="nav_" + pid, on_click=go, args=(pid,),
                   type="primary" if ss.page == pid else "secondary")

(page_about if ss.page == "about" else PAGES.get(ss.page, PAGES["home"])[1])()
st.markdown('<div class="ornament"></div><div class="note">СӨЗ КӨПІРІ — учебный прототип. ИИ может ошибаться: '
            'проверяй ответы с учителем. Не вводи личные данные.</div>', unsafe_allow_html=True)
st.button("ℹ️ О проекте и авторах", key="nav_about", on_click=go, args=("about",))
save_storage()
