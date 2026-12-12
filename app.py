"""СӨЗ КӨПІРІ — Мост слов. ИИ-помощник по русскому языку для 5–6 классов казахских школ."""
import csv
import html
import io
import random

import streamlit as st

import brain
import guard
import kb
import progress as pr
from llm import LLMError

st.set_page_config(page_title="СӨЗ КӨПІРІ — Мост слов", page_icon="🌉", layout="wide")

ss = st.session_state
ss.setdefault("page", "🏠 Главная")
ss.setdefault("progress", pr.new())
ss.setdefault("cards", {})
ss.setdefault("feedback", [])
ss.setdefault("ai_calls", 0)
P = ss.progress
AI_LIMIT = 80

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Nunito:wght@400;600;800&display=swap');
html, body, [class*="css"], .stMarkdown, button, input, textarea {
  font-family: 'Nunito', 'Apple Color Emoji', 'Segoe UI Emoji', 'Noto Color Emoji', sans-serif; }
.block-container { padding-top: 1.6rem; max-width: 1100px; }
.stButton > button { border-radius: 12px; min-height: 2.8rem; font-weight: 600; height: auto; }
.stButton > button p { white-space: normal; text-align: left; }
.st-key-tiles .stButton > button { min-height: 4.6rem; justify-content: flex-start; padding: 10px 16px; }
.hero { display:flex; gap:18px; align-items:center; background:linear-gradient(120deg,#e6f7fb,#fff6d9);
        border-radius:20px; padding:20px 24px; margin-bottom:12px; }
.hero h1 { margin:0; font-size:2.1rem; color:#0b4f6c; }
.hero p { margin:4px 0 0; color:#34515e; font-size:1.05rem; }
.card { background:#fff; border:1px solid #dfe9ee; border-radius:18px; padding:18px 22px; margin:8px 0 12px;
        box-shadow:0 2px 6px rgba(11,79,108,.06); }
.card h2 { margin:0 0 2px; color:#0b4f6c; font-size:1.9rem; }
.muted { color:#5d7480; font-size:.95rem; }
.kz { background:#fff6d9; border-radius:10px; padding:6px 12px; display:inline-block; margin:6px 0; }
.chip { display:inline-block; background:#e6f7fb; color:#0b4f6c; border-radius:999px; padding:3px 12px;
        margin:3px 4px 3px 0; font-size:.92rem; }
.chip.red { background:#fde8e8; color:#9b1c1c; } .chip.green { background:#e3f6e8; color:#1d6b35; }
.scene { font-size:3.4rem; line-height:1.2; }
.wrong { background:#fde8e8; border-radius:10px; padding:8px 12px; text-decoration:line-through; color:#9b1c1c; }
.right { background:#e3f6e8; border-radius:10px; padding:8px 12px; color:#1d6b35; font-weight:700; }
.badge { font-size:.8rem; border-radius:6px; padding:2px 8px; background:#e3f6e8; color:#1d6b35; }
.badge.ai { background:#fff3cd; color:#7a5b00; }
.note { font-size:.85rem; color:#5d7480; border-top:1px solid #e5edf0; margin-top:28px; padding-top:8px; }
</style>""", unsafe_allow_html=True)

LOGO = """<svg width="64" height="64" viewBox="0 0 64 64" aria-label="СӨЗ КӨПІРІ">
<rect width="64" height="64" rx="16" fill="#0b8fb3"/>
<path d="M8 44 Q32 14 56 44" stroke="#fec50c" stroke-width="5" fill="none" stroke-linecap="round"/>
<path d="M6 46 H58" stroke="#fff" stroke-width="4" stroke-linecap="round"/>
<path d="M18 46 V33 M32 46 V27 M46 46 V33" stroke="#fff" stroke-width="3"/></svg>"""

esc = html.escape


# ---------- общие компоненты ----------

def go(page, **values):
    """Переход между разделами; применяется до отрисовки меню."""
    ss.goto = page
    for k, v in values.items():
        ss[k] = v


def ai(fn, *args, **kw):
    """Единая точка вызова ИИ: лимит, спиннер, понятная ошибка."""
    if ss.ai_calls >= AI_LIMIT:
        st.warning("На сегодня запросов к ИИ достаточно. Отдохни и повтори слова в разделе «Мой маршрут» 🙂")
        return None
    try:
        with st.spinner("Көпір думает…"):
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


def word_card_html(c, source):
    badge = ('<span class="badge">✅ из проверенной базы</span>' if source == "base"
             else '<span class="badge ai">✨ создано ИИ — сверь с учителем</span>')
    return f"""<div class="card">
<div style="display:flex;justify-content:space-between;gap:12px;flex-wrap:wrap">
<div><h2>{esc(c['word'].capitalize())}</h2><div class="muted">{esc(c['pos'])}</div>
<div class="kz">🇰🇿 Қазақша: <b>{esc(c['kz'])}</b></div></div>
<div class="scene">{esc(c.get('scene', ''))}</div></div>
<p style="font-size:1.1rem;margin:10px 0 4px"><b>Простыми словами:</b> {esc(c['simple'])}</p>
<p><b>Пример:</b> <i>{esc(c['example'])}</i></p>
<p><b>Синонимы:</b> {chips(c.get('syn', []), 'green')}<br><b>Антонимы:</b> {chips(c.get('ant', []), 'red')}<br>
<b>Сочетания:</b> {chips(c.get('coll', []))}</p>{badge}</div>"""


def options_quiz(key, questions, on_done):
    """questions: [(текст, варианты, верный)]. on_done(results) вызывается один раз после проверки."""
    done = ss.get(key + "_done")
    with st.form(key + "_form"):
        for i, (q, opts, _) in enumerate(questions):
            st.markdown(f"**{i + 1}. {q}**")
            st.radio("ответ", opts, index=None, key=f"{key}_{i}", label_visibility="collapsed", disabled=bool(done))
        sent = st.form_submit_button("Проверить", type="primary", disabled=bool(done))
    if sent:
        results = [ss.get(f"{key}_{i}") == right for i, (_, _, right) in enumerate(questions)]
        ss[key + "_done"] = results
        on_done(results)
        st.rerun()
    if done:
        for (q, _, right), ok in zip(questions, done):
            (st.success if ok else st.error)(("Верно: " if ok else "Правильный ответ: ") + right)
        n = sum(done)
        st.metric("Результат", f"{n} из {len(done)}")
        if n == len(done):
            st.balloons()


def reset(prefix):
    for k in [k for k in ss if k.startswith(prefix)]:
        del ss[k]


def render_check(res):
    """Вывод проверки текста: исправление, ошибки с причинами, упражнение."""
    stars = "⭐" * res["score"] + "☆" * (5 - res["score"])
    st.markdown(f"### {stars}")
    if res.get("praise"):
        st.success("👏 " + res["praise"])
    if res["errors"]:
        st.markdown(f'<div class="right">✔ {esc(res.get("corrected", ""))}</div>', unsafe_allow_html=True)
        for e in res["errors"]:
            with st.container(border=True):
                st.markdown(f'<span class="chip red">{esc(e["wrong"])}</span> → '
                            f'<span class="chip green">{esc(e.get("right", ""))}</span> '
                            f'<span class="muted">{esc(e.get("rule", ""))}</span>', unsafe_allow_html=True)
                st.write("Почему? " + e.get("why", ""))
                if e.get("kz"):
                    st.caption("🇰🇿 " + e["kz"])
    else:
        st.markdown('<div class="right">✔ Ошибок не найдено!</div>', unsafe_allow_html=True)
    if res.get("tip"):
        st.info("💡 " + res["tip"])
    pr_ = res.get("practice") or {}
    if pr_.get("task"):
        st.markdown(f"**Попробуй сам:** {pr_['task']}")
        with st.expander("Показать ответ"):
            st.write(pr_.get("answer", ""))


# ---------- разделы ----------

SECTIONS = {
    "📖 Умный словарь": "Перевод, объяснение, примеры и «Проверь себя»",
    "🧩 Мир фразеологизмов": "Устойчивые выражения с казахскими пояснениями",
    "🚫 Не переводи дословно": "Типичные ошибки: почему так нельзя и как правильно",
    "🖼️ Слово в картинке": "Пойми слово по картинке-ситуации",
    "🗣️ Собери свою речь": "От предложения до рассказа — ИИ проверит",
    "🧭 Мой маршрут": "Прогресс, повторение и достижения",
    "💬 ИИ-помощник": "Спроси по-русски или по-казахски",
}


def page_home():
    st.markdown(f"""<div class="hero">{LOGO}<div><h1>СӨЗ КӨПІРІ · Мост слов</h1>
<p>Русский без барьеров: от незнакомого слова — к своей речи.</p></div></div>""", unsafe_allow_html=True)
    st.markdown("#### Сәлем! Привет! 👋 Какое слово ты хочешь понять сегодня?")
    with st.form("home_search", border=False):
        c1, c2 = st.columns([5, 1])
        q = c1.text_input("Поиск", placeholder="Например: отважный, бить баклуши, Моя брат хороший",
                          label_visibility="collapsed")
        sent = c2.form_submit_button("Найти 🔎", type="primary", width="stretch")
    if sent and safe_input(q):
        intent = brain.route(q)
        target = {"word": ("📖 Умный словарь", "dict_query"), "phrase": ("🧩 Мир фразеологизмов", "phrase_query"),
                  "mistake": ("🚫 Не переводи дословно", "mist_query"), "check": ("🚫 Не переводи дословно", "mist_query"),
                  "question": ("💬 ИИ-помощник", "chat_pending")}[intent]
        extra = {"mist_auto": True} if intent == "check" else {}
        ss.pop("mist_ai", None)
        go(target[0], **{target[1]: q}, **extra)
        st.toast(brain.INTENTS[intent])
        st.rerun()

    with st.container(key="tiles"):
        items = list(SECTIONS.items())
        for row in range(0, len(items), 2):
            for col, (name, desc) in zip(st.columns(2), items[row:row + 2]):
                col.button(f"**{name}** — {desc}", key="home_" + name, width="stretch", on_click=go, args=(name,))

    st.markdown("#### 🧭 Мой прогресс")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Изучено слов", len(P["words"]))
    m2.metric("Освоено", len(pr.mastered(P)))
    m3.metric("Фразеологизмов", len(P["phrases"]))
    m4.metric("Уровень", pr.level(P)[0].split(" · ")[0])
    rep = pr.to_repeat(P, 4)
    if rep:
        st.caption("Повтори: " + ", ".join(rep))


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
    st.header("📖 Умный словарь")
    st.caption("Незнакомое слово → значение → пример → упражнение → своё предложение")
    with st.form("dict_form", border=False):
        c1, c2 = st.columns([5, 1])
        q = c1.text_input("Слово", value=ss.get("dict_query", ""), placeholder="Введи русское слово",
                          label_visibility="collapsed")
        sent = c2.form_submit_button("Найти", type="primary", width="stretch")
    with st.expander("Слова из базы (52)"):
        st.markdown(chips(sorted(w["word"] for w in kb.WORDS)), unsafe_allow_html=True)
    if sent:
        ss.dict_query = q
    query = ss.get("dict_query", "").strip()
    if not query or not safe_input(query):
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
    st.markdown(word_card_html(card, source), unsafe_allow_html=True)

    t1, t2, t3 = st.tabs(["🪄 Объясни проще", "✅ Проверь себя", "✍️ Моё предложение"])
    with t1:
        if st.button("Объясни проще", key="simpler_btn"):
            ss["simple_" + key] = ai(brain.simpler, card)
        if ss.get("simple_" + key):
            st.info(ss["simple_" + key])
            feedback("simple_" + key, "словарь")
    with t2:
        qkey = "dq_" + key
        options_quiz(qkey, dict_quiz_questions(card),
                     lambda r: pr.answer_word(P, card["word"], all(r)))
        if ss.get(qkey + "_done") and st.button("Пройти ещё раз"):
            reset(qkey)
            st.rerun()
    with t3:
        st.write(f"Составь своё предложение со словом **«{card['word']}»**.")
        text = st.text_area("Предложение", key="mine_" + key, label_visibility="collapsed", height=80)
        if st.button("Проверить предложение", type="primary", key="mine_btn") and safe_input(text):
            res = ai(brain.check_text, text, task=f"Составить предложение со словом «{card['word']}»",
                     word=card["word"])
            if res:
                ss["mine_res_" + key] = res
                pr.answer_word(P, card["word"], res["score"] >= 4)
                pr.exercise(P, "dictionary", res["score"], 5, card["word"], [e.get("rule", "") for e in res["errors"]])
        if ss.get("mine_res_" + key):
            render_check(ss["mine_res_" + key])
            feedback("mine_" + key, "словарь")


def page_phrases():
    st.header("🧩 Мир фразеологизмов")
    st.caption("Устойчивые выражения нельзя переводить по словам — их значение нужно запомнить целиком.")
    names = [p["phrase"] for p in kb.PHRASES]
    found = kb.find_phrase(ss.get("phrase_query", "")) if ss.get("phrase_query") else None
    idx = names.index(found["phrase"]) if found else 0
    name = st.selectbox("Выбери выражение", names, index=idx)
    p = kb.PHRASE_INDEX[name]
    st.markdown(f"""<div class="card"><div style="display:flex;justify-content:space-between;flex-wrap:wrap">
<div><h2>{esc(p['phrase'].capitalize())}</h2><p style="font-size:1.1rem"><b>Значение:</b> {esc(p['meaning'])}</p>
<div class="kz">🇰🇿 Қазақша: <b>{esc(p['kz'])}</b></div></div><div class="scene">{esc(p['scene'])}</div></div>
<p><b>Пример:</b> <i>{esc(p['example'])}</i></p><span class="badge">✅ из проверенной базы</span></div>""",
                unsafe_allow_html=True)

    t1, t2 = st.tabs(["✅ Проверь себя", "✍️ Моё предложение"])
    with t1:
        rnd = random.Random(name)
        others = rnd.sample([x for x in kb.PHRASES if x["phrase"] != name], 3)
        m_opts = [p["meaning"]] + [o["meaning"] for o in others]
        k_opts = [p["kz"]] + [o["kz"] for o in others]
        rnd.shuffle(m_opts)
        rnd.shuffle(k_opts)
        qs = [(f"Что значит «{name}»?", m_opts, p["meaning"]),
              (f"Какое казахское выражение ближе по смыслу к «{name}»?", k_opts, p["kz"])]
        options_quiz("pq_" + name, qs, lambda r: pr.answer_phrase(P, name, all(r)))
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
                ss["ph_res_" + name] = res
                pr.answer_phrase(P, name, res["score"] >= 4)
                pr.exercise(P, "phrases", res["score"], 5, name, [e.get("rule", "") for e in res["errors"]])
        if ss.get("ph_res_" + name):
            render_check(ss["ph_res_" + name])
            feedback("ph_" + name, "фразеологизмы")

    with st.expander("Все выражения"):
        for x in kb.PHRASES:
            st.markdown(f"**{x['phrase']}** — {x['meaning']}  \n<span class='muted'>🇰🇿 {esc(x['kz'])}</span>",
                        unsafe_allow_html=True)


def mistake_block(m, key):
    st.markdown(f'<div class="wrong">{esc(m["wrong"])}</div><div class="right" style="margin-top:6px">'
                f'✔ {esc(m["right"])}</div>', unsafe_allow_html=True)
    st.markdown(f"**Почему?** {m['why']}")
    if m["kz"]:
        st.caption("🇰🇿 " + m["kz"])
    task, answer = m["exercise"]
    c1, c2 = st.columns([3, 1])
    given = c1.text_input("Попробуй сам: " + task, key=key)
    if c2.button("Проверить", key=key + "_btn") and given.strip():
        ok = brain.answer_ok(given, answer)
        pr.exercise(P, "mistakes", int(ok), 1, m["id"], [] if ok else [m["type"]])
        ss[key + "_res"] = ok
    if key + "_res" in ss:
        (st.success("Верно! 🎉") if ss[key + "_res"] else st.error(f"Пока нет. Правильно: **{answer}**"))


def page_mistakes():
    st.header("🚫 Не переводи дословно")
    st.caption("Напиши предложение — Көпір найдёт ошибку, объяснит правило и даст упражнение.")
    with st.form("mist_form", border=False):
        c1, c2 = st.columns([5, 1])
        q = c1.text_input("Предложение", value=ss.get("mist_query", ""), placeholder="Например: Я скучаю по тебя",
                          label_visibility="collapsed")
        sent = c2.form_submit_button("Проверить", type="primary", width="stretch")
    if sent:
        ss.mist_query = q
        ss.pop("mist_ai", None)
    query = ss.get("mist_query", "").strip()
    if query and safe_input(query):
        local = kb.find_mistakes(query)
        if local:
            st.markdown("##### ✅ Нашёл в базе типичных ошибок")
            for m in local:
                with st.container(border=True):
                    mistake_block(m, "ml_" + m["id"])
        asked = st.button("✨ Проверить всё предложение с ИИ") if local else sent or ss.pop("mist_auto", False)
        if asked:
            res = ai(brain.check_text, query)
            if res:
                ss.mist_ai = res
                pr.exercise(P, "mistakes_ai", res["score"], 5, query, [e.get("rule", "") for e in res["errors"]])
        if ss.get("mist_ai"):
            render_check(ss.mist_ai)
            feedback("mist_" + query, "ошибки")

    st.subheader("📚 Типичные ошибки")
    types = sorted({m["type"] for m in kb.MISTAKES})
    tabs = st.tabs(types)
    for tab, t in zip(tabs, types):
        with tab:
            for m in [m for m in kb.MISTAKES if m["type"] == t]:
                with st.expander(f"❌ {m['wrong']}  →  ✔ {m['right']}"):
                    mistake_block(m, "mc_" + m["id"])


def page_pictures():
    st.header("🖼️ Слово в картинке")
    st.caption("Картинка-ситуация помогает понять слово без перевода.")
    words = [w for w in kb.WORDS if w.get("scene")]
    t1, t2 = st.tabs(["👀 Смотреть", "🎯 Угадай слово"])
    with t1:
        name = st.selectbox("Слово", [w["word"] for w in words], index=0)
        w = kb.WORD_INDEX[name]
        st.markdown(f"""<div class="card" style="text-align:center"><div class="scene" style="font-size:5rem">
{esc(w['scene'])}</div><h2>{esc(w['word'])}</h2><p style="font-size:1.1rem">{esc(w['example'])}</p>
<div class="kz">🇰🇿 {esc(w['kz'])}</div></div>""", unsafe_allow_html=True)
        if st.button("✨ Расскажи ситуацию по картинке"):
            ss["pic_" + name] = ai(brain.picture_story, name, w["simple"])
        if ss.get("pic_" + name):
            st.info(ss["pic_" + name])
            feedback("pic_" + name, "картинки")
        if st.button("📖 Открыть в словаре"):
            go("📖 Умный словарь", dict_query=name)
            st.rerun()
    with t2:
        ss.setdefault("guess_seed", random.randint(0, 10**6))
        rnd = random.Random(ss.guess_seed)
        picks = rnd.sample(words, 4)
        target = picks[0]
        opts = [x["word"] for x in picks]
        rnd.shuffle(opts)
        st.markdown(f'<div class="card" style="text-align:center"><div class="scene" style="font-size:5rem">'
                    f'{esc(target["scene"])}</div></div>', unsafe_allow_html=True)
        options_quiz(f"guess_{ss.guess_seed}", [("Какое слово показано на картинке?", opts, target["word"])],
                     lambda r: pr.answer_word(P, target["word"], r[0]))
        if st.button("Следующая картинка ➡️"):
            ss.guess_seed = random.randint(0, 10**6)
            st.rerun()
    st.caption("Картинки собраны из эмодзи командой проекта. Генерация изображений ИИ запланирована в следующей версии.")


def page_speech():
    st.header("🗣️ Собери свою речь")
    st.caption("Задания усложняются: предложение → продолжение → ответ → диалог → история.")
    titles = [f"{s['scene']} {s['title']}" for s in kb.SITUATIONS]
    c1, c2 = st.columns([3, 2])
    si = c1.selectbox("Ситуация", range(len(titles)), format_func=lambda i: titles[i])
    li = c2.selectbox("Уровень", range(len(kb.LEVELS)), format_func=lambda i: kb.LEVELS[i][0])
    s = kb.SITUATIONS[si]
    learned = [w for w in P["words"] if w not in s["words"]]
    word = s["words"][0]
    if li == 0:
        word = st.selectbox("Слово для предложения", s["words"] + learned)
    task = kb.LEVELS[li][1].format(word=word, starter=s["starter"], question=s["question"],
                                   words=", ".join(s["words"]))
    st.markdown(f'<div class="card"><div class="scene">{esc(s["scene"])}</div><p style="font-size:1.1rem">'
                f'<b>Ситуация:</b> {esc(s["context"])}</p><p><b>Задание:</b> {esc(task)}</p></div>',
                unsafe_allow_html=True)
    key = f"sp_{si}_{li}_{word}"
    text = st.text_area("Твой ответ", key=key, height=140 if li >= 3 else 80)
    if st.button("Проверить ✍️", type="primary") and safe_input(text):
        res = ai(brain.check_text, text, task=f"{s['context']} {task}", word=word if li == 0 else None)
        if res:
            ss[key + "_res"] = res
            pr.exercise(P, "speech", res["score"], 5, f"{s['title']} — {kb.LEVELS[li][0]}",
                        [e.get("rule", "") for e in res["errors"]])
            if li == 0 and word in kb.WORD_INDEX:
                pr.answer_word(P, word, res["score"] >= 4)
    if ss.get(key + "_res"):
        render_check(ss[key + "_res"])
        feedback(key, "речь")


SECTION_NAMES = {"dictionary": "Словарь", "phrases": "Фразеологизмы", "mistakes": "Ошибки",
                 "mistakes_ai": "Ошибки (ИИ)", "speech": "Речь"}


def page_route():
    st.header("🧭 Мой словарный маршрут")
    name, nxt = pr.level(P)
    st.markdown(f"### Уровень: {name}")
    if nxt:
        st.progress(min(P["xp"] / nxt[0], 1.0), text=f"{P['xp']} из {nxt[0]} очков до уровня «{nxt[1]}»")
    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Изучено слов", len(P["words"]))
    m2.metric("Освоено слов", len(pr.mastered(P)))
    m3.metric("Фразеологизмов", len(P["phrases"]))
    m4.metric("Упражнений", len(P["exercises"]))

    ach = pr.achievements(P)
    st.markdown("**Достижения:** " + (" ".join(f'<span class="chip green">{a}</span>' for a in ach)
                                      if ach else '<span class="muted">пока нет — начни со словаря!</span>'),
                unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("🔁 Следует повторить")
        rep = pr.to_repeat(P)
        if not rep:
            st.caption("Пока нечего повторять.")
        for w in rep:
            st.button(f"Повторить «{w}»", key="rep_" + w, on_click=go, args=("📖 Умный словарь",),
                      kwargs={"dict_query": w})
    with c2:
        st.subheader("✅ Освоенные слова")
        st.markdown(chips(pr.mastered(P), "green"), unsafe_allow_html=True)
        st.subheader("⚠️ Часто путаю")
        st.markdown(chips(pr.confused(P), "red"), unsafe_allow_html=True)

    if P["mistake_types"]:
        st.subheader("Мои ошибки по типам")
        st.bar_chart({k or "другое": v for k, v in P["mistake_types"].items()})
    if P["exercises"]:
        st.subheader("Результаты упражнений")
        st.dataframe([{"Раздел": SECTION_NAMES.get(e["section"], e["section"]), "Задание": e["title"], "Баллы": f"{e['score']} / {e['max']}"}
                      for e in reversed(P["exercises"][-20:])], width="stretch", hide_index=True)

    st.subheader("💾 Сохранить прогресс")
    st.caption("Прогресс хранится только у тебя: скачай файл и загрузи его в следующий раз.")
    c1, c2 = st.columns(2)
    c1.download_button("⬇️ Скачать мой прогресс", pr.dump(P), "soz_kopiri_progress.json", "application/json")
    up = c2.file_uploader("Загрузить файл прогресса", type="json", label_visibility="collapsed")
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


EXAMPLES = ["Что означает слово «искренний»?", "Чем отличаются слова «смелый» и «отважный»?",
            "Моя брат хороший.", "Придумай предложение со словом «доброта».", "«Жауапкершілік» орысша қалай?"]


def page_assistant():
    st.header("💬 ИИ-помощник Көпір")
    st.caption("Спрашивай по-русски или по-казахски. Помощник отвечает только про русский язык.")
    ss.setdefault("chat", [])
    cols = st.columns(3)
    for i, ex in enumerate(EXAMPLES):
        c = cols[i % 3]
        c.button(ex, key="ex_" + ex, width="stretch", on_click=go, args=("💬 ИИ-помощник",),
                 kwargs={"chat_pending": ex})
    if st.button("🧹 Очистить чат"):
        ss.chat = []
    for i, m in enumerate(ss.chat):
        with st.chat_message("user" if m["role"] == "user" else "assistant", avatar=None if m["role"] == "user" else "🌉"):
            if m.get("intent"):
                st.caption("Тип запроса: " + brain.INTENTS[m["intent"]])
            st.markdown(m["text"])
            if m["role"] == "model":
                feedback(f"chat_{i}", "помощник")

    q = st.chat_input("Напиши вопрос, слово или предложение…") or ss.pop("chat_pending", None)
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
    st.info("ℹ️ Помощник создан для учёбы. Ответы ИИ могут содержать ошибки — сверяй их с учебником и учителем. "
            "Не пиши своё имя, адрес и телефон.")


def page_about():
    st.header("ℹ️ О проекте")
    st.markdown(f"""
**СӨЗ КӨПІРІ — Мост слов** — образовательное веб-приложение с искусственным интеллектом для учащихся 5–6 классов
казахских школ, изучающих русский язык. Путь ученика: *незнакомое слово → значение → пример → упражнение →
своё предложение → самостоятельная речь.*

**Как работает ИИ.** Запрос сначала обрабатывает интеллектуальный модуль: правила определяют тип запроса
(слово, фразеологизм, типичная ошибка, предложение, вопрос), затем подключается проверенная база
({len(kb.WORDS)} слов, {len(kb.PHRASES)} фразеологизмов, {len(kb.MISTAKES)} типичных ошибок, {len(kb.SITUATIONS)} речевых ситуаций).
Если ответа нет в базе, используется языковая модель Google Gemini с системной инструкцией «терпеливого учителя»;
найденные в базе материалы передаются модели как опора. Ответы ИИ помечаются, ответы из базы — отмечены ✅.

**Безопасность.** Личные данные (ИИН, телефон, e-mail) блокируются до отправки в ИИ; прогресс хранится только у
ученика; ключ API хранится на сервере; помощник отвечает только на темы русского языка.

**Авторы:** Ақжол Жанат, Анвар Динара, Ибрагим Қызжібек, Иристаева Лобар — группа 6В01704 24-111, 3 курс,
ОП 6B01704 «Русский язык и литература в школах с нерусским языком обучения», КазНацЖенПУ.
**Руководитель:** Тазабекова Парасат Кадыркуловна. Дисциплина «Основы искусственного интеллекта», 2026.
""")


PAGES = {"🏠 Главная": page_home, "📖 Умный словарь": page_dictionary, "🧩 Мир фразеологизмов": page_phrases,
         "🚫 Не переводи дословно": page_mistakes, "🖼️ Слово в картинке": page_pictures,
         "🗣️ Собери свою речь": page_speech, "🧭 Мой маршрут": page_route, "💬 ИИ-помощник": page_assistant,
         "ℹ️ О проекте": page_about}

if "goto" in ss:
    ss.page = ss.pop("goto")

with st.sidebar:
    st.markdown(f'<div style="display:flex;gap:10px;align-items:center">{LOGO}<div><b style="font-size:1.2rem">'
                f'СӨЗ КӨПІРІ</b><br><span class="muted">Мост слов</span></div></div>', unsafe_allow_html=True)
    st.radio("Раздел", list(PAGES), key="page", label_visibility="collapsed")
    st.divider()
    st.caption(f"⭐ {P['xp']} очков · {pr.level(P)[0]}")

PAGES[ss.page]()
st.markdown('<div class="note">СӨЗ КӨПІРІ — учебный прототип. ИИ может ошибаться: проверяй ответы с учителем. '
            'Не вводи личные данные.</div>', unsafe_allow_html=True)
