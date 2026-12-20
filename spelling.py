# spelling.py — академический энгармонический спеллинг, парсинг тональностей, длительностей и быстрого ввода

import re
import constants

NAT_LETTERS = ['C', 'D', 'E', 'F', 'G', 'A', 'H']
XML_LETTERS = ['C', 'D', 'E', 'F', 'G', 'A', 'B']
NAT_PCS     = [0, 2, 4, 5, 7, 9, 11]

GERMAN_SPELLING = {
    -2: ['Ceses', 'Deses', 'Eses', 'Feses', 'Geses', 'Asas', 'Heses'],
    -1: ['Ces',   'Des',   'Es',   'Fes',   'Ges',   'As',   'B'],
     0: ['C',     'D',     'E',    'F',     'G',     'A',    'H'],
     1: ['Cis',   'Dis',   'Eis',  'Fis',   'Gis',   'Ais',  'His'],
     2: ['Cisis', 'Disis', 'Eisis','Fisis', 'Gisis', 'Aisis','Hisis'],
}

INPUT_NOTE_SPELLING = {
    'c':(0,0), 'cis':(0,1), 'c#':(0,1), 'cisis':(0,2), 'c##':(0,2), 'ces':(0,-1), 'cb':(0,-1), 'ceses':(0,-2), 'cbb':(0,-2),
    'd':(1,0), 'dis':(1,1), 'd#':(1,1), 'disis':(1,2), 'd##':(1,2), 'des':(1,-1), 'db':(1,-1), 'deses':(1,-2), 'dbb':(1,-2),
    'e':(2,0), 'eis':(2,1), 'e#':(2,1), 'eisis':(2,2), 'e##':(2,2), 'es':(2,-1), 'eb':(2,-1), 'eses':(2,-2), 'ebb':(2,-2),
    'f':(3,0), 'fis':(3,1), 'f#':(3,1), 'fisis':(3,2), 'f##':(3,2), 'fes':(3,-1), 'fb':(3,-1), 'feses':(3,-2), 'fbb':(3,-2),
    'g':(4,0), 'gis':(4,1), 'g#':(4,1), 'gisis':(4,2), 'g##':(4,2), 'ges':(4,-1), 'gb':(4,-1), 'geses':(4,-2), 'gbb':(4,-2),
    'a':(5,0), 'ais':(5,1), 'a#':(5,1), 'aisis':(5,2), 'a##':(5,2), 'as':(5,-1), 'ab':(5,-1), 'asas':(5,-2), 'abb':(5,-2),
    'b':(6,-1), 'bb':(6,-1), 'bes':(6,-1), 'heses':(6,-2), 'bbb':(6,-2),
    'h':(6,0), 'his':(6,1), 'h#':(6,1), 'hisis':(6,2), 'h##':(6,2),
    'до':(0,0), 'дод':(0,1), 'додд':(0,2), 'доб':(0,-1), 'добб':(0,-2),
    'ре':(1,0), 'ред':(1,1), 'редд':(1,2), 'реб':(1,-1), 'ребб':(1,-2),
    'ми':(2,0), 'мид':(2,1), 'мидд':(2,2), 'миб':(2,-1), 'мибб':(2,-2),
    'фа':(3,0), 'фад':(3,1), 'фадд':(3,2), 'фаб':(3,-1), 'фабб':(3,-2),
    'соль':(4,0), 'сольд':(4,1), 'сольдд':(4,2), 'сольб':(4,-1), 'сольбб':(4,-2),
    'ля':(5,0), 'ляд':(5,1), 'лядд':(5,2), 'ляб':(5,-1), 'лябб':(5,-2),
    'си':(6,0), 'сид':(6,1), 'сидд':(6,2), 'сиб':(6,-1), 'сибб':(6,-2),
}

DUR_MAP = {
    '1': 8.0, '1.': 12.0,
    '2': 4.0, '2.': 6.0,
    '4': 2.0, '4.': 3.0,
    '8': 1.0, '8.': 1.5,
    '16': 0.5,
}

FIFTHS_TO_MAJ_LETTER = {0:0, 1:4, 2:1, 3:5, 4:2, 5:6, 6:3, 7:0, -1:3, -2:6, -3:2, -4:5, -5:1, -6:4, -7:0}
FIFTHS_TO_MAJ_ROOT   = {0:0, 1:7, 2:2, 3:9, 4:4, 5:11, 6:6, 7:1, -1:5, -2:10, -3:3, -4:8, -5:1, -6:6, -7:11}

KEY_NAME_ALIASES = {
    'C':(0,'maj'), 'G':(1,'maj'), 'D':(2,'maj'), 'A':(3,'maj'), 'E':(4,'maj'), 'H':(5,'maj'),
    'Fis':(6,'maj'), 'F#':(6,'maj'), 'Cis':(7,'maj'), 'C#':(7,'maj'),
    'F':(-1,'maj'), 'B':(-2,'maj'), 'Bb':(-2,'maj'), 'Es':(-3,'maj'), 'Eb':(-3,'maj'),
    'As':(-4,'maj'), 'Ab':(-4,'maj'), 'Des':(-5,'maj'), 'Db':(-5,'maj'),
    'Ges':(-6,'maj'), 'Gb':(-6,'maj'), 'Ces':(-7,'maj'), 'Cb':(-7,'maj'),
    'a':(0,'min'), 'e':(1,'min'), 'h':(2,'min'), 'fis':(3,'min'), 'f#':(3,'min'),
    'cis':(4,'min'), 'c#':(4,'min'), 'gis':(5,'min'), 'g#':(5,'min'),
    'dis':(6,'min'), 'd#':(6,'min'), 'ais':(7,'min'), 'a#':(7,'min'),
    'd':(-1,'min'), 'g':(-2,'min'), 'c':(-3,'min'), 'f':(-4,'min'),
    'b':(-5,'min'), 'bb':(-5,'min'), 'es':(-6,'min'), 'eb':(-6,'min'), 'as':(-7,'min'), 'ab':(-7,'min'),
    'До':(0,'maj'), 'Соль':(1,'maj'), 'Ре':(2,'maj'), 'Ля':(3,'maj'), 'Ми':(4,'maj'), 'Си':(5,'maj'),
    'Фад':(6,'maj'), 'Дод':(7,'maj'),
    'Фа':(-1,'maj'), 'Сиб':(-2,'maj'), 'Миб':(-3,'maj'), 'Ляб':(-4,'maj'),
    'Реб':(-5,'maj'), 'Сольб':(-6,'maj'), 'Доб':(-7,'maj'),
    'ля':(0,'min'), 'ми':(1,'min'), 'си':(2,'min'), 'фад':(3,'min'),
    'дод':(4,'min'), 'сольд':(5,'min'), 'ред':(6,'min'), 'ляд':(7,'min'),
    'ре':(-1,'min'), 'соль':(-2,'min'), 'до':(-3,'min'), 'фа':(-4,'min'),
    'сиб':(-5,'min'), 'миб':(-6,'min'), 'ляб':(-7,'min'),
}

ROOT_TO_FIFTHS_MAJ = {k.lower(): v[0] for k, v in KEY_NAME_ALIASES.items() if v[1] == 'maj'}
ROOT_TO_FIFTHS_MAJ['bes'] = -2
ROOT_TO_FIFTHS_MIN = {k.lower(): v[0] for k, v in KEY_NAME_ALIASES.items() if v[1] == 'min'}
ROOT_TO_FIFTHS_MIN['bes'] = -5

def key_info_from_fifths(fifths, mode):
    maj_root = FIFTHS_TO_MAJ_ROOT[fifths]
    root = maj_root if mode == 'maj' else (maj_root - 3) % 12
    sig_key = '0' if fifths == 0 else (f'{fifths}s' if fifths > 0 else f'{-fifths}b')
    sig = constants.KEY_SIGNATURES[sig_key]
    label = f"{sig['name']}-dur" if mode == 'maj' else f"{sig['min_name']}-moll"
    return {'fifths': fifths, 'root': root, 'mode': mode, 'prefer_flats': fifths < 0, 'label': label, 'sig_key': sig_key}

def parse_key_spec(text, fallback_mode=None):
    raw = re.sub(r'-(dur|moll|maj|min|мажор|маж|минор|мин)\b', r' \1', text.strip(), flags=re.IGNORECASE)
    parts = raw.split()
    if not parts:
        raise ValueError("Пустая тональность")

    explicit_mode = None
    if len(parts) >= 2:
        ms = parts[1].lower()
        if any(k in ms for k in ('min', 'moll', 'мин')) or parts[1] == 'm':
            explicit_mode = 'min'
        elif any(k in ms for k in ('maj', 'dur', 'маж')) or parts[1] == 'M':
            explicit_mode = 'maj'

    first, fl = parts[0], parts[0].lower()
    if fl in constants.KEY_SIGNATURES:
        fifths = constants.KEY_SIGNATURES[fl]['fifths']
        mode = explicit_mode or fallback_mode
        if mode is None:
            return {'fifths': fifths, 'sig_key': fl}, True
        return key_info_from_fifths(fifths, mode), False

    if explicit_mode == 'maj' and fl in ROOT_TO_FIFTHS_MAJ:
        return key_info_from_fifths(ROOT_TO_FIFTHS_MAJ[fl], 'maj'), False
    if explicit_mode == 'min' and fl in ROOT_TO_FIFTHS_MIN:
        return key_info_from_fifths(ROOT_TO_FIFTHS_MIN[fl], 'min'), False
    if first in KEY_NAME_ALIASES:
        f, m = KEY_NAME_ALIASES[first]
        return key_info_from_fifths(f, m), False
    if fallback_mode == 'maj' and fl in ROOT_TO_FIFTHS_MAJ:
        return key_info_from_fifths(ROOT_TO_FIFTHS_MAJ[fl], 'maj'), False
    if fallback_mode == 'min' and fl in ROOT_TO_FIFTHS_MIN:
        return key_info_from_fifths(ROOT_TO_FIFTHS_MIN[fl], 'min'), False
    raise ValueError(f"Непонятная тональность: '{text}'. Примеры: До, ре, Сиб, фад, C, d, Es, 1s maj, 2b min")

def parse_quick_input(text):
    """
    Парсит быстрый однострочный ввод:
      'C: c1 | G1 g1 F1 e1'
      'd бас: d0 f0 g0 a0 d0'
      'Es 3 бас: es0 f0 g0'
    Возвращает (key_info, task, level_or_none, notes_str) или None, если это не однострочный формат.
    """
    if ':' not in text:
        return None
    head, notes_str = text.split(':', 1)
    head = head.strip()
    notes_str = notes_str.strip()
    if not head or not notes_str:
        return None
    # Не путать с длительностью вроде 'c1:8 d1:8' или 'миб:0.5 ре:0.5'
    if re.fullmatch(r'[~+]?[A-Za-zА-Яа-яЁё#]+-?\d+', head):
        return None
    if re.match(r'^(?:\d+(?:[.,]\d+)?|[.,]\d+)(?:\s|\||$)', notes_str):
        return None

    tokens = head.split()
    task = 'melody'
    level = None
    kept = []
    for idx, tok in enumerate(tokens):
        tl = tok.lower()
        if idx > 0 and tl in ('бас', 'bass'):
            task = 'bass'
        elif idx > 0 and tl in ('мел', 'мелодия', 'mel', 'melody'):
            task = 'melody'
        elif idx > 0 and tl in ('1', '2', '3', '4', '1к', '2к', '3к', '4к'):
            num = int(tl[0])
            level = 1 if num <= 2 else (2 if num == 3 else 3)
        else:
            kept.append(tok)

    if not kept:
        return None
    try:
        key_info, needs_mode = parse_key_spec(" ".join(kept))
    except ValueError:
        return None
    if needs_mode:
        key_info = key_info_from_fifths(key_info['fifths'], 'maj')
    return key_info, task, level, notes_str

def get_scale_letters(fifths, mode):
    maj_letter = FIFTHS_TO_MAJ_LETTER[fifths]
    tonic = maj_letter if mode == 'maj' else (maj_letter - 2) % 7
    return [(tonic + i) % 7 for i in range(7)]

def spell_degree(degree_str, fifths, mode, scale_notes):
    s = str(degree_str)
    alt = 0
    if s.startswith('##'):   alt, idx = 2, int(s[2:]) - 1
    elif s.startswith('bb'): alt, idx = -2, int(s[2:]) - 1
    elif s.startswith('#'):  alt, idx = 1, int(s[1:]) - 1
    elif s.startswith('b'):  alt, idx = -1, int(s[1:]) - 1
    else:                    idx = int(s) - 1
    letter_idx = get_scale_letters(fifths, mode)[idx]
    target_pc = (scale_notes[idx] + alt) % 12
    acc = (target_pc - NAT_PCS[letter_idx] + 6) % 12 - 6
    if acc > 2: acc -= 12
    elif acc < -2: acc += 12
    return letter_idx, acc

def format_spelled_note(midi, letter_idx, acc):
    acc = max(-2, min(2, acc))
    return f"{GERMAN_SPELLING[acc][letter_idx]}{((midi - acc) // 12) - 4}"

def fallback_spell_midi(midi, prefer_flats=False):
    if prefer_flats:
        return [(0,0),(1,-1),(1,0),(2,-1),(2,0),(3,0),(4,-1),(4,0),(5,-1),(5,0),(6,-1),(6,0)][midi % 12]
    return [(0,0),(0,1),(1,0),(1,1),(2,0),(3,0),(3,1),(4,0),(4,1),(5,0),(5,1),(6,0)][midi % 12]

def note_name_from_midi(midi, prefer_flats=False, spelling_pair=None):
    li, acc = spelling_pair if spelling_pair is not None else fallback_spell_midi(midi, prefer_flats)
    return format_spelled_note(midi, li, acc)

def parse_timeline(text, start_key_info):
    timeline, curr_key = [], dict(start_key_info)
    tokens = [m.group(0) for m in re.finditer(r'\(.*?\)|\|\||\||[^\s|()]+', text)]
    bar_idx, next_bar_start = 1, False
    manual_key_active = False
    manual_key_changed = False

    for token in tokens:
        if token == '||':
            if timeline:
                timeline[-1]['is_caesura'] = True
                bar_idx += 1
            next_bar_start = True
            continue
        if token == '|':
            if timeline:
                bar_idx += 1
            next_bar_start = True
            continue
        if token.startswith('(') and token.endswith(')'):
            new_key, needs_mode = parse_key_spec(token[1:-1].strip(), fallback_mode=curr_key['mode'])
            if needs_mode:
                new_key = key_info_from_fifths(new_key['fifths'], curr_key['mode'])
            curr_key = new_key
            manual_key_active = True
            manual_key_changed = True
            continue

        is_passing = token.startswith(('~', '+'))
        raw = token[1:] if is_passing else token
        if not raw:
            continue

        # Опциональная длительность:
        # ':' — в долях (без суффикса или :1 = четверть, :0.5 = восьмая, :2 = половинная, :3 = пол. с точкой, :4 = целая)
        # '/' — классическая запись (c1/8, d1/4.)
        dur_eighths = 1.0 if is_passing else 2.0
        dur_explicit = False
        dm_beat = re.search(r':(\d+(?:[.,]\d+)?|[.,]\d+)$', raw)
        if dm_beat:
            beats = float(dm_beat.group(1).replace(',', '.'))
            if beats <= 0:
                raise ValueError(f"Длительность должна быть больше 0: '{token}'")
            dur_eighths = beats * 2.0
            dur_explicit = True
            raw = raw[:dm_beat.start()]
        else:
            dm_frac = re.search(r'/(16|8\.?|4\.?|2\.?|1\.?)$', raw)
            if dm_frac:
                d_str = dm_frac.group(1)
                if d_str in DUR_MAP:
                    dur_eighths = DUR_MAP[d_str]
                    dur_explicit = True
                    raw = raw[:dm_frac.start()]

        m = re.search(r'(-?\d+)$', raw)
        octave_val = int(m.group(1)) if m else 1
        note_orig = raw[:m.start()] if m else raw
        note_low = note_orig.lower()
        if note_low not in constants.NOTE_OFFSETS:
            raise ValueError(f"Неизвестная нота: '{token}'. Пример: до1, фад1, сиб:3, миб:0.5, c1, fis1")

        midi_pitch = (octave_val + 4) * 12 + constants.NOTE_OFFSETS[note_low]
        is_strong = (next_bar_start or note_orig[0].isupper()) and not is_passing
        is_short = is_passing or (dur_explicit and dur_eighths <= 1.0)
        timeline.append({
            'midi': midi_pitch, 'root': curr_key['root'], 'mode': curr_key['mode'],
            'fifths': curr_key['fifths'], 'key_label': curr_key['label'],
            'prefer_flats': curr_key['prefer_flats'], 'is_strong': is_strong,
            'is_bar_start': next_bar_start or not timeline, 'bar_idx': bar_idx,
            'is_passing': is_passing, 'is_short': is_short,
            'dur_eighths': dur_eighths, 'dur_explicit': dur_explicit,
            'is_caesura': False, 'raw_token': token,
            'input_spelling': INPUT_NOTE_SPELLING[note_low],
            'manual_key': manual_key_active, 'manual_key_change': manual_key_changed,
        })
        next_bar_start = False
        manual_key_changed = False

    if not timeline:
        raise ValueError("Не найдено ни одной ноты!")
    return timeline