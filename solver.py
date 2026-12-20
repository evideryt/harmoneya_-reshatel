# solver.py — Joint Key+Chord+NCT триграммный Beam Search (автомодуляции, проходящие, задержания)

import constants
import theory_core
import rules
import spelling
import tonal
import planner
NCT_DISPLAY = {
    'passing':      '~прох.',
    'neighbor':     '~всп.',
    'anticipation': '~пред.',
    'explicit':     '~НАЗ',
}

def _classify_nct(timeline, idx, auto_nct):
    """Определяет допустимый тип неаккордового звука на позиции idx."""
    n = len(timeline)
    it = timeline[idx]
    if idx == 0:
        return None
    if it.get('is_passing'):
        return 'explicit'
    if not auto_nct or idx >= n - 1:
        return None

    prev_m = timeline[idx - 1]['midi']
    curr_m = it['midi']
    next_m = timeline[idx + 1]['midi']
    d1, d2 = curr_m - prev_m, next_m - curr_m

    # На сильной доле допускаем только приготовленное задержание (обрабатывается отдельно)
    if it.get('is_strong') and not it.get('is_short'):
        return None

    if abs(d1) in (1, 2) and abs(d2) in (1, 2) and d1 * d2 > 0:
        return 'passing'
    if abs(d1) in (1, 2) and next_m == prev_m:
        return 'neighbor'
    if curr_m == next_m and abs(d1) in (1, 2) and (it.get('is_short') or idx == n - 2 or timeline[idx + 1].get('is_caesura')):
        return 'anticipation'
    return None

def _is_suspension_spot(timeline, idx, auto_nct):
    if not auto_nct or idx <= 0 or idx >= len(timeline) - 1:
        return False
    it, nxt = timeline[idx], timeline[idx + 1]
    if it.get('is_passing') or nxt.get('is_passing'):
        return False
    if not it.get('is_strong') or nxt.get('is_strong'):
        return False
    return it['midi'] == timeline[idx - 1]['midi'] and (it['midi'] - nxt['midi']) in (1, 2)

def _build_nct_node(item, prev_node, nct_type, task_type):
    """Создаёт узел проходящего/вспомогательного/предъёма поверх текущего аккорда."""
    anchor = prev_node.get('anchor', prev_node)
    nct_count = prev_node.get('nct_count', 0) + 1
    max_nct = 2 if item.get('is_short') else 1
    if nct_count > max_nct and nct_type != 'explicit':
        return None

    fv = 3 if task_type == 'bass' else 0
    pitches = list(anchor['pitches'])
    pitches[fv] = item['midi']

    # Проверка порядка голосов без перекрещивания
    if not (pitches[0] >= pitches[1] >= pitches[2] >= pitches[3]):
        return None
    if fv == 0 and (pitches[0] - pitches[1]) > 14:
        return None
    if fv == 3 and (pitches[2] - pitches[3]) > 26:
        return None

    sp = list(anchor['spellings'])
    sp[fv] = item.get('input_spelling') or spelling.fallback_spell_midi(item['midi'], anchor['prefer_flats'])

    return {
        'S': pitches[0], 'A': pitches[1], 'T': pitches[2], 'B': pitches[3],
        'pitches': tuple(pitches), 'pcs': tuple(p % 12 for p in pitches),
        'spellings': tuple(sp),
        'chord_name': anchor['chord_name'], 'display': NCT_DISPLAY.get(nct_type, '~НАЗ'),
        'func': anchor['func'], 'group': anchor['group'], 'target': anchor.get('target'),
        'doubled_pc': anchor.get('doubled_pc'), 'spacing': anchor['spacing'],
        'seventh_voice': anchor.get('seventh_voice'), 'ninth_voice': anchor.get('ninth_voice'),
        'leading_voice': anchor.get('leading_voice'),
        'alt_up_voices': anchor.get('alt_up_voices', ()),
        'alt_down_voices': anchor.get('alt_down_voices', ()),
        'unary_cost': 0, 'tones': anchor['tones'],
        'key_root': anchor['key_root'], 'key_mode': anchor['key_mode'],
        'key_fifths': anchor['key_fifths'], 'key_label': anchor['key_label'],
        'prefer_flats': anchor['prefer_flats'],
        'is_strong': False, 'is_bar_start': item['is_bar_start'], 'bar_idx': item['bar_idx'],
        'is_caesura': item['is_caesura'], 'is_passing': True,
        'dur_eighths': item['dur_eighths'], 'dur_explicit': item['dur_explicit'],
        'raw_token': item.get('raw_token', ''),
        'manual_key': item.get('manual_key', False),
        'manual_key_change': False,
        'nct_type': nct_type, 'anchor': anchor, 'nct_count': nct_count,
    }

def _build_suspension_nodes(item, next_layer, task_type):
    """Создаёт кандидаты задержаний на сильной доле на базе аккордов разрешения next_layer."""
    fv = 3 if task_type == 'bass' else 0
    susp_midi = item['midi']
    susp_pc = susp_midi % 12
    out = []

    # Отбираем до 30 лучших воисингов разрешения
    sorted_next = sorted(next_layer, key=lambda x: x['unary_cost'])[:30]
    seen_keys = set()
    for res_node in sorted_next:
        if susp_pc in res_node['tones']:
            continue  # это аккордовый звук, а не диссонирующее задержание
        res_pc = res_node['pitches'][fv] % 12
        p = list(res_node['pitches'])
        p[fv] = susp_midi

        # Проверка порядка голосов
        if fv == 0 and not (p[0] > p[1] >= p[2] >= p[3] and p[0] - p[1] <= 12):
            continue
        if fv == 3 and not (p[0] >= p[1] >= p[2] > p[3] and p[2] - p[3] <= 24):
            continue

        # Тон разрешения не должен удваиваться в средних голосах (кроме 9-8 в сопрано к басу)
        bad_dbl = False
        for j in range(4):
            if j == fv:
                continue
            if p[j] % 12 == res_pc:
                if not (fv == 0 and j == 3 and p[0] - p[3] >= 13):
                    bad_dbl = True
                    break
        if bad_dbl:
            continue

        rk = (res_node['chord_name'], res_node['pitches'], res_node['key_root'], res_node['key_mode'])
        if rk in seen_keys:
            continue
        seen_keys.add(rk)

        sp = list(res_node['spellings'])
        sp[fv] = item.get('input_spelling') or spelling.fallback_spell_midi(susp_midi, res_node['prefer_flats'])

        out.append({
            'S': p[0], 'A': p[1], 'T': p[2], 'B': p[3],
            'pitches': tuple(p), 'pcs': tuple(x % 12 for x in p),
            'spellings': tuple(sp),
            'chord_name': res_node['chord_name'], 'display': f"{res_node['display']}(з)",
            'func': res_node['func'], 'group': res_node['group'], 'target': res_node.get('target'),
            'doubled_pc': res_node.get('doubled_pc'), 'spacing': res_node['spacing'],
            'seventh_voice': res_node.get('seventh_voice'), 'ninth_voice': res_node.get('ninth_voice'),
            'leading_voice': res_node.get('leading_voice'),
            'alt_up_voices': res_node.get('alt_up_voices', ()),
            'alt_down_voices': res_node.get('alt_down_voices', ()),
            'unary_cost': res_node['unary_cost'], 'tones': res_node['tones'],
            'key_root': res_node['key_root'], 'key_mode': res_node['key_mode'],
            'key_fifths': res_node['key_fifths'], 'key_label': res_node['key_label'],
            'prefer_flats': res_node['prefer_flats'],
            'is_strong': item['is_strong'], 'is_bar_start': item['is_bar_start'], 'bar_idx': item['bar_idx'],
            'is_caesura': item['is_caesura'], 'is_passing': False,
            'dur_eighths': item['dur_eighths'], 'dur_explicit': item['dur_explicit'],
            'raw_token': item.get('raw_token', ''),
            'manual_key': item.get('manual_key', False),
            'manual_key_change': item.get('manual_key_change', False),
            'nct_type': 'suspension', 'base_voicing': res_node, 'resolve_key': rk,
        })
    return out

def _generate_chord_layer(item, cand_keys, task_type, max_level):
    opts = []
    for ki in cand_keys:
        for cname, info in constants.CHORD_TABLE.items():
            if info['level'] > max_level or ki['mode'] not in info['modes']:
                continue
            if task_type == 'melody':
                vs = theory_core.generate_voicings(cname, item['midi'], ki['root'], ki['mode'], ki['fifths'])
            else:
                vs = theory_core.generate_voicings_for_bass(cname, item['midi'], ki['root'], ki['mode'], ki['fifths'])
            for v in vs:
                v['key_root'] = ki['root']
                v['key_mode'] = ki['mode']
                v['key_fifths'] = ki['fifths']
                v['key_label'] = ki['label']
                v['prefer_flats'] = ki['prefer_flats']
                v['is_strong'] = item['is_strong']
                v['is_bar_start'] = item['is_bar_start']
                v['bar_idx'] = item['bar_idx']
                v['is_caesura'] = item['is_caesura']
                v['is_passing'] = False
                v['dur_eighths'] = item['dur_eighths']
                v['dur_explicit'] = item['dur_explicit']
                v['raw_token'] = item.get('raw_token', '')
                v['manual_key'] = item.get('manual_key', False)
                v['manual_key_change'] = item.get('manual_key_change', False)
                v['nct_type'] = None
            opts.extend(vs)

    # Ограничиваем размер слоя при нескольких тональностях с сохранением разнообразия
    if len(opts) > 520:
        by_kg = {}
        for v in opts:
            by_kg.setdefault((v['key_root'], v['key_mode'], v['group']), []).append(v)
        pruned = []
        for lst in by_kg.values():
            lst.sort(key=lambda x: x['unary_cost'])
            pruned.extend(lst[:18])
        opts = pruned
    return opts

def _get_anchor_and_prev_anchor(history, step_i, prev_state_idx):
    """Возвращает последний реальный аккорд (anchor) и пред-предыдущий реальный аккорд (pp_anchor)."""
    _, p_node, pp_s_idx = history[step_i - 1][prev_state_idx]
    anchor = p_node.get('anchor', p_node)
    if anchor.get('nct_type') == 'suspension':
        anchor = anchor['base_voicing']

    # Ищем пред-предыдущий реальный аккорд
    pp_node = None
    cur_i, cur_s = step_i - 1, pp_s_idx
    # Если сам p_node был NCT, сначала отматываем до его anchor
    hops = p_node.get('nct_count', 0)
    while hops > 0 and cur_i > 0 and cur_s != -1:
        cur_i -= 1
        _, _, cur_s = history[cur_i][cur_s]
        hops -= 1
    while cur_i > 0 and cur_s != -1:
        cur_i -= 1
        _, cand, prev_s = history[cur_i][cur_s]
        if cand.get('nct_type') in (None, 'suspension'):
            pp_node = cand['base_voicing'] if cand.get('nct_type') == 'suspension' else cand
            break
        cur_s = prev_s
    return p_node, anchor, pp_node

def solve(timeline_data, task_type='melody', max_level=3, auto_mod=True, auto_nct=True, beam_width=120, rhythm='smooth'):
    if not timeline_data:
        raise ValueError("Пустая последовательность нот!")

    n = len(timeline_data)
    has_meter = any(it.get('is_strong') for it in timeline_data[1:])
    near_caesuras = [any(timeline_data[j].get('is_caesura') for j in range(i + 1, min(n, i + 4))) for i in range(n)]
    cand_keys_per_step = tonal.get_candidate_keys(timeline_data, max_level=max_level, auto_mod=auto_mod)
    macro_plan, _ = planner.build_macro_plan(
        timeline_data, cand_keys_per_step, task_type=task_type,
        max_level=max_level, auto_mod=auto_mod, auto_nct=auto_nct, rhythm=rhythm
    )
    start_key = (timeline_data[0]['root'], timeline_data[0]['mode'])
    layers = []
    nct_kinds = [_classify_nct(timeline_data, i, auto_nct) for i in range(n)]
    for i, item in enumerate(timeline_data):
        if nct_kinds[i] == 'explicit':
            layers.append([])  # для ручной тильды '~' ставим строго НАЗ
            continue
        opts = _generate_chord_layer(item, cand_keys_per_step[i], task_type, max_level)
        if not opts and nct_kinds[i] is None:
            note_lbl = spelling.note_name_from_midi(item['midi'], item['prefer_flats'], item.get('input_spelling'))
            raise ValueError(f"Нет аккордов для ноты {note_lbl} в {item['key_label']} (уровень {max_level}).")
        layers.append(opts)

    # Добавляем узлы задержаний (на базе аккордов разрешения layers[i+1])
    for i in range(1, n - 1):
        if _is_suspension_spot(timeline_data, i, auto_nct) and layers[i + 1]:
            layers[i].extend(_build_suspension_nodes(timeline_data[i], layers[i + 1], task_type))

    if not layers[0]:
        note_lbl = spelling.note_name_from_midi(timeline_data[0]['midi'], timeline_data[0]['prefer_flats'])
        raise ValueError(f"Не удалось начать задачу с ноты {note_lbl} в {timeline_data[0]['key_label']}.")

    # 2. Инициализация Beam Search: history[i] = [(cost, node_dict, prev_state_idx), ...]
    def _macro_bonus(nd, hint):
        if hint is None:
            return 0
        if (nd['key_root'], nd['key_mode']) != hint['key'] or nd['group'] not in hint['allowed_groups']:
            return 0
        # Если макро-план на этой ноте предсказывает проходящий/вспомогательный, не даём бонус за смену аккорда
        if hint.get('nct') in ('passing', 'neighbor') and rhythm == 'smooth':
            return 0
        mid = hint['macro_id']
        if rhythm == 'smooth':
            if hint.get('is_arpeggio') or mid.startswith('SEC_') or mid in ('K', 'DD'):
                return -125
            return -75
        else:
            if mid.startswith('SEC_') or mid in ('K', 'DD'):
                return -85
            return -35

    history = []
    init_states = [
        (rules.calculate_start_cost(nd) + nd['unary_cost'] + _macro_bonus(nd, macro_plan[0]), nd, -1)
        for nd in layers[0]
    ]
    init_states.sort(key=lambda x: x[0])
    history.append(init_states[:beam_width])

    fv = 3 if task_type == 'bass' else 0

    for i in range(1, n):
        prev_states = history[i - 1]
        is_last = (i == n - 1)
        curr_layer = layers[i]
        nct_kind = nct_kinds[i]
        item = timeline_data[i]
        hint = macro_plan[i]
        candidates = []

        # Предвычисляем anchor и pp_node для каждого состояния в prev_states
        prev_info = []
        for ps_idx, (p_cost, p_node, _) in enumerate(prev_states):
            _, anchor, pp_node = _get_anchor_and_prev_anchor(history, i, ps_idx)
            prev_info.append((ps_idx, p_cost, p_node, anchor, pp_node))

        # А) Переходы в обычные аккорды и задержания из curr_layer
        for c_node in curr_layer:
            c_is_susp = (c_node.get('nct_type') == 'suspension')
            m_bonus = _macro_bonus(c_node['base_voicing'] if c_is_susp else c_node, hint)
            if c_is_susp and hint is not None and hint.get('nct') == 'suspension':
                m_bonus -= 45
            best_for_curr = []

            for ps_idx, p_cost, p_node, anchor, pp_node in prev_info:
                p_nct = p_node.get('nct_type')

                # Если предыдущий шаг был задержанием — разрешаемся строго в его цель!
                if p_nct == 'suspension':
                    if c_is_susp:
                        continue
                    c_rk = (c_node['chord_name'], c_node['pitches'], c_node['key_root'], c_node['key_mode'])
                    if c_rk == p_node['resolve_key']:
                        best_for_curr.append((p_cost - 190 + m_bonus, c_node, ps_idx))
                    continue

                if c_is_susp:
                    # Задержание должно быть приготовлено (тот же звук в том же голосе)
                    if p_node['pitches'][fv] != c_node['pitches'][fv]:
                        continue
                    tc = p_cost + rules.calculate_cost(
                        anchor, c_node['base_voicing'], pp_node, task_type, max_level, False, auto_mod,
                        has_meter=has_meter, steps_to_end=n - 1 - i,
                        step_idx=i, total_steps=n, near_caesura=near_caesuras[i],
                        prev_nct_type=p_nct, rhythm=rhythm
                    ) + 45 + m_bonus
                    # Перекрещивание с реальной задержанной нотой
                    cp, pp_ = c_node['pitches'], p_node['pitches']
                    if (cp[1] > pp_[0] or cp[2] > pp_[1] or cp[3] > pp_[2] or
                        cp[0] < pp_[1] or cp[1] < pp_[2] or cp[2] < pp_[3]):
                        tc += 4500
                    best_for_curr.append((tc, c_node, ps_idx))
                    continue

                # Обычный переход (от реального аккорда или после проходящего/вспомогательного)
                tc = p_cost + rules.calculate_cost(
                    anchor, c_node, pp_node, task_type, max_level, is_last, auto_mod,
                    has_meter=has_meter, steps_to_end=n - 1 - i,
                    step_idx=i, total_steps=n, near_caesura=near_caesuras[i],
                    prev_nct_type=p_nct, rhythm=rhythm
                ) + m_bonus
                if p_nct is not None:
                    tc += rules.check_nct_exit(p_node, c_node, task_type)
                    # После проходящей между перемещениями одной гармонии даём лёгкий бонус на слабой доле
                    if (p_nct == 'passing' and not c_node.get('is_strong') and
                        anchor['key_root'] == c_node['key_root'] and anchor['key_mode'] == c_node['key_mode'] and
                        anchor['group'] == c_node['group'] and anchor['pitches'] != c_node['pitches']):
                        tc -= 20
                best_for_curr.append((tc, c_node, ps_idx))

            if best_for_curr:
                best_for_curr.sort(key=lambda x: x[0])
                candidates.extend(best_for_curr[:2])
        if nct_kind is not None:
            for ps_idx, p_cost, p_node, anchor, _ in prev_info:
                if p_node.get('nct_type') == 'suspension':
                    continue
                nct_node = _build_nct_node(item, p_node, nct_kind, task_type)
                if nct_node is None:
                    continue

                same_bar_nct = (anchor.get('bar_idx') == item['bar_idx'])
                in_chord = (item['midi'] % 12) in anchor['tones']
                near_end = (i == n - 2)
                unstable_anchor = (
                    anchor['seventh_voice'] is not None
                    or anchor['ninth_voice'] is not None
                    or anchor['func'] in ('SEC_D', 'DD', 'K')
                    or anchor['chord_name'] in ('T64', 'D64', 'S64', 's64_harm', 'DVII6', 'VII53_nat', 'VII6_nat')
                )
                if not item.get('is_short') and nct_kind in ('passing', 'neighbor') and unstable_anchor:
                    continue

                harsh_clash = (
                    not item.get('is_short')
                    and any(abs(item['midi'] - nct_node['pitches'][j]) % 12 in (1, 11) for j in range(4) if j != fv)
                )
                if nct_kind == 'explicit':
                    step_cost = -250
                elif item.get('is_short'):
                    step_cost = -75 if nct_kind == 'passing' else -55
                elif nct_kind in ('passing', 'neighbor'):
                    if rhythm == 'smooth' and not in_chord and not near_end and (same_bar_nct or not has_meter):
                        step_cost = 10 if nct_kind == 'passing' else 22
                    else:
                        step_cost = (75 if in_chord else 55) if nct_kind == 'passing' else (80 if in_chord else 65)
                    if has_meter and not same_bar_nct:
                        step_cost += 140
                    if unstable_anchor:
                        step_cost += 110
                    if harsh_clash:
                        step_cost += 75
                else:  # anticipation
                    step_cost = 25 if rhythm == 'smooth' else 40

                if hint is not None and hint.get('nct') == nct_kind:
                    if (anchor['key_root'], anchor['key_mode']) == hint['key'] and anchor['group'] in hint['allowed_groups']:
                        step_cost -= (65 if rhythm == 'smooth' else 15)

                candidates.append((p_cost + step_cost, nct_node, ps_idx))
        if not candidates:
            note_lbl = spelling.note_name_from_midi(item['midi'], item['prefer_flats'], item.get('input_spelling'))
            raise ValueError(f"Не удалось построить голосоведение на шаге {i+1} ({note_lbl}). Попробуйте поднять курс или включить Авто-НАЗ.")

        candidates.sort(key=lambda x: x[0])

        # Отбор луча с сохранением разнообразия по (тональность, группа аккорда, тип НАЗ)
        next_beam, kg_cnt, overflow = [], {}, []
        for st in candidates:
            nd = st[1]
            kg = (nd['key_root'], nd['key_mode'], nd['group'], nd.get('nct_type'))
            if kg_cnt.get(kg, 0) < 12:
                next_beam.append(st)
                kg_cnt[kg] = kg_cnt.get(kg, 0) + 1
            else:
                overflow.append(st)
            if len(next_beam) >= beam_width:
                break
        if len(next_beam) < beam_width and overflow:
            next_beam.extend(overflow[:beam_width - len(next_beam)])
        history.append(next_beam)
    # 3. Выбор лучшего финала (последний шаг всегда реальный аккорд)
    best_final_cost, best_state_idx = float('inf'), 0
    for s_idx, (cost, node, p_state_idx) in enumerate(history[-1]):
        if node.get('nct_type') is not None:
            continue
        p_anchor = None
        if n >= 2 and p_state_idx != -1:
            _, p_anchor, _ = _get_anchor_and_prev_anchor(history, n - 1, p_state_idx)
        fc = cost + rules.calculate_end_cost(node, p_anchor, start_key=start_key if auto_mod else None)
        if fc < best_final_cost:
            best_final_cost, best_state_idx = fc, s_idx

    # 4. Восстановление полного пути
    full_path = []
    cur_s = best_state_idx
    for i in range(n - 1, -1, -1):
        _, node, prev_s = history[i][cur_s]
        full_path.append(dict(node))
        cur_s = prev_s
    full_path.reverse()

    # Проставляем финальную длительность (если юзер её не указывал явно)
    if full_path and not full_path[-1].get('dur_explicit'):
        full_path[-1]['dur_eighths'] = 4.0

    # 5. Академический отчёт + подпись двойной функции аккорда-посредника (напр. T53=S53)
    stats_log, total_penalty = [], 0
    real_indices = [idx for idx, nd in enumerate(full_path) if nd.get('nct_type') in (None, 'suspension')]

    for rk in range(len(real_indices) - 1):
        i1, i2 = real_indices[rk], real_indices[rk + 1]
        pv_raw, cr_raw = full_path[i1], full_path[i2]
        if pv_raw.get('nct_type') == 'suspension':
            stats_log.append(f"{i1+1}→{i2+1} ({pv_raw['display']} → {cr_raw['display']}):\n  ✅ Приготовленное задержание")
            continue

        pv = pv_raw
        cr = cr_raw['base_voicing'] if cr_raw.get('nct_type') == 'suspension' else cr_raw
        pp = None
        if rk >= 1:
            p0 = full_path[real_indices[rk - 1]]
            pp = p0['base_voicing'] if p0.get('nct_type') == 'suspension' else p0

        is_mod = (pv['key_root'] != cr['key_root'] or pv['key_mode'] != cr['key_mode'])
        mod = f" [МОДУЛЯЦИЯ → {cr['key_label']}]" if is_mod else ""
        rep, pen = rules.analyze_transition(pv, cr, pp, task_type, max_level, has_meter=has_meter)

        # Проверяем выход из промежуточного НАЗ (если был между i1 и i2)
        if i2 - i1 > 1:
            nct_pen = rules.check_nct_exit(full_path[i2 - 1], cr, task_type)
            if nct_pen >= 4000:
                rep.append("⚠️ Параллелизм на выходе из проходящей")
                pen += nct_pen

        # Подписываем двойную функцию посредника прямо на аккорде pv_raw
        if is_mod:
            mk, mname = rules.find_mediator(pv, cr['key_root'], cr['key_mode'], cr['key_fifths'], max_level)
            if mk == 'diatonic' and mname:
                pv_raw['pivot_display'] = f"{pv_raw['display']}={mname}"
            elif mk == 'enharmonic' and mname:
                pv_raw['pivot_display'] = f"{pv_raw['display']}≈{mname.split(' ')[0]}"

        if rep:
            stats_log.append(f"{i1+1}→{i2+1} ({pv_raw['display']} → {cr_raw['display']}){mod}:")
            for r in rep:
                stats_log.append(f"  {r}")
        total_penalty += pen

    tonal_plan = tonal.summarize_tonal_plan(full_path)
    return full_path, stats_log, total_penalty, tonal_plan
