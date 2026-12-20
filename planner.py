# planner.py — Этап 1: глобальный макро-анализатор формы, арпеджио, скрытых отклонений и фразировки

import constants
import rules
import theory_core
import tonal

_MACRO_CACHE = {}

# Спецификация макро-гармоний: (id, func, target, level, modes, degrees, bass_degs, seventh, leading, groups, base_cost, extra)
_MACRO_SPECS = [
    ('T',       'T',     None,      1, ('maj', 'min'), [1, 3, 5],           (1, 3),        None, None, ('T',),           0,  {'is_triad': True}),
    ('S',       'S',     None,      1, ('maj', 'min'), [4, 6, 1],           (4, 6),        None, None, ('S',),          14,  {'is_triad': True}),
    ('D',       'D',     None,      1, ('maj', 'min'), [5, 7, 2],           (5, 7, 2),     None, 7,    ('D', 'DVII'),   12,  {'is_triad': True}),
    ('D7',      'D',     None,      1, ('maj', 'min'), [5, 7, 2, 4],        (5, 7, 2, 4),  4,    7,    ('D7', 'D9'),    20,  {'is_triad': False}),
    ('SII',     'S',     None,      1, ('maj', 'min'), [2, 4, 6],           (2, 4),        None, None, ('SII', 'SII7'), 24,  {'is_triad': True}),
    ('VI',      'T',     None,      1, ('maj', 'min'), [6, 1, 3],           (6, 1),        None, None, ('VI', 'VI7'),   30,  {'is_triad': True}),
    ('K',       'K',     None,      1, ('maj', 'min'), [1, 3, 5],           (5,),          None, None, ('K',),          18,  {'is_triad': True, 'cadential_only': True}),

    # 3 курс
    ('SII7',    'S',     None,      2, ('maj', 'min'), [2, 4, 6, 1],        (2, 4, 6, 1),  1,    None, ('SII7',),       34,  {'is_triad': False}),
    ('III',     'T',     None,      2, ('maj',),       [3, 5, 7],           (3, 5),        None, None, ('III',),        54,  {'is_triad': True}),
    ('III_nat', 'T',     None,      2, ('min',),       [3, 5, 'b7'],        (3, 5),        None, None, ('III',),        48,  {'is_triad': True}),
    ('DVII7',   'D',     None,      2, ('maj', 'min'), [7, 2, 4, 6],        (7, 2, 4, 6),  6,    7,    ('DVII7',),      58,  {'is_triad': False}),
    ('d_nat',   'D',     None,      2, ('min',),       [5, 'b7', 2],        (5, 'b7'),     None, None, ('d_nat',),      56,  {'is_triad': True}),
    ('VII_nat', 'D',     None,      2, ('min',),       ['b7', 2, 4],        ('b7', 2),     None, None, ('VII_nat',),    56,  {'is_triad': True}),
    ('S_harm',  'S',     None,      2, ('maj',),       [4, 'b6', 1],        (4, 'b6'),     None, None, ('S',),          60,  {'is_triad': True, 'has_alt': True}),

    # Побочные доминанты (отклонения)
    ('SEC_II',  'SEC_D', 'SII',     2, ('maj',),       [6, '#1', 3, 5],     (6, '#1', 3, 5),   5,    '#1', ('SEC_II',),  40, {'is_triad': False, 'has_alt': True}),
    ('SEC_S',   'SEC_D', 'S',       2, ('maj',),       [1, 3, 5, 'b7'],     (1, 3, 5, 'b7'),   'b7', 3,    ('SEC_S',),   48, {'is_triad': False, 'has_alt': True}),
    ('SEC_S',   'SEC_D', 'S',       2, ('min',),       [1, '#3', 5, 'b7'],  (1, '#3', 5, 'b7'),'b7', '#3', ('SEC_S',),   44, {'is_triad': False, 'has_alt': True}),
    ('SEC_VI',  'SEC_D', 'VI',      2, ('maj',),       [3, '#5', 7, 2],     (3, '#5', 7, 2),   2,    '#5', ('SEC_VI',),  46, {'is_triad': False, 'has_alt': True}),
    ('SEC_VI',  'SEC_D', 'VI',      2, ('min',),       [3, 5, 'b7', 'b2'],  (3, 5, 'b7', 'b2'),'b2', 5,    ('SEC_VI',),  50, {'is_triad': False, 'has_alt': True}),
    ('SEC_III', 'SEC_D', 'III',     2, ('maj',),       [7, '#2', '#4', 6],  (7, '#2', '#4', 6),6,    '#2', ('SEC_III',), 62, {'is_triad': False, 'has_alt': True}),
    ('SEC_III', 'SEC_D', 'III',     2, ('min',),       ['b7', 2, 4, 6],     ('b7', 2, 4, 6),   6,    2,    ('SEC_III',), 44, {'is_triad': False, 'has_alt': False}),
    ('SEC_VII', 'SEC_D', 'VII_nat', 2, ('min',),       [4, '#6', 1, 3],     (4, '#6', 1, 3),   3,    '#6', ('SEC_VII',), 56, {'is_triad': False, 'has_alt': True}),

    # 4 курс
    ('DD',      'DD',    None,      3, ('maj',),       [2, '#4', 6, 1],     (2, '#4', 6, 1),   1,    '#4', ('DD',),      52, {'is_triad': False, 'has_alt': True}),
    ('DD',      'DD',    None,      3, ('min',),       [2, '#4', '#6', 1],  (2, '#4', '#6', 1),1,    '#4', ('DD',),      52, {'is_triad': False, 'has_alt': True}),
    ('N',       'S',     None,      3, ('maj',),       ['b2', 4, 'b6'],     (4, 'b2'),         None, None, ('N',),       64, {'is_triad': True,  'has_alt': True}),
    ('N',       'S',     None,      3, ('min',),       ['b2', 4, 6],        (4, 'b2'),         None, None, ('N',),       58, {'is_triad': True,  'has_alt': True}),
]

TARGET_MACRO_IDS = {
    'S':       frozenset(('S', 'S_harm')),
    'SII':     frozenset(('SII', 'SII7')),
    'VI':      frozenset(('VI',)),
    'III':     frozenset(('III', 'III_nat')),
    'VII_nat': frozenset(('VII_nat',)),
}

DECEPTIVE_MACRO_IDS = {
    'S':       frozenset(('SII', 'SII7')),
    'SII':     frozenset(('VI',)),
    'VI':      frozenset(('S',)),
    'III':     frozenset(('T',)),
    'VII_nat': frozenset(('T', 'S')),
}

# Диатонические и доминантовые аккордовые шаблоны для безтактового детектора арпеджио
_CHORD_TEMPLATES = (
    frozenset((0, 4, 7)),       # маж. трезвучие
    frozenset((0, 3, 7)),       # мин. трезвучие
    frozenset((0, 4, 7, 10)),   # мал. маж. септаккорд (D7 / SEC_D)
    frozenset((0, 3, 7, 10)),   # мал. мин. септаккорд (SII7)
    frozenset((0, 3, 6, 10)),   # полууменьшённый (sII7 / DVII7)
    frozenset((0, 3, 6, 9)),    # ум.7
)

def _is_chord_outline(pcs):
    if len(pcs) < 3 or len(pcs) > 4:
        return False
    for r in range(12):
        rel = frozenset((p - r) % 12 for p in pcs)
        for tmpl in _CHORD_TEMPLATES:
            if rel.issubset(tmpl):
                return True
    return False

def _get_macro_states(ki, max_level):
    ck = (ki['root'], ki['mode'], ki['fifths'], max_level)
    if ck in _MACRO_CACHE:
        return _MACRO_CACHE[ck]

    root, mode = ki['root'], ki['mode']
    scale = theory_core.get_scale_notes(root, mode)
    scale_set = frozenset(scale)
    out = []

    for mid, func, target, lvl, modes, degs, bass_degs, sev_d, lead_d, groups, bcost, extra in _MACRO_SPECS:
        if lvl > max_level or mode not in modes:
            continue
        tones = frozenset(theory_core.parse_degree(d, scale) for d in degs)
        bass_pcs = frozenset(theory_core.parse_degree(d, scale) for d in bass_degs)
        sev_pc = theory_core.parse_degree(sev_d, scale) if sev_d is not None else None
        lead_pc = theory_core.parse_degree(lead_d, scale) if lead_d is not None else None
        alt_pcs = frozenset(p for p in tones if p not in scale_set)
        out.append({
            'id': mid, 'func': func, 'target': target, 'level': lvl,
            'tones': tones, 'bass_pcs': bass_pcs, 'seventh_pc': sev_pc, 'leading_pc': lead_pc,
            'alt_pcs': alt_pcs, 'groups': frozenset(groups), 'base_cost': bcost,
            'is_triad': extra.get('is_triad', False),
            'cadential_only': extra.get('cadential_only', False),
            'has_alt': extra.get('has_alt', False),
            'key_root': root, 'key_mode': mode, 'key_fifths': ki['fifths'], 'key_label': ki['label'],
        })

    _MACRO_CACHE[ck] = out
    return out

def _segment_timeline(timeline, has_meter):
    """Разбивает таймлайн на такты/метрические сегменты (или выводит фразировку по гештальту без тактов)."""
    n = len(timeline)
    if has_meter:
        segs, cur = [], [0]
        for i in range(1, n):
            it = timeline[i]
            prev = timeline[i - 1]
            if (it.get('is_bar_start') or it.get('is_strong') or
                    it.get('manual_key_change') or prev.get('is_caesura')):
                segs.append(cur)
                cur = [i]
            else:
                cur.append(i)
        if cur:
            segs.append(cur)
        return segs

    # Без тактовых черт: 1D DP по мелодическим гештальтам (вспомогательные, арпеджио, гаммовые ходы)
    if n <= 3:
        return [list(range(n))]

    midis = [it['midi'] for it in timeline]
    # Оставляем последнюю ноту отдельной финальной опорой (если задача >= 4 нот)
    body_n = n - 1

    # dp[i][last_len] = (best_score, prev_i, prev_len)
    dp = [{} for _ in range(body_n + 1)]
    dp[0][0] = (0, -1, 0)

    for i in range(body_n):
        if not dp[i]:
            continue
        for L in (1, 2, 3, 4):
            j = i + L
            if j > body_n:
                continue
            # Не пересекаем цезуры и ручные смены тональности внутри куска
            if any(timeline[k].get('manual_key_change') or timeline[k - 1].get('is_caesura') for k in range(i + 1, j)):
                continue

            ms = midis[i:j]
            pcs = {m % 12 for m in ms}
            chunk_score = 0

            if L == 3:
                d1, d2 = ms[1] - ms[0], ms[2] - ms[1]
                is_neighbor = (ms[0] == ms[2] and abs(d1) in (1, 2))
                is_scale = (abs(d1) in (1, 2) and abs(d2) in (1, 2) and d1 * d2 > 0)
                has_leap = (abs(d1) >= 3 or abs(d2) >= 3)
                is_arp = (has_leap and _is_chord_outline(pcs))
                if is_neighbor:
                    chunk_score = -95
                elif is_arp:
                    chunk_score = -105
                elif is_scale:
                    chunk_score = -68
                else:
                    chunk_score = 18
            elif L == 4:
                diffs = [ms[k + 1] - ms[k] for k in range(3)]
                has_leap = any(abs(d) >= 3 for d in diffs)
                is_arp = (has_leap and _is_chord_outline(pcs))
                is_scale = all(abs(d) in (1, 2) for d in diffs) and (all(d > 0 for d in diffs) or all(d < 0 for d in diffs))
                if is_arp:
                    chunk_score = -80
                elif is_scale:
                    chunk_score = -45
                else:
                    chunk_score = 45
            elif L == 2:
                d = abs(ms[1] - ms[0])
                chunk_score = -12 if d in (3, 4, 5, 7) else 4
            else:  # L == 1
                chunk_score = 48

            for prev_L, (p_sc, _, _) in dp[i].items():
                reg_bonus = -32 if (prev_L == L and L in (2, 3, 4)) else 0
                tot = p_sc + chunk_score + reg_bonus
                if L not in dp[j] or tot < dp[j][L][0]:
                    dp[j][L] = (tot, i, prev_L)

    best_L = min(dp[body_n], key=lambda k: dp[body_n][k][0])
    segs = []
    cur_i, cur_L = body_n, best_L
    while cur_i > 0:
        _, prev_i, prev_L = dp[cur_i][cur_L]
        segs.append(list(range(prev_i, cur_i)))
        cur_i, cur_L = prev_i, prev_L
    segs.reverse()
    segs.append([n - 1])
    return segs

def _eval_span(timeline, idxs, mstate, task_type, auto_nct, rhythm, is_cadence_zone, is_first_seg, is_last_seg):
    """Оценивает, насколько хорошо отрезок idxs объясняется одной макро-гармонией mstate."""
    L = len(idxs)
    n = len(timeline)
    tones = mstate['tones']
    bass_pcs = mstate['bass_pcs']
    is_triad = mstate['is_triad']
    smooth = (rhythm == 'smooth')

    if mstate['cadential_only']:
        if is_first_seg or is_last_seg or not is_cadence_zone or L > 2:
            return None

    ncts = {}
    covered_pcs = set()
    cost = mstate['base_cost']
    has_alt_hit = False
    has_sev_hit = False

    if task_type == 'bass':
        for pos, idx in enumerate(idxs):
            it = timeline[idx]
            pc = it['midi'] % 12
            if it.get('is_passing'):
                ncts[idx] = 'explicit'
                continue
            if pc in bass_pcs:
                covered_pcs.add(pc)
                if pc in mstate['alt_pcs']:
                    has_alt_hit = True
                if pc == mstate['seventh_pc']:
                    has_sev_hit = True
            elif auto_nct and is_triad and 0 < pos < L - 1 and it.get('is_short'):
                d1 = it['midi'] - timeline[idxs[pos - 1]]['midi']
                d2 = timeline[idxs[pos + 1]]['midi'] - it['midi']
                if abs(d1) in (1, 2) and abs(d2) in (1, 2):
                    ncts[idx] = 'passing' if d1 * d2 > 0 else 'neighbor'
                    cost += 12
                else:
                    return None
            else:
                return None
        if L >= 2 and len(covered_pcs) >= 2:
            cost -= 18 if smooth else 6
        return cost, ncts, len(covered_pcs), False

    # Мелодия (сопрано)
    for pos, idx in enumerate(idxs):
        it = timeline[idx]
        m = it['midi']
        pc = m % 12
        if it.get('is_passing'):
            ncts[idx] = 'explicit'
            continue
        if pc in tones:
            covered_pcs.add(pc)
            if pc in mstate['alt_pcs']:
                has_alt_hit = True
            if pc == mstate['seventh_pc']:
                has_sev_hit = True
            continue

        # Нота не входит в аккорд — проверяем, является ли она чистым академическим НАЗ
        if not auto_nct:
            return None

        # 1) Приготовленное задержание на первой ноте отрезка
        if pos == 0 and idx > 0 and L >= 2:
            prev_m = timeline[idx - 1]['midi']
            nxt_m = timeline[idxs[1]]['midi']
            if (m == prev_m and (m - nxt_m) in (1, 2) and (nxt_m % 12) in tones
                    and it.get('is_strong') and not timeline[idxs[1]].get('is_strong')):
                ncts[idx] = 'suspension'
                cost += 14
                continue

        # 2) Внутренний проходящий или вспомогательный
        if 0 < pos < L - 1 and (is_triad or it.get('is_short')):
            pm = timeline[idxs[pos - 1]]['midi']
            nm = timeline[idxs[pos + 1]]['midi']
            d1, d2 = m - pm, nm - m
            if (pm % 12) in tones and (nm % 12) in tones:
                if abs(d1) in (1, 2) and abs(d2) in (1, 2) and d1 * d2 > 0:
                    ncts[idx] = 'passing'
                    cost += (6 if it.get('is_short') else (10 if smooth else 36))
                    continue
                if abs(d1) in (1, 2) and pm == nm:
                    ncts[idx] = 'neighbor'
                    cost += (8 if it.get('is_short') else (12 if smooth else 38))
                    continue

        # 3) Проходящий на последней ноте отрезка, ведущий плавно к первому звуку следующего отрезка
        if pos == L - 1 and L >= 2 and idx + 1 < n and (is_triad or it.get('is_short')):
            pm = timeline[idxs[pos - 1]]['midi']
            nm = timeline[idx + 1]['midi']
            d1, d2 = m - pm, nm - m
            if (pm % 12) in tones and abs(d1) in (1, 2) and abs(d2) in (1, 2) and d1 * d2 > 0:
                ncts[idx] = 'passing'
                cost += (8 if it.get('is_short') else (20 if smooth else 48))
                continue

        return None

    if not covered_pcs:
        return None

    # Не разрешаем 2 подряд неаккордовых без коротких длительностей
    nct_run = 0
    for idx in idxs:
        if idx in ncts and ncts[idx] != 'explicit':
            nct_run += 1
            if nct_run >= 2 and not timeline[idx].get('is_short'):
                return None
        else:
            nct_run = 0

    # Проверка арпеджио и очерчивания аккорда
    chord_tones_count = len(covered_pcs)
    is_arpeggio = False
    if L >= 3 and chord_tones_count >= 3:
        is_arpeggio = True
        cost -= 72 if smooth else 36
    elif L >= 2 and chord_tones_count >= 2:
        cost -= 24 if smooth else 10
        if L >= 3 and len(ncts) == 1:
            cost -= 18 if smooth else 4
    elif L >= 3 and len(ncts) == 1 and 'neighbor' in ncts.values():
        # Классический вспомогательный оборот (ля-сиб-ля на T, соль-ля-соль на D)
        cost -= 36 if smooth else 6

    # Бонус за разрешение септимы в мелодии вниз на следующем шаге
    last_idx = idxs[-1]
    sev_resolves_down = False
    if last_idx + 1 < n and mstate['seventh_pc'] is not None:
        lm = timeline[last_idx]['midi']
        nm = timeline[last_idx + 1]['midi']
        if lm % 12 == mstate['seventh_pc'] and (lm - nm) in (1, 2):
            sev_resolves_down = True
            cost -= 28

    # Защита от необоснованных побочных доминант и DD на одиночных диатонических нотах
    if mstate['func'] in ('SEC_D', 'DD'):
        if has_alt_hit:
            cost -= 38
        elif is_arpeggio:
            cost -= 28
        elif has_sev_hit and sev_resolves_down and chord_tones_count >= 2:
            cost -= 14
        else:
            # На одной обычной диатонической ноте побочная доминанта должна стоить дороже
            cost += 42 if L == 1 else 26

    # Бонус за окончание на тонике в финальном сегменте
    if is_last_seg:
        if mstate['id'] == 'T':
            cost -= 240 if (timeline[idxs[-1]]['midi'] % 12 == mstate['key_root']) else -160
        else:
            cost += 500
    if is_first_seg:
        if mstate['id'] == 'T':
            cost -= 130
        elif not timeline[0].get('is_strong') and mstate['func'] == 'D':
            cost -= 50
        else:
            cost += 120

    return cost, ncts, chord_tones_count, is_arpeggio

def _macro_transition_cost(pm, cm, prev_idxs, curr_idxs, timeline, max_level, auto_mod, is_internal=False):
    """Оценка функционального перехода между макро-гармониями (включая тонизации, кадансы и модуляции)."""
    if pm is None or cm is None:
        return 35

    same_key = (pm['key_root'] == cm['key_root'] and pm['key_mode'] == cm['key_mode'])
    pid, cid = pm['id'], cm['id']
    pf, cf = pm['func'], cm['func']
    cost = 0

    if same_key:
        if pid == cid:
            return 220 if not is_internal else 300

        # Кадансовый K64 обязан идти в D / D7
        if pid == 'K':
            if cf == 'D' and cid in ('D', 'D7'):
                return -95
            return 3500
        if cid == 'K':
            if pf in ('S', 'DD'):
                cost -= 45
            elif pf == 'T':
                cost += 20
            else:
                return 3500

        # Двойная доминанта
        if pf == 'DD':
            if cid in ('K', 'D', 'D7'):
                cost -= 65
            else:
                return 3500

        # Побочная доминанта (отклонение)
        if pf == 'SEC_D':
            tgt = pm['target']
            if cid in TARGET_MACRO_IDS.get(tgt, ()):
                cost -= 105
                # Доп. бонус, если септима в мелодии реально разрешилась вниз в цель
                if pm['seventh_pc'] is not None:
                    lm = timeline[prev_idxs[-1]]['midi']
                    nm = timeline[curr_idxs[0]]['midi']
                    if lm % 12 == pm['seventh_pc'] and (lm - nm) in (1, 2):
                        cost -= 30
            elif cid in DECEPTIVE_MACRO_IDS.get(tgt, ()):
                cost += 60
            else:
                return 3500

        # Запрет D → S и D → побочной к субдоминантовой группе (S, SII)
        if pf == 'D' and cf == 'S':
            return -35 if pid == 'd_nat' else 3200
        if pf == 'D' and cf == 'SEC_D' and cm['target'] in ('S', 'SII'):
            return 950

        # Неаполитанская гармония -> K / D
        if pid == 'N' and cid not in ('K', 'D', 'D7'):
            return 1600

        # Классический функциональный цикл
        if pf == 'T' and cf == 'S':
            cost -= 35
        elif pf == 'T' and cf == 'SEC_D' and cm['target'] in ('S', 'SII', 'VI'):
            cost -= 25
        elif pid == 'T' and cid == 'VI':
            cost -= 20
        elif pid == 'VI' and cf in ('S', 'SEC_D'):
            cost -= 35
        elif pf == 'S' and cf in ('D', 'K', 'DD'):
            cost -= 45
        elif pf == 'D' and cid == 'T':
            cost -= 50
        elif pf == 'D' and cid == 'VI':
            cost -= 10

        # Мелодическая симметрия соседних тактов (напр. T на [ля-сиб-ля] → D на [соль-ля-соль])
        if not is_internal and len(prev_idxs) == 3 and len(curr_idxs) == 3:
            p_m = [timeline[k]['midi'] for k in prev_idxs]
            c_m = [timeline[k]['midi'] for k in curr_idxs]
            if (p_m[0] == p_m[2] and c_m[0] == c_m[2] and
                    abs(p_m[1] - p_m[0]) in (1, 2) and abs(c_m[1] - c_m[0]) in (1, 2)):
                if (pid == 'T' and cid in ('D', 'D7', 'S')) or (pid in ('D', 'D7') and cid == 'T'):
                    cost -= 28
        return cost

    # Смена тональности
    if not auto_mod and not timeline[curr_idxs[0]].get('manual_key_change'):
        return 4000
    if pid in ('K', 'DD', 'SEC_D'):
        return 1200

    dist = tonal.key_distance(pm['key_fifths'], pm['key_mode'], cm['key_fifths'], cm['key_mode'])
    # Проверяем наличие диатонического посредника (общего трезвучия)
    has_pivot = False
    new_states = _get_macro_states(
        {'root': cm['key_root'], 'mode': cm['key_mode'], 'fifths': cm['key_fifths'], 'label': cm['key_label']},
        max_level,
    )
    for ns in new_states:
        if ns['tones'] == pm['tones'] and ns['id'] != 'K':
            has_pivot = True
            break

    if timeline[curr_idxs[0]].get('manual_key_change'):
        return -40 if has_pivot else 180
    base_sw = 240 if dist <= 1 else (360 if dist == 2 else 480)
    return base_sw - (90 if has_pivot else 0)

def _build_segment_options(timeline, seg_idxs, seg_keys, seg_i, num_segs, task_type, max_level, auto_nct, rhythm, near_caesura):
    """Строит варианты трактовки одного сегмента: 1 гармония, разбиение на 2 гармонии, либо свободный (None)."""
    L = len(seg_idxs)
    is_first = (seg_i == 0)
    is_last = (seg_i == num_segs - 1)
    segs_to_end = num_segs - 1 - seg_i
    pos_ratio = seg_i / max(num_segs - 1, 1)
    is_cadence_zone = (1 <= segs_to_end <= 2) or near_caesura or (num_segs >= 6 and 0.35 <= pos_ratio <= 0.58)
    smooth = (rhythm == 'smooth')

    options = []
    # А) Одна макро-гармония на весь сегмент
    for ki in seg_keys:
        for ms in _get_macro_states(ki, max_level):
            ev = _eval_span(timeline, seg_idxs, ms, task_type, auto_nct, rhythm, is_cadence_zone, is_first, is_last)
            if ev is None:
                continue
            sc, ncts, cov, is_arp = ev
            # Разрешение каданса: на предпоследнем сегменте поощряем D / D7
            if segs_to_end == 1 and ms['id'] in ('D', 'D7'):
                sc -= 35
            options.append({
                'score': sc,
                'first_m': ms,
                'last_m': ms,
                'first_idxs': seg_idxs,
                'last_idxs': seg_idxs,
                'parts': [(seg_idxs, ms, ncts, is_arp)],
            })

    # Б) Разбиение сегмента на 2 макро-гармонии (например K64 → D7 в кадансовом такте или D → T)
    if L >= 2 and not is_last:
        split_cands = []
        for ki in seg_keys:
            mstates = _get_macro_states(ki, max_level)
            for sp in range(1, L):
                left_idxs = seg_idxs[:sp]
                right_idxs = seg_idxs[sp:]

                left_ok = []
                for ms in mstates:
                    ev = _eval_span(timeline, left_idxs, ms, task_type, auto_nct, rhythm, is_cadence_zone, is_first, False)
                    if ev is not None:
                        left_ok.append((ev, ms))

                right_ok = []
                for ms in mstates:
                    if ms['cadential_only']:
                        continue  # K64 не может начинаться на слабой части такта
                    ev = _eval_span(timeline, right_idxs, ms, task_type, auto_nct, rhythm, is_cadence_zone, False, False)
                    if ev is not None:
                        right_ok.append((ev, ms))

                if not left_ok or not right_ok:
                    continue

                left_ok.sort(key=lambda x: x[0][0])
                right_ok.sort(key=lambda x: x[0][0])
                split_pen = 24 if smooth else 4

                for (l_sc, l_nct, _, l_arp), lm in left_ok[:10]:
                    for (r_sc, r_nct, _, r_arp), rm in right_ok[:10]:
                        if lm['id'] == rm['id']:
                            continue
                        tr = _macro_transition_cost(lm, rm, left_idxs, right_idxs, timeline, max_level, False, is_internal=True)
                        if tr >= 1500:
                            continue
                        tot = l_sc + r_sc + tr + split_pen
                        if segs_to_end == 1 and rm['id'] in ('D', 'D7'):
                            tot -= 55
                        split_cands.append({
                            'score': tot,
                            'first_m': lm,
                            'last_m': rm,
                            'first_idxs': left_idxs,
                            'last_idxs': right_idxs,
                            'parts': [(left_idxs, lm, l_nct, l_arp), (right_idxs, rm, r_nct, r_arp)],
                        })

        split_cands.sort(key=lambda x: x['score'])
        # Сохраняем лучшие разбиения с разнообразием по (first_id, last_id, key)
        seen_fl = set()
        for opt in split_cands:
            fk = (opt['first_m']['key_root'], opt['first_m']['key_mode'], opt['first_m']['id'], opt['last_m']['id'])
            if fk in seen_fl:
                continue
            seen_fl.add(fk)
            options.append(opt)
            if len(seen_fl) >= 28:
                break

    # В) Страховочный свободный вариант (если в такте 4+ разнородных нот — отдаём на откуп Этапу 2)
    options.append({
        'score': 185 * L,
        'first_m': None,
        'last_m': None,
        'first_idxs': seg_idxs,
        'last_idxs': seg_idxs,
        'parts': [(seg_idxs, None, {}, False)],
    })

    # Ограничиваем число вариантов на сегмент (сохраняя разнообразие по крайним функциям)
    if len(options) > 65:
        options.sort(key=lambda x: x['score'])
        options = options[:65]
    return options

def build_macro_plan(timeline, cand_keys_per_step, task_type='melody', max_level=3, auto_mod=True, auto_nct=True, rhythm='smooth'):
    """
    Строит глобальный тонально-функциональный план всей задачи (Этап 1).
    Возвращает (hints_per_step, summary_str).
    """
    n = len(timeline)
    if n < 3:
        return [None] * n, ""

    has_meter = any(it.get('is_strong') for it in timeline[1:])
    segs = _segment_timeline(timeline, has_meter)
    num_segs = len(segs)
    if num_segs < 2:
        return [None] * n, ""

    # Строим опции для каждого сегмента
    seg_options = []
    for si, s_idxs in enumerate(segs):
        # Объединяем тональности-кандидаты внутри сегмента
        k_map = {}
        for idx in s_idxs:
            for ki in cand_keys_per_step[idx]:
                k_map.setdefault((ki['root'], ki['mode']), ki)
        seg_keys = list(k_map.values())
        near_caesura = any(timeline[idx].get('is_caesura') for idx in s_idxs) or (
            si + 1 < num_segs and any(timeline[idx].get('is_caesura') for idx in segs[si + 1])
        )
        opts = _build_segment_options(
            timeline, s_idxs, seg_keys, si, num_segs, task_type, max_level, auto_nct, rhythm, near_caesura
        )
        seg_options.append(opts)

    # Точный глобальный Витерби по сегментам
    dp = [[(opt['score'], -1) for opt in seg_options[0]]]
    for si in range(1, num_segs):
        prev_opts = seg_options[si - 1]
        prev_dp = dp[si - 1]
        curr_opts = seg_options[si]
        curr_dp = []

        for c_opt in curr_opts:
            best_c = float('inf')
            best_p = 0
            cm = c_opt['first_m']
            c_idxs = c_opt['first_idxs']
            c_sc = c_opt['score']

            for pi, (p_tot, _) in enumerate(prev_dp):
                p_opt = prev_opts[pi]
                tr = _macro_transition_cost(
                    p_opt['last_m'], cm, p_opt['last_idxs'], c_idxs, timeline, max_level, auto_mod, is_internal=False
                )
                tot = p_tot + tr + c_sc
                if tot < best_c:
                    best_c = tot
                    best_p = pi
            curr_dp.append((best_c, best_p))
        dp.append(curr_dp)

    # Восстанавливаем оптимальный макро-путь
    best_last = min(range(len(dp[-1])), key=lambda k: dp[-1][k][0])
    chosen_opts = [None] * num_segs
    cur_idx = best_last
    for si in range(num_segs - 1, -1, -1):
        chosen_opts[si] = seg_options[si][cur_idx]
        cur_idx = dp[si][cur_idx][1]

    # Превращаем в пошаговую карту подсказок для Этапа 2 (solver.py)
    hints = [None] * n
    summary_parts = []
    for si, opt in enumerate(chosen_opts):
        part_labels = []
        for p_idxs, ms, ncts, is_arp in opt['parts']:
            if ms is None:
                part_labels.append('?')
                continue
            part_labels.append(ms['id'])
            for idx in p_idxs:
                hints[idx] = {
                    'key': (ms['key_root'], ms['key_mode']),
                    'macro_id': ms['id'],
                    'func': ms['func'],
                    'allowed_groups': ms['groups'],
                    'nct': ncts.get(idx),
                    'is_arpeggio': is_arp,
                    'seg_len': len(p_idxs),
                }
        summary_parts.append("→".join(part_labels))

    return hints, " | ".join(summary_parts)