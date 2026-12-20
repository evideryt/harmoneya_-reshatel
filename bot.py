import html
import io
import logging
import os
import telebot
from telebot import apihelper, types

import constants
import spelling
import solver
import exporter
import ornament

BOT_TOKEN = os.getenv('BOT_TOKEN') or "9176637247:AAExSnqgU_MN4QmfzjzMZkUAngpotDSUTGg"
TELEGRAM_PROXY = os.getenv('TELEGRAM_PROXY')
if TELEGRAM_PROXY:
    apihelper.proxy = {'http': TELEGRAM_PROXY, 'https': TELEGRAM_PROXY}

logging.basicConfig(level=logging.INFO)
bot = telebot.TeleBot(BOT_TOKEN)

user_states = {}
last_solutions = {}

WAITING_KEY, WAITING_MODE, WAITING_TASK, WAITING_LEVEL, WAITING_NOTES = 0, 1, 2, 3, 4

# Демо без ручной скобки (G) — бот сам находит модуляцию C-dur → G-dur и аккорд-посредник
DEMO_MELODY = "c1 | G1 g1 F1 e1 | E1 d1 c1 d1 | H0 c1 d1 fis1 | G1"

def _format_table(result):
    rows = [f"{'Т':<2}|{'CH':<11}|{'S':<5}|{'A':<5}|{'T':<5}|{'B':<5}", "-" * 38]
    prev_key = None
    for item in result:
        k_lbl = item.get('key_label', '')
        if prev_key is not None and k_lbl != prev_key:
            rows.append(f"  » Модуляция в {k_lbl}")
        prev_key = k_lbl

        ch = item.get('pivot_display') or item['display']
        if item.get('is_strong'): ch = f"•{ch}"
        if item.get('is_caesura'): ch += "||"
        s, a, t, b = (spelling.note_name_from_midi(item[v], item['prefer_flats'], item['spellings'][i])
                      for i, v in enumerate(('S', 'A', 'T', 'B')))
        bar = str(item.get('bar_idx', 1))
        rows.append(f"{bar:<2}|{ch:<11}|{s:<5}|{a:<5}|{t:<5}|{b:<5}")
    return "\n".join(rows)

def _result_markup(sol):
    level = sol['level']
    auto_mod = sol['auto_mod']
    auto_nct = sol['auto_nct']
    orn = sol['ornamented']
    task = sol['task']
    rhythm = sol.get('rhythm', 'smooth')

    mk = types.InlineKeyboardMarkup(row_width=3)
    mk.add(
        types.InlineKeyboardButton("🎧 MIDI", callback_data="dl_midi"),
        types.InlineKeyboardButton("🎼 MusicXML", callback_data="dl_xml"),
        types.InlineKeyboardButton(f"{'✅ ' if orn else '✨ '}Проход.", callback_data="toggle_orn"),
    )
    lvl_btns = []
    for lv, title in ((1, "1–2 к."), (2, "3 к."), (3, "4 к.")):
        mark = "✅ " if lv == level else ""
        lvl_btns.append(types.InlineKeyboardButton(f"{mark}{title}", callback_data=f"lvl_{lv}"))
    mk.add(*lvl_btns)
    mk.add(
        types.InlineKeyboardButton(f"🔀 Мод: {'ВКЛ' if auto_mod else 'ВЫКЛ'}", callback_data="toggle_mod"),
        types.InlineKeyboardButton(f"🎵 НАЗ: {'ВКЛ' if auto_nct else 'ВЫКЛ'}", callback_data="toggle_nct"),
        types.InlineKeyboardButton(f"⏱ {'Плавный' if rhythm == 'smooth' else 'Хорал'}", callback_data="toggle_rhythm"),
    )
    mk.add(
        types.InlineKeyboardButton(f"🔄 Переключить на {'Бас' if task == 'melody' else 'Мелодию'}", callback_data="toggle_task"),
    )
    return mk

def _render_solution_html(sol):
    result = sol['active_result']
    stats = sol['stats']
    score = sol['score']
    tonal_plan = sol['tonal_plan']
    level = sol['level']
    task = sol['task']
    rhythm_lbl = "Плавный" if sol.get('rhythm', 'smooth') == 'smooth' else "Хорал"
    orn_tag = " | ✨ +проходящие" if sol['ornamented'] else ""

    table_str = html.escape(_format_table(result))
    head = (
        f"<b>{html.escape(constants.LEVEL_NAMES[level])}</b>\n"
        f"Задача: {'Мелодия' if task == 'melody' else 'Бас'} | Ритм: {rhythm_lbl}{orn_tag}\n"
        f"План: <b>{html.escape(tonal_plan)}</b>\n"
        f"<pre>{table_str}</pre>"
    )
    if score == 0:
        head += "\n✅ <b>Без нарушений голосоведения.</b>"
    else:
        head += f"\n⚠️ <b>Суммарный штраф: {score}</b>"

    if stats:
        rem = 3950 - len(head)
        if rem > 120:
            lines = []
            used = 0
            for x in stats[:16]:
                esc = html.escape(x)
                if used + len(esc) + 1 > rem - 60:
                    lines.append("<i>…(сокращено)</i>")
                    break
                lines.append(esc)
                used += len(esc) + 1
            head += "\n\n<b>Анализ:</b>\n" + "\n".join(lines)
    return head[:4090]

def _solve_and_store(chat_id, timeline, key_info, task, level, auto_mod=True, auto_nct=True, ornamented=False, rhythm='smooth'):
    base_result, stats, score, tonal_plan = solver.solve(
        timeline, task_type=task, max_level=level, auto_mod=auto_mod, auto_nct=auto_nct, rhythm=rhythm
    )
    active = ornament.add_passing_tones(base_result, task) if ornamented else base_result
    sol = {
        'timeline': timeline, 'key_info': key_info, 'task': task, 'level': level,
        'auto_mod': auto_mod, 'auto_nct': auto_nct, 'ornamented': ornamented, 'rhythm': rhythm,
        'base_result': base_result, 'active_result': active,
        'stats': stats, 'score': score, 'tonal_plan': tonal_plan,
    }
    last_solutions[chat_id] = sol
    return sol

def _send_solution(chat_id, timeline, key_info, task, level, auto_mod=True, auto_nct=True, edit_msg_id=None, ornamented=False, rhythm='smooth'):
    sol = _solve_and_store(chat_id, timeline, key_info, task, level, auto_mod, auto_nct, ornamented, rhythm)
    text = _render_solution_html(sol)
    mk = _result_markup(sol)
    if edit_msg_id:
        try:
            bot.edit_message_text(text, chat_id, edit_msg_id, parse_mode="HTML", reply_markup=mk)
            return
        except Exception:
            pass
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=mk)

HELP_TEXT = (
    "🎹 <b>Гармонизатор (1–4 курс, экзамен-режим)</b>\n\n"
    "⚡ <b>Быстрый ввод 1 строкой (в любой момент):</b>\n"
    "• Мелодия: <code>До: до1 | Соль1 соль1 Фа1 ми1 | Ми1 ре1 до1 ре1 | Си0 до1 ре1 фад1 | Соль1</code>\n"
    "• Бас: <code>ре бас: ре0 фа0 соль0 ля0 | ре0</code>\n"
    "• Русский ввод: <code>до ре ми фа соль ля си</code>, диез <code>д</code> (<code>фад</code>), бемоль <code>б</code> (<code>сиб</code>, <code>сольб</code>)\n"
    "• Латиница тоже работает: <code>Es 3: es1 f1 g1 as1 | b1 es1</code>\n\n"
    "📝 <b>Обозначения:</b>\n"
    "• <code>|</code> — такт (сильная доля), <code>||</code> — цезура, ЗАГЛАВНАЯ — сильная доля\n"
    "• <code>:0.5</code> (восьмая), <code>:2</code> (пол.), <code>:3</code> (пол. с точкой), <code>:4</code> (целая); без числа — четверть\n"
    "• <code>~</code> — ручная проходящая (но бот и сам находит проходящие и задержания!)\n"
    "• <code>(G)</code> — ручная модуляция (но бот и сам находит модуляции и посредники!)\n\n"
    "Или просто напиши тональность (<code>C</code>, <code>d</code>, <code>Es</code>, <code>2b min</code>) для пошагового ввода."
)

@bot.message_handler(commands=['start', 'help'])
def start_handler(message):
    uid = message.from_user.id
    user_states[uid] = {'step': WAITING_KEY, 'level': 3}
    mk = types.InlineKeyboardMarkup()
    mk.add(types.InlineKeyboardButton("🧪 Тест 4 курса (автомодуляция C → G)", callback_data="demo_4"))
    bot.send_message(uid, HELP_TEXT, parse_mode="HTML", reply_markup=mk)

@bot.message_handler(commands=['demo'])
def demo_handler(message):
    uid = message.from_user.id
    try:
        key_info, _ = spelling.parse_key_spec('C')
        tl = spelling.parse_timeline(DEMO_MELODY, key_info)
        bot.send_message(uid, f"⏳ Решаю тест (без ручной модуляции):\n<code>C: {html.escape(DEMO_MELODY)}</code>", parse_mode="HTML")
        _send_solution(uid, tl, key_info, 'melody', 3, auto_mod=True, auto_nct=True)
    except Exception as e:
        bot.send_message(uid, f"❌ Ошибка: {html.escape(str(e))}")

@bot.callback_query_handler(func=lambda c: True)
def callback_handler(call):
    uid = call.from_user.id
    data = call.data
    bot.answer_callback_query(call.id)

    if data == "demo_4":
        key_info, _ = spelling.parse_key_spec('C')
        tl = spelling.parse_timeline(DEMO_MELODY, key_info)
        _send_solution(uid, tl, key_info, 'melody', 3, auto_mod=True, auto_nct=True)
        return

    if data.startswith("set_task_"):
        st = user_states.get(uid)
        if not st: return bot.send_message(uid, "Нажми /start или введи сразу: <code>C: c1 d1 e1</code>", parse_mode="HTML")
        st['task'] = data.replace("set_task_", "")
        st['step'] = WAITING_LEVEL
        mk = types.InlineKeyboardMarkup(row_width=1)
        for lv, label in constants.LEVEL_NAMES.items():
            mk.add(types.InlineKeyboardButton(label, callback_data=f"set_lvl_{lv}"))
        bot.send_message(uid, "Выбери уровень гармонии:", reply_markup=mk)
        return

    if data.startswith("set_lvl_"):
        st = user_states.get(uid)
        if not st: return bot.send_message(uid, "Нажми /start")
        st['level'] = int(data.replace("set_lvl_", ""))
        st['step'] = WAITING_NOTES
        bot.send_message(
            uid,
            "Вводи ноты (рус.: <code>фад1</code>, <code>миб0</code>, <code>сиб1</code>, <code>си1</code>; или лат.: <code>fis1</code>, <code>es0</code>, <code>b</code>, <code>h</code>):\n"
            "• <code>|</code> — такт, <code>||</code> — цезура, <code>:0.5</code> / <code>:2</code> / <code>:3</code> — длит. в долях, <code>~</code> — проходящая, <code>(Соль)</code> — модуляция\n\n"
            "Пример:\n<code>до1 | Соль1 соль1 Фа1 ми1 | Ми1 ре1 до1 ре1 | Си0 до1 ре1 фад1 | Соль1</code>",
            parse_mode="HTML",
        )
        return

    sol = last_solutions.get(uid)
    if not sol:
        return bot.send_message(uid, "Сначала введи задачу (например <code>C: c1 d1 e1 f1 g1 c1</code>)", parse_mode="HTML")

    msg_id = call.message.message_id
    if data == "dl_midi":
        midi = exporter.build_midi_bytes(sol['active_result'])
        bio = io.BytesIO(midi)
        bio.name = "harmony.mid"
        bot.send_document(uid, bio, caption="🎧 MIDI (4 голоса SATB)")
    elif data == "dl_xml":
        xml = exporter.build_musicxml_bytes(sol['active_result'])
        bio = io.BytesIO(xml)
        bio.name = "harmony.musicxml"
        bot.send_document(uid, bio, caption="🎼 MusicXML (MuseScore / Sibelius / Finale / Dorico)")
    elif data == "toggle_orn":
        sol['ornamented'] = not sol['ornamented']
        sol['active_result'] = ornament.add_passing_tones(sol['base_result'], sol['task']) if sol['ornamented'] else sol['base_result']
        try:
            bot.edit_message_text(_render_solution_html(sol), uid, msg_id, parse_mode="HTML", reply_markup=_result_markup(sol))
        except Exception:
            pass
    elif data.startswith("lvl_"):
        new_lv = int(data.replace("lvl_", ""))
        try:
            _send_solution(uid, sol['timeline'], sol['key_info'], sol['task'], new_lv,
                           sol['auto_mod'], sol['auto_nct'], edit_msg_id=msg_id,
                           ornamented=sol['ornamented'], rhythm=sol['rhythm'])
        except Exception as e:
            bot.send_message(uid, f"❌ Ошибка: {html.escape(str(e))}")
    elif data == "toggle_mod":
        try:
            _send_solution(uid, sol['timeline'], sol['key_info'], sol['task'], sol['level'],
                           not sol['auto_mod'], sol['auto_nct'], edit_msg_id=msg_id,
                           ornamented=sol['ornamented'], rhythm=sol['rhythm'])
        except Exception as e:
            bot.send_message(uid, f"❌ Ошибка: {html.escape(str(e))}")
    elif data == "toggle_nct":
        try:
            _send_solution(uid, sol['timeline'], sol['key_info'], sol['task'], sol['level'],
                           sol['auto_mod'], not sol['auto_nct'], edit_msg_id=msg_id,
                           ornamented=sol['ornamented'], rhythm=sol['rhythm'])
        except Exception as e:
            bot.send_message(uid, f"❌ Ошибка: {html.escape(str(e))}")
    elif data == "toggle_rhythm":
        new_rhythm = 'chorale' if sol['rhythm'] == 'smooth' else 'smooth'
        try:
            _send_solution(uid, sol['timeline'], sol['key_info'], sol['task'], sol['level'],
                           sol['auto_mod'], sol['auto_nct'], edit_msg_id=msg_id,
                           ornamented=sol['ornamented'], rhythm=new_rhythm)
        except Exception as e:
            bot.send_message(uid, f"❌ Ошибка: {html.escape(str(e))}")
    elif data == "toggle_task":
        new_task = 'bass' if sol['task'] == 'melody' else 'melody'
        try:
            _send_solution(uid, sol['timeline'], sol['key_info'], new_task, sol['level'],
                           sol['auto_mod'], sol['auto_nct'], edit_msg_id=msg_id,
                           ornamented=sol['ornamented'], rhythm=sol['rhythm'])
        except Exception as e:
            bot.send_message(uid, f"❌ Ошибка: {html.escape(str(e))}")
@bot.message_handler(content_types=['text'])
def message_handler(message):
    uid = message.from_user.id
    text = message.text.strip()
    if text.startswith('/'): return

    try:
        # 1. Быстрый однострочный ввод в любой момент: 'C: c1 d1 e1' или 'd бас: d0 f0 g0 a0 d0'
        quick = spelling.parse_quick_input(text)
        if quick is not None:
            key_info, task, level, notes_str = quick
            prev = last_solutions.get(uid)
            use_lvl = level if level is not None else (prev['level'] if prev else 3)
            use_mod = prev['auto_mod'] if prev else True
            use_nct = prev['auto_nct'] if prev else True
            use_rhythm = prev['rhythm'] if prev else 'smooth'
            tl = spelling.parse_timeline(notes_str, key_info)
            _send_solution(uid, tl, key_info, task, use_lvl, auto_mod=use_mod, auto_nct=use_nct, rhythm=use_rhythm)
            user_states.pop(uid, None)
            return

        st = user_states.get(uid)

        # 2. Если диалог не активен, но есть предыдущая задача — можно сразу кинуть исправленные ноты!
        if not st:
            prev = last_solutions.get(uid)
            if prev:
                try:
                    tl = spelling.parse_timeline(text, prev['key_info'])
                    _send_solution(uid, tl, prev['key_info'], prev['task'], prev['level'],
                                   auto_mod=prev['auto_mod'], auto_nct=prev['auto_nct'], rhythm=prev['rhythm'])
                    return
                except Exception:
                    pass
            return bot.send_message(uid, "Введи задачу одной строкой (напр. <code>C: c1 d1 e1 f1 g1 c1</code>) или нажми /start", parse_mode="HTML")

        step = st['step']
        if step == WAITING_KEY:
            key_info, needs_mode = spelling.parse_key_spec(text)
            if needs_mode:
                st['fifths'] = key_info['fifths']
                st['step'] = WAITING_MODE
                bot.send_message(uid, "Выбери лад: <code>maj</code> или <code>min</code>", parse_mode="HTML")
            else:
                st['key_info'] = key_info
                st['step'] = WAITING_TASK
                mk = types.InlineKeyboardMarkup(row_width=2)
                mk.add(
                    types.InlineKeyboardButton("🎵 Мелодия", callback_data="set_task_melody"),
                    types.InlineKeyboardButton("🎸 Бас", callback_data="set_task_bass"),
                )
                bot.send_message(uid, f"Тональность: <b>{html.escape(key_info['label'])}</b>\nЧто решаем?", parse_mode="HTML", reply_markup=mk)

        elif step == WAITING_MODE:
            mode = 'min' if (any(k in text.lower() for k in ('min', 'moll', 'мин')) or text.strip() == 'm') else 'maj'
            st['key_info'] = spelling.key_info_from_fifths(st['fifths'], mode)
            st['step'] = WAITING_TASK
            mk = types.InlineKeyboardMarkup(row_width=2)
            mk.add(
                types.InlineKeyboardButton("🎵 Мелодия", callback_data="set_task_melody"),
                types.InlineKeyboardButton("🎸 Бас", callback_data="set_task_bass"),
            )
            bot.send_message(uid, f"Тональность: <b>{html.escape(st['key_info']['label'])}</b>\nЧто решаем?", parse_mode="HTML", reply_markup=mk)

        elif step == WAITING_TASK:
            st['task'] = 'bass' if text == '2' else 'melody'
            st['step'] = WAITING_LEVEL
            bot.send_message(uid, "Выбери уровень: <code>1</code> (1–2 к.), <code>2</code> (3 к.), <code>3</code> (4 к.)", parse_mode="HTML")

        elif step == WAITING_LEVEL:
            st['level'] = 1 if text == '1' else (2 if text == '2' else 3)
            st['step'] = WAITING_NOTES
            bot.send_message(uid, "Вводи ноты (<code>|</code> — такт, <code>||</code> — цезура, <code>:8</code> — восьмая, <code>~</code> — проходящая):", parse_mode="HTML")

        elif step == WAITING_NOTES:
            tl = spelling.parse_timeline(text, st['key_info'])
            _send_solution(uid, tl, st['key_info'], st['task'], st.get('level', 3), auto_mod=True, auto_nct=True)
            user_states.pop(uid, None)
    except Exception as e:
        bot.send_message(uid, f"❌ Ошибка: {html.escape(str(e))}")

def _start_health_server():
    port = os.getenv('PORT')
    if not port:
        return
    import threading
    from http.server import BaseHTTPRequestHandler, HTTPServer

    class _Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            self.send_response(200)
            self.end_headers()
            self.wfile.write(b"OK")
        def log_message(self, format, *args):
            pass

    server = HTTPServer(('0.0.0.0', int(port)), _Handler)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    logging.info("Health server listening on port %s", port)

if __name__ == '__main__':
    _start_health_server()
    print("Бот запущен!")
    bot.infinity_polling(skip_pending=True)
