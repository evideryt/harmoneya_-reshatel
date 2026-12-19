# ornament.py — пост-фигурация голосов (проходящие восьмые с проверкой голосоведения)

import copy
import constants
import spelling
import theory_core

def _scale_set_for_passing(root, mode, going_up):
    if mode == 'maj':
        return {(root + iv) % 12 for iv in (0, 2, 4, 5, 7, 9, 11)}
    if going_up:
        return {(root + iv) % 12 for iv in (0, 2, 3, 5, 7, 9, 11)}  # мел. минор вверх
    return {(root + iv) % 12 for iv in (0, 2, 3, 5, 7, 8, 10)}      # нат. минор вниз

def _is_passing_safe(a_pitches, mid_pitches, b_pitches, vi):
    """Проверяет отсутствие перекрещиваний и параллельных/антипараллельных 5 и 8."""
    # Порядок голосов S >= A >= T >= B
    if not (mid_pitches[0] >= mid_pitches[1] >= mid_pitches[2] >= mid_pitches[3]):
        return False
    if mid_pitches[0] - mid_pitches[1] > 12 or mid_pitches[1] - mid_pitches[2] > 12 or mid_pitches[2] - mid_pitches[3] > 24:
        return False

    # Запрещаем параллельные/антипараллельные 5/8 при выходе из проходящего звука в аккорд b
    m_v = b_pitches[vi] - mid_pitches[vi]
    for j in range(4):
        if j == vi:
            continue
        m_j = b_pitches[j] - mid_pitches[j]
        if m_j == 0:
            continue
        ip = (mid_pitches[vi] - mid_pitches[j]) % 12
        ic = (b_pitches[vi] - b_pitches[j]) % 12
        if ip == ic and ic in (0, 7):
            return False
        # Скрытые 5/8 крайних голосов
        if (vi, j) in ((0, 3), (3, 0)) and m_v * m_j > 0 and ic in (0, 7):
            return False
    return True

def _spell_diatonic(midi, root, mode, fifths, prefer_flats):
    scale = theory_core.get_scale_notes(root, mode)
    pc = midi % 12
    for idx, spc in enumerate(scale):
        if spc == pc:
            return spelling.spell_degree(idx + 1, fifths, mode, scale)
    if mode == 'min':
        if pc == (root + 10) % 12:
            return spelling.spell_degree('b7', fifths, mode, scale)
        if pc == (root + 9) % 12:
            return spelling.spell_degree('#6', fifths, mode, scale)
    return spelling.fallback_spell_midi(midi, prefer_flats)

def add_passing_tones(result_path, task_type='melody'):
    """Вставляет академические проходящие восьмые в свободные голоса (включая проходящую септиму)."""
    if len(result_path) < 2:
        return list(result_path)

    voice_order = (3, 2, 1) if task_type == 'melody' else (0, 2, 1)
    voice_names = ('S', 'A', 'T', 'B')
    out = []
    cooldown = 0

    for idx in range(len(result_path)):
        curr = copy.deepcopy(result_path[idx])
        if idx == len(result_path) - 1:
            out.append(curr)
            break

        nxt = result_path[idx + 1]
        dur = curr.get('dur_eighths', 2.0)

        # Не вставляем, если уже проходящая, короткая нота, цезура, задержание или модуляция
        can_insert = (
            cooldown == 0
            and not curr.get('is_passing')
            and not nxt.get('is_passing')
            and curr.get('nct_type') is None
            and not curr.get('is_caesura')
            and curr['key_root'] == nxt['key_root']
            and curr['key_mode'] == nxt['key_mode']
            and dur >= 2.0
        )

        inserted = None
        if can_insert:
            a_p = curr['pitches']
            b_p = nxt['pitches']
            for vi in voice_order:
                diff = b_p[vi] - a_p[vi]
                if abs(diff) not in (3, 4):
                    continue
                going_up = diff > 0
                scale_pcs = _scale_set_for_passing(curr['key_root'], curr['key_mode'], going_up)

                # Ищем диатоническую ступень строго между a_p[vi] и b_p[vi]
                step_dir = 1 if going_up else -1
                cands = [p for p in range(a_p[vi] + step_dir, b_p[vi], step_dir) if (p % 12) in scale_pcs]
                if not cands:
                    continue
                mid_pitch = cands[0]
                mid_p = list(a_p)
                mid_p[vi] = mid_pitch
                mid_tuple = tuple(mid_p)

                if not _is_passing_safe(a_p, mid_tuple, b_p, vi):
                    continue

                # Делим длительность текущего аккорда пополам
                half = dur / 2.0
                curr['dur_eighths'] = half

                sp = list(curr['spellings'])
                sp[vi] = _spell_diatonic(mid_pitch, curr['key_root'], curr['key_mode'], curr['key_fifths'], curr['prefer_flats'])

                # Особая подпись для проходящей септимы (D53 -> T)
                is_pass_7 = (
                    curr['chord_name'] in ('D53', 'D6')
                    and nxt['func'] == 'T'
                    and mid_pitch % 12 == (curr['key_root'] + 5) % 12
                )
                disp = f"~7({voice_names[vi]})" if is_pass_7 else f"~п({voice_names[vi]})"

                inserted = {
                    'S': mid_tuple[0], 'A': mid_tuple[1], 'T': mid_tuple[2], 'B': mid_tuple[3],
                    'pitches': mid_tuple, 'pcs': tuple(x % 12 for x in mid_tuple),
                    'spellings': tuple(sp), 'chord_name': curr['chord_name'],
                    'display': disp, 'func': curr['func'], 'group': curr['group'],
                    'key_root': curr['key_root'], 'key_mode': curr['key_mode'],
                    'key_fifths': curr['key_fifths'], 'key_label': curr['key_label'],
                    'prefer_flats': curr['prefer_flats'], 'is_strong': False,
                    'is_bar_start': False, 'bar_idx': curr['bar_idx'],
                    'is_caesura': False, 'is_passing': True, 'nct_type': 'ornament',
                    'dur_eighths': half, 'raw_token': '',
                }
                break

        out.append(curr)
        if inserted:
            out.append(inserted)
            cooldown = 1  # не лепим проходящие на каждом шаге подряд
        elif cooldown > 0:
            cooldown -= 1

    return out