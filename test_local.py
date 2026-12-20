import os
import sys
import constants
import spelling
import solver
import tonal
import planner
import exporter
import ornament
OUT_DIR = "preview_midi"

DEFAULT_CASES = [
    ("1_F_bars", "F: ля сиб ля | соль ля соль | ля до2 фа2 | ми2 ре2 до2 | ре2 ля до2 | сиб ля соль | ля ми соль | фа"),
    ("2_F_plain", "F: ля сиб ля соль ля соль ля до2 фа2 ми2 ре2 до2 ре2 ля до2 сиб ля соль ля ми соль фа"),
    ("3_demo_C_G", "C: c1 | G1 g1 F1 e1 | E1 d1 c1 d1 | H0 c1 d1 fis1 | G1"),
]

def format_table(result):
    rows = [f"{'Т':<2}|{'CH':<11}|{'S':<5}|{'A':<5}|{'T':<5}|{'B':<5}", "-" * 38]
    prev_key = None
    for item in result:
        k_lbl = item.get('key_label', '')
        if prev_key is not None and k_lbl != prev_key:
            rows.append(f"  » Модуляция в {k_lbl}")
        prev_key = k_lbl
        ch = item.get('pivot_display') or item['display']
        if item.get('is_strong'):
            ch = f"•{ch}"
        if item.get('is_caesura'):
            ch += "||"
        s, a, t, b = (
            spelling.note_name_from_midi(item[v], item['prefer_flats'], item['spellings'][i])
            for i, v in enumerate(('S', 'A', 'T', 'B'))
        )
        rows.append(f"{item.get('bar_idx', 1):<2}|{ch:<11}|{s:<5}|{a:<5}|{t:<5}|{b:<5}")
    return "\n".join(rows)

def run_case(name, line, with_orn=False, rhythm='smooth'):
    quick = spelling.parse_quick_input(line)
    if quick is None:
        raise ValueError(f"Не распознан формат задачи: {line}")
    key_info, task, level, notes_str = quick
    level = level or 3
    tl = spelling.parse_timeline(notes_str, key_info)
    ck = tonal.get_candidate_keys(tl, max_level=level, auto_mod=True)
    _, macro_str = planner.build_macro_plan(tl, ck, task_type=task, max_level=level, auto_mod=True, auto_nct=True, rhythm=rhythm)
    res, stats, score, plan = solver.solve(tl, task_type=task, max_level=level, auto_mod=True, auto_nct=True, rhythm=rhythm)
    if with_orn:
        res = ornament.add_passing_tones(res, task)

    print(f"\n=== {name} ({constants.LEVEL_NAMES[level]} | {rhythm}) ===")
    print(f"Макро: {macro_str}")
    print(f"План: {plan} | Штраф: {score}")
    print(format_table(res))
    if stats:
        print("Анализ:")
        for s in stats:
            print(" ", s)

    os.makedirs(OUT_DIR, exist_ok=True)
    midi_path = os.path.abspath(os.path.join(OUT_DIR, f"{name}.mid"))
    with open(midi_path, "wb") as f:
        f.write(exporter.build_midi_bytes(res))
    print(f"MIDI -> {midi_path}")
    return midi_path

def main():
    args = sys.argv[1:]
    with_orn = "--orn" in args
    no_play = "--no-play" in args
    rhythm = "chorale" if "--chorale" in args else "smooth"
    play_idx = 1

    cleaned = []
    i = 0
    while i < len(args):
        if args[i] in ("--orn", "--no-play", "--chorale"):
            i += 1
        elif args[i] == "--play" and i + 1 < len(args):
            play_idx = int(args[i + 1])
            i += 2
        else:
            cleaned.append(args[i])
            i += 1

    if cleaned:
        midi_paths = [run_case("custom", " ".join(cleaned), with_orn=with_orn, rhythm=rhythm)]
        target = midi_paths[0]
    else:
        midi_paths = [run_case(n, line, with_orn=with_orn, rhythm=rhythm) for n, line in DEFAULT_CASES]
        idx = max(0, min(len(midi_paths) - 1, play_idx - 1))
        target = midi_paths[idx]

    if not no_play and hasattr(os, "startfile"):
        print(f"\n▶ Открываю MIDI: {target}")
        os.startfile(target)

if __name__ == "__main__":
    main()
