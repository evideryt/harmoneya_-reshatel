# tonal.py — автодетект тонального плана и родства тональностей (1–4 курс)

import constants
import spelling

_SCALE_CACHE = {}

def _scale_pcs(root, mode):
    ck = (root, mode)
    if ck not in _SCALE_CACHE:
        if mode == 'maj':
            core = frozenset((root + iv) % 12 for iv in (0, 2, 4, 5, 7, 9, 11))
            ext = core | frozenset(((root + 8) % 12,))  # b6 гарм. мажора
        else:
            core = frozenset((root + iv) % 12 for iv in (0, 2, 3, 5, 7, 8, 10, 11))
            ext = core | frozenset(((root + 9) % 12,))  # #6 мел. минора
        _SCALE_CACHE[ck] = (core, ext)
    return _SCALE_CACHE[ck]

def key_distance(f1, m1, f2, m2):
    """Степень родства тональностей по русской школе гармонии (0..3)."""
    if f1 == f2 and m1 == m2:
        return 0
    df = f2 - f1
    if m1 == 'maj':
        if (df == 0 and m2 == 'min') or (df in (-1, 1)) or (df == -4 and m2 == 'min'):
            return 1
        if (df == -3 and m2 == 'min') or abs(df) <= 2:
            return 2
    else:
        if (df == 0 and m2 == 'maj') or (df in (-1, 1)) or (df == 4 and m2 == 'maj'):
            return 1
        if (df == 3 and m2 == 'maj') or abs(df) <= 2:
            return 2
    return 3

def _build_key_pool(base_fifths, base_mode, max_level):
    """Список уникальных по (root, mode) тональностей с ближайшими знаками при ключе."""
    by_rm = {}
    for f in range(-7, 8):
        for m in ('maj', 'min'):
            ki = spelling.key_info_from_fifths(f, m)
            rm = (ki['root'], m)
            if rm not in by_rm or abs(f - base_fifths) < abs(by_rm[rm]['fifths'] - base_fifths):
                by_rm[rm] = ki

    pool = list(by_rm.values())
    if max_level == 1:
        return [k for k in pool if key_distance(base_fifths, base_mode, k['fifths'], k['mode']) <= 1]
    if max_level == 2:
        return [k for k in pool if key_distance(base_fifths, base_mode, k['fifths'], k['mode']) <= 2]
    return pool

def _key_from_item(item):
    return {
        'fifths': item['fifths'], 'root': item['root'], 'mode': item['mode'],
        'prefer_flats': item['prefer_flats'], 'label': item['key_label'],
        'sig_key': '0' if item['fifths'] == 0 else (f"{item['fifths']}s" if item['fifths'] > 0 else f"{-item['fifths']}b"),
    }

def get_candidate_keys(timeline, max_level=3, auto_mod=True):
    """Для каждого шага таймлайна возвращает 1..3 наиболее вероятные тональности."""
    n = len(timeline)
    if not auto_mod or n <= 2:
        return [[_key_from_item(it)] for it in timeline]

    base = _key_from_item(timeline[0])
    bf, bm = base['fifths'], base['mode']
    base_core, _ = _scale_pcs(base['root'], bm)

    # Если вся мелодия/бас чисто диатонические в исходной тональности:
    # на 1-м уровне модуляции не ищем; на 2-3 уровне не ищем фейковых модуляций, если нет цезур и финал на тонике
    all_diatonic = all((it['midi'] % 12) in base_core or it.get('is_passing') for it in timeline)
    has_caesura = any(it.get('is_caesura') for it in timeline[:-1])
    ends_on_tonic = (timeline[-1]['midi'] % 12 == base['root'])
    if all_diatonic and (max_level == 1 or (ends_on_tonic and not has_caesura)):
        return [[_key_from_item(it)] for it in timeline]

    pool = _build_key_pool(bf, bm, max_level)
    pcs = [it['midi'] % 12 for it in timeline]
    max_cands = 2 if max_level == 1 else (3 if max_level == 2 else 3)
    raw_selected = []
    for i, it in enumerate(timeline):
        if it.get('manual_key') or i == 0:
            raw_selected.append([_key_from_item(it)])
            continue

        lo = max(0, i - 2)
        hi = min(n, i + 6)
        scored = []

        for ki in pool:
            kr, km, kf = ki['root'], ki['mode'], ki['fifths']
            core, ext = _scale_pcs(kr, km)
            dist = key_distance(bf, bm, kf, km)

            # Базовое предпочтение стартовой и родственных тональностей
            if dist == 0:
                score = 1.55
            elif dist == 1:
                score = 0.55 if max_level >= 2 else -0.4
            elif dist == 2:
                score = -0.35 if max_level >= 3 else -1.2
            else:
                score = -0.95

            # Диатоническое совпадение в окне (с акцентом на ближайшие ноты)
            w_sum = 0.0
            hit_sum = 0.0
            for j in range(lo, hi):
                w = 2.0 if j == i else (1.4 if abs(j - i) == 1 else 1.0)
                if timeline[j].get('is_passing'):
                    w *= 0.35
                w_sum += w
                pc = pcs[j]
                if pc in core:
                    hit_sum += w
                elif pc in ext:
                    hit_sum += w * 0.55
                else:
                    hit_sum -= w * 0.85
            score += 3.2 * (hit_sum / max(w_sum, 0.1))

            # Кадансовые триггеры: вводный тон -> тоника или V -> I на сильной/цезуре/финале
            lead_pc = (kr + 11) % 12
            dom_pc = (kr + 7) % 12
            for j in range(max(lo, i), min(n - 1, i + 5)):
                if pcs[j + 1] == kr and pcs[j] in (lead_pc, dom_pc):
                    nxt = timeline[j + 1]
                    is_end = (j + 1 == n - 1)
                    if is_end:
                        score += 5.5 if pcs[j] == lead_pc else 3.2
                    elif nxt.get('is_caesura') or nxt.get('is_strong'):
                        score += 2.6 if pcs[j] == lead_pc else 1.3

            # Якорь на финальную ноту (если она тоника кандидата)
            if i >= n - 5 and pcs[-1] == kr:
                score += 2.0
                if n >= 2 and pcs[-2] in (lead_pc, dom_pc, (kr + 2) % 12):
                    score += 1.4

            # Якорь на ближайшую цезуру (тоника или доминанта на цезуре)
            for j in range(i, min(n, i + 4)):
                if timeline[j].get('is_caesura'):
                    if pcs[j] == kr:
                        score += 1.4
                    elif pcs[j] == dom_pc:
                        score += 0.8
                    break

            scored.append((score, ki))

        scored.sort(key=lambda x: x[0], reverse=True)
        chosen = []
        seen = set()

        # Всегда включаем текущую базовую/активную тональность из таймлайна
        cur_k = _key_from_item(it)
        chosen.append(cur_k)
        seen.add((cur_k['root'], cur_k['mode']))

        best_score = scored[0][0]
        for sc, ki in scored:
            rm = (ki['root'], ki['mode'])
            if rm in seen:
                continue
            # Берём кандидатов, которые не слишком сильно проигрывают лидеру
            if len(chosen) < max_cands and (sc >= best_score - 2.3 or len(chosen) == 1):
                chosen.append(ki)
                seen.add(rm)
            if len(chosen) >= max_cands:
                break

        raw_selected.append(chosen)

    # Пробрасываем сильные новые тональности на 1-2 шага назад (для выбора лучшего посредника)
    final_selected = [list(c) for c in raw_selected]
    for i in range(n - 2, 0, -1):
        if timeline[i].get('manual_key'):
            continue
        seen = {(k['root'], k['mode']) for k in final_selected[i]}
        for ki in raw_selected[i + 1][:2]:
            rm = (ki['root'], ki['mode'])
            if rm not in seen and len(final_selected[i]) < 4:
                final_selected[i].append(ki)
                seen.add(rm)

    return final_selected

def summarize_tonal_plan(result_path):
    """Возвращает строку вида 'C-dur → a-moll → G-dur'."""
    plan = []
    for it in result_path:
        lbl = it.get('key_label')
        if lbl and (not plan or plan[-1] != lbl):
            plan.append(lbl)
    return " → ".join(plan)
