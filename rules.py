# rules.py — правила классического голосоведения, автомодуляций и неаккордовых звуков (1–4 курс)

import constants
import theory_core
import tonal

VOICE_NAMES = ('S', 'A', 'T', 'B')
_MED_CACHE = {}

def _is_dim7(tones):
    if len(tones) != 4: return False
    s = sorted(tones)
    return (s[1]-s[0] == 3) and (s[2]-s[1] == 3) and (s[3]-s[2] == 3)

def _is_dom7(tones):
    if len(tones) != 4: return False
    return any({(r+4)%12, (r+7)%12, (r+10)%12}.issubset(tones) for r in tones)

def find_mediator(prev_node, new_root, new_mode, new_fifths, max_level=3):
    prev_tones, prev_bass = prev_node['tones'], prev_node['pcs'][3]
    ck = (prev_tones, prev_bass, new_root, new_mode, new_fifths, max_level)
    if ck in _MED_CACHE: return _MED_CACHE[ck]

    best, best_cost = None, 10**9
    for name, info in constants.CHORD_TABLE.items():
        if new_mode not in info['modes'] or info['level'] > max_level: continue
        if name in ('K64', 'T64', 'D64', 'T53_inc', 'D7_inc'): continue
        meta = theory_core.get_chord_metadata(name, new_root, new_mode, new_fifths)
        if meta['tones'] == prev_tones and meta['bass_pc'] == prev_bass:
            bc = info.get('base_cost', 0)
            if bc < best_cost: best_cost, best = bc, info['display']
    if best:
        res = ('diatonic', best)
        _MED_CACHE[ck] = res
        return res

    if max_level >= 3:
        if _is_dim7(prev_tones):
            for name, info in constants.CHORD_TABLE.items():
                if new_mode not in info['modes'] or info['level'] > max_level or 'VII' not in name: continue
                if theory_core.get_chord_metadata(name, new_root, new_mode, new_fifths)['tones'] == prev_tones:
                    res = ('enharmonic', f"{info['display']} (энгарм. ум.7)")
                    _MED_CACHE[ck] = res
                    return res
        if _is_dom7(prev_tones):
            for name, info in constants.CHORD_TABLE.items():
                if new_mode not in info['modes'] or info['level'] > max_level: continue
                if not (name.startswith('Ger+6') or name in ('D7', 'D65', 'D43', 'D2')): continue
                if theory_core.get_chord_metadata(name, new_root, new_mode, new_fifths)['tones'] == prev_tones:
                    res = ('enharmonic', f"{info['display']} (энгарм. D7↔Ger+6)")
                    _MED_CACHE[ck] = res
                    return res

    res = (None, None)
    _MED_CACHE[ck] = res
    return res

def _is_aug2(p1, p2, root):
    if abs(p2 - p1) != 3: return False
    b6, d7 = (root + 8) % 12, (root + 11) % 12
    return {p1 % 12, p2 % 12} == {b6, d7}

def _cross_relation(prev_node, curr_node):
    psp, csp = prev_node['spellings'], curr_node['spellings']
    for i in range(4):
        l1, a1 = psp[i]
        for j in range(4):
            if i == j: continue
            l2, a2 = csp[j]
            if l1 == l2 and a1 != a2:
                if (csp[i][0] == l1 and csp[i][1] == a2) or (psp[j][0] == l1 and psp[j][1] == a1):
                    continue
                return True, i, j
    return False, -1, -1

def calculate_start_cost(node):
    c, name, func = node['unary_cost'], node['chord_name'], node['func']
    if name == 'T53': c -= 450
    elif name == 'T6': c += 120
    elif (not node.get('is_strong', True)) and func == 'D' and name in ('D53', 'D6', 'D7', 'D65'): c -= 100
    elif name == 'TSVI53': c += 900
    elif name in ('K64', 'T64', 'D64', 'S64', 'T53_inc'): c += 5000
    else: c += 1800
    return c

ROOT_DOMINANTS = {'D53', 'D7', 'D7_inc', 'D9', 'D9_harm', 'D53_6', 'D7_6', 'D7b5', 'D7#5_maj'}

def calculate_end_cost(node, prev_node=None, start_key=None):
    name, func = node['chord_name'], node['func']
    if name == 'T53':
        c = -850 if node['pcs'][0] == node['key_root'] % 12 else -600
    elif name == 'T53_inc':
        c = -650 if node['pcs'][0] == node['key_root'] % 12 else -450
    elif name == 'T6': c = 1600
    elif func == 'T': c = 2400
    elif name == 'D53': c = 2800
    else: c = 6000
    if prev_node is not None and name in ('T53', 'T53_inc'):
        pn = prev_node['chord_name']
        if pn in ROOT_DOMINANTS: c -= 540
        elif prev_node['func'] == 'D': c += 380  # финальный каданс должен идти через основную D, а не D65/D43
        elif prev_node['func'] == 'S': c -= 120
    if start_key is not None and (node['key_root'], node['key_mode']) == start_key:
        c -= 120
    return c

def check_nct_exit(nct_node, curr_node, task_type='melody'):
    """Проверка голосоведения на выходе из неаккордового звука (параллельные 5/8 и перекрещивание)."""
    pen = 0
    fv = 3 if task_type == 'bass' else 0
    np_ = nct_node['pitches']
    cp = curr_node['pitches']
    mv = cp[fv] - np_[fv]

    # Защита от перекрещивания на самом выходе
    if (cp[1] > np_[0] or cp[2] > np_[1] or cp[3] > np_[2] or
        cp[0] < np_[1] or cp[1] < np_[2] or cp[2] < np_[3]):
        pen += 3000

    for j in range(4):
        if j == fv: continue
        mj = cp[j] - np_[j]
        if mv == 0 and mj == 0: continue
        ip = (np_[fv] - np_[j]) % 12
        ic = (cp[fv] - cp[j]) % 12
        if ip == ic and ic in (0, 7):
            if mv * mj > 0:
                pen += 9500
            elif mv * mj < 0:
                pen += 4200

    if nct_node.get('nct_type') == 'anticipation':
        same_h = (nct_node['key_root'] == curr_node['key_root'] and
                  nct_node['key_mode'] == curr_node['key_mode'] and
                  nct_node['group'] == curr_node['group'])
        if same_h:
            pen += 2200
    return pen

def calculate_cost(prev_node, curr_node, prev_prev_node=None, task_type='melody', max_level=3, is_last_step=False, auto_mod=False, has_meter=True, steps_to_end=99, step_idx=1, total_steps=16, near_caesura=False, prev_nct_type=None, rhythm='smooth'):
    cost = curr_node['unary_cost']
    prev, curr = prev_node['pitches'], curr_node['pitches']
    prev_pcs, curr_pcs = prev_node['pcs'], curr_node['pcs']
    pn, cn = prev_node['chord_name'], curr_node['chord_name']
    pf, cf = prev_node['func'], curr_node['func']
    pg, cg = prev_node['group'], curr_node['group']

    m0, m1, m2, m3 = curr[0]-prev[0], curr[1]-prev[1], curr[2]-prev[2], curr[3]-prev[3]
    moves = (m0, m1, m2, m3)
    same_key = (prev_node['key_root'] == curr_node['key_root'] and prev_node['key_mode'] == curr_node['key_mode'])
    same_harmony = same_key and (pg == cg) and (pf != 'SEC_D' or ('VII' in pn) == ('VII' in cn))
    same_bar = (prev_node.get('bar_idx') == curr_node.get('bar_idx'))
    # 1. Параллелизмы, антипараллелизмы, ум.5->ч.5, скрытые 5/8
    for i in range(4):
        mi, pi, ci = moves[i], prev[i], curr[i]
        for j in range(i + 1, 4):
            mj = moves[j]
            if mi == 0 and mj == 0: continue
            ip, ic = (pi - prev[j]) % 12, (ci - curr[j]) % 12
            if ip == ic and ic in (0, 7):
                if mi * mj > 0:
                    cost += 12000
                elif mi * mj < 0:
                    if is_last_step and i == 0 and j == 3 and ic == 0 and pf == 'D' and cf == 'T':
                        cost += 400
                    else:
                        cost += 5500 if ic == 0 else 6500
            elif ip == 6 and ic == 7 and mi * mj > 0:
                cost += 3500 if j == 3 else 700

    if m0 * m3 > 0 and (curr[0] - curr[3]) % 12 in (0, 7):
        cost += 3500 if abs(m0) > 2 else 25

    # 2. Прямое движение всех 4 голосов и противоход крайних
    if (m0 > 0 and m1 > 0 and m2 > 0 and m3 > 0) or (m0 < 0 and m1 < 0 and m2 < 0 and m3 < 0):
        cost += 8000
    if m0 * m3 < 0:
        cost -= 35

    # 3. Перекрещивание в обе стороны
    if (curr[1] > prev[0] or curr[2] > prev[1] or curr[3] > prev[2] or
        curr[0] < prev[1] or curr[1] < prev[2] or curr[2] < prev[3]):
        cost += 4500

    # 4. Мелодические интервалы и плавность
    k_root = curr_node['key_root']
    for vi in range(4):
        leap = abs(moves[vi])
        if (vi == 0 and task_type == 'melody') or (vi == 3 and task_type == 'bass'):
            continue
        if leap == 3 and _is_aug2(prev[vi], curr[vi], k_root): cost += 5000
        if leap == 6: cost += 3200 if vi in (1, 2) else 2200
        if leap in (10, 11): cost += 4000
        elif leap > 12: cost += 5000

        if vi in (1, 2):
            if leap == 0: cost -= 15
            elif leap <= 2: pass
            elif same_harmony and (same_bar or not has_meter) and m3 == 0:
                # Перемещение одного аккорда при стоящем басе допускает терции/кварты в средних голосах
                if leap <= 4: pass
                elif leap <= 5: cost += 25
                elif leap <= 7: cost += 180
                else: cost += 900 + (leap - 7) * 250
            elif leap <= 4: cost += 40
            elif leap <= 5: cost += 150
            elif leap <= 7: cost += 450
            else: cost += 1200 + (leap - 7) * 300
        elif vi == 3:
            if leap in (0, 1, 2, 3, 4, 5, 7, 12):
                if leap == 0 and pn != cn and cn not in ('S64','s64_harm','T64','D53','D7','D7_inc','D9'):
                    cost += 40
                elif leap == 12:
                    cost += 95
            elif leap in (8, 9): cost += 220
            else: cost += 500
        else:
            if leap <= 2: cost -= 15
            elif leap <= 5: cost += 35
            elif leap <= 7: cost += 180
            else: cost += 450 + (leap - 7) * 150

    # 5. Перечение
    if same_key and _cross_relation(prev_node, curr_node)[0]:
        cost += 3000

    # Определяем посредника заранее при смене тональности (нужно и для энгармонической септимы)
    mk = None
    if not same_key:
        mk, _ = find_mediator(prev_node, curr_node['key_root'], curr_node['key_mode'], curr_node['key_fifths'], max_level)

    # 6. Разрешение тяготений
    if not same_harmony:
        sv = prev_node['seventh_voice']
        if sv is not None:
            dd = prev[sv] - curr[sv]
            if dd in (1, 2): cost -= 40
            elif dd == 0 and (curr_node['seventh_voice'] == sv or cn in ('K64', 'D64', 'S64')): pass
            elif pn == 'D43' and cn == 'T6' and dd in (-1, -2): pass
            elif (not same_key) and mk == 'enharmonic' and dd in (-1, 0, 1, 2): pass
            else: cost += 6000

        nv = prev_node['ninth_voice']
        if nv is not None:
            if prev[nv] - curr[nv] in (1, 2): cost -= 30
            else: cost += 5000

        lv = prev_node['leading_voice']
        if lv is not None and same_key:
            du = curr[lv] - prev[lv]
            if du == 1: cost -= 35
            elif lv in (1, 2) and du in (-3, -4) and cn in ('T53', 'S53', 'TSVI53', 'SII53'): cost += 60
            elif du == 0 and cf in ('D', 'DD', 'SEC_D'): cost += 25
            elif du == -1 and ((pf == 'DD' and cg == 'D7') or (pf == 'SEC_D' and cf in ('D', 'DD', 'SEC_D'))): cost += 35
            elif pf == 'D' and cn == 'K64': pass
            else: cost += 4500 if lv in (0, 3) else 2400

        if same_key:
            for av in prev_node['alt_up_voices']:
                if av == lv: continue
                du = curr[av] - prev[av]
                if not (du in (0, 1, 2) or (du == -1 and cf in ('D', 'DD', 'SEC_D', 'K'))):
                    cost += 2800

            for av in prev_node['alt_down_voices']:
                if av == sv or av == nv: continue
                dd = prev[av] - curr[av]
                if dd in (0, 1, 2): pass
                elif pg == 'N' and cf in ('D', 'K') and dd in (2, 3): cost -= 30
                else: cost += 2800

    # 6б. Разрешение доминанты с секстой D(6) / D7(6): секста (S) идёт на терцию вниз в T или на секунду вниз в D
    if same_key and pn in ('D53_6', 'D7_6'):
        ds = curr[0] - prev[0]
        ok_d6 = (
            (cf == 'T' and ds in (-3, -4))
            or (cf == 'D' and ds in (-1, -2))
            or (cn in ('D53_6', 'D7_6') and ds == 0)
        )
        if not ok_d6:
            cost += 5500

    c_str, p_str = curr_node.get('is_strong', False), prev_node.get('is_strong', False)
    # 6в. Септима в басу (секундаккорд): нельзя скакать в басу и ставить неприготовленно на сильную долю
    if curr_node['seventh_voice'] == 3 and not same_harmony:
        if abs(m3) > 2:
            cost += 2800
        elif has_meter and c_str and m3 != 0:
            cost += 1200
        elif m3 in (0, -1, -2):
            cost -= 25

    # 7. Гармонический ритм, перемещения внутри такта и защита от «залипания»
    smooth = (rhythm == 'smooth')
    pp_same_key = (
        prev_prev_node is not None and same_key
        and prev_prev_node['key_root'] == prev_node['key_root']
        and prev_prev_node['key_mode'] == prev_node['key_mode']
    )
    if same_harmony:
        if has_meter and c_str and not p_str:
            cost += 4800
        elif prev != curr:
            base_c = constants.CHORD_TABLE[cn].get('base_cost', 0)
            if same_bar and has_meter:
                # Перемещение одного аккорда/функции внутри такта не платит повторный штраф редкого аккорда
                cost -= min(base_c, 95) + (35 if smooth else 15)
            elif pp_same_key and prev_prev_node['group'] == pg:
                cost += 140
            else:
                cost -= min(base_c, 85 if smooth else 55) + (25 if smooth else 10)
        else:
            if prev_nct_type in ('neighbor', 'passing') and (same_bar or not has_meter):
                # Возврат после проходящего/вспомогательного — не платит второй base_cost, но без чит-бонуса
                base_c = constants.CHORD_TABLE[cn].get('base_cost', 0)
                cost -= min(base_c, 70) + (20 if smooth else 10)
            else:
                cost += 180
    else:
        if (smooth and has_meter and same_bar and not c_str and same_key
                and prev_nct_type is None and steps_to_end > 2
                and pn not in ('K64', 'T64', 'D64', 'S64', 's64_harm')
                and cn not in ('T64', 'D64', 'S64', 's64_harm')
                and pf not in ('DD', 'SEC_D')
                and not curr_node.get('is_caesura')):
            cost += 35
        if pp_same_key and prev_prev_node['func'] == pf == cf and cf in ('T', 'D'):
            cost += 45 if (cf == 'D' and steps_to_end <= 2) else 140
    # 8. Функциональный синтаксис, кадансовый K64, DD, отклонения и модуляции
    is_final_cadence = (1 <= steps_to_end <= 4)
    pos_ratio = step_idx / max(total_steps - 1, 1)
    is_mid_cadence = near_caesura or (total_steps >= 12 and c_str and 0.38 <= pos_ratio <= 0.56)
    in_cadence_zone = is_final_cadence or is_mid_cadence
    too_early_for_k64 = (step_idx < 3) or (total_steps >= 8 and step_idx < total_steps // 3 and not near_caesura)

    # K64 проверяем вне same_key, чтобы не пролезал на слабую долю при смене тональности
    if cn == 'K64':
        if has_meter and not c_str:
            cost += 5500
        elif not has_meter and not is_final_cadence and not near_caesura:
            cost += 420
        if too_early_for_k64:
            cost += 1800
        elif not in_cadence_zone:
            cost += 380
        if same_key:
            if pf in ('S', 'DD'):
                cost -= 110 if in_cadence_zone else 25
            elif pf == 'T':
                cost += 55
            elif pf in ('D', 'K', 'SEC_D'):
                cost += 5500
        else:
            cost += 450

    if pn == 'K64':
        if same_key and cf == 'D':
            if cg in ('DVII', 'DVII7'):
                cost += 1800
            elif cn in ROOT_DOMINANTS and curr_pcs[3] == prev_pcs[3]:
                cost -= 95
            elif curr_pcs[3] == prev_pcs[3]:
                cost -= 25
            else:
                cost += 160
        else:
            cost += 7500

    if same_key:
        if pf == 'D' and cf == 'S':
            cost += (-80 if (pg == 'd_nat' and cn in ('S6', 'S53')) else 4500)

        if cf == 'DD' and not same_harmony:
            fv = 3 if task_type == 'bass' else 0
            fv_is_alt = (fv in curr_node['alt_up_voices']) or (fv in curr_node['alt_down_voices'])
            if not fv_is_alt and not in_cadence_zone:
                cost += 110

        if pf == 'DD':
            if cf == 'K': cost -= 75
            elif cn in ROOT_DOMINANTS: cost -= 80
            elif cg in ('DVII', 'DVII7'): cost += 1200
            elif cf == 'D': cost -= 20
            elif cf == 'DD': cost -= 15
            elif cf == 'SEC_D' and max_level >= 3: cost += 650
            else: cost += 6500

        if pf == 'SEC_D':
            tgt = prev_node.get('target')
            if cn in constants.TARGET_CHORD_GROUPS.get(tgt, ()):
                cost -= 115 if c_str else 95
            elif cf == 'SEC_D' and curr_node.get('target') == tgt:
                if c_str or ('VII' in pn) != ('VII' in cn):
                    cost += 260
            elif cn in constants.DECEPTIVE_TARGET_GROUPS.get(tgt, ()): cost += 280
            elif cf in ('DD', 'D', 'SEC_D') and max_level >= 3 and curr_node['seventh_voice'] is not None: cost += 360
            else: cost += 6800

        if (cf == 'SEC_D' and pp_same_key and not (same_bar and same_harmony)
                and prev_prev_node.get('func') == 'SEC_D' and prev_prev_node.get('target') == curr_node.get('target')):
            cost += 180
        if cn == 'T53_inc' and pn not in ('D7', 'D7_6', 'D7b5', 'D7#5_maj'): cost += 4200
        if pn == 'D7_inc' and cn not in ('T53', 'TSVI53', 'D7', 'D65', 'D43', 'D2'): cost += 1800

        if pf == 'D' and cn == 'TSVI53':
            cost += (-90 if curr_node['doubled_pc'] == k_root % 12 else 2800)

        if pn == 'D2' and cf == 'T' and cn != 'T6': cost += 3500
        if pn == 'D65' and cf == 'T' and cn not in ('T53', 'T53_inc'): cost += 2500
        if pn == 'DVII43' and cf == 'T' and cn != 'T6': cost += 2400
        if pn == 'DVII7' and cf == 'T' and cn != 'T53': cost += 2000
        if pn == 'DVII65' and cf == 'T' and cn not in ('T6', 'T53'): cost += 1800

        # Проходящие и вспомогательные 6/4
        bs = abs(m3)
        if cn in ('D64', 'T64', 'S64', 's64_harm'):
            if c_str: cost += 4800
            if cn == 'D64' and (pn not in ('T53', 'T6') or bs not in (1, 2)): cost += 4200
            elif cn == 'T64':
                ok_p = pn in ('S53', 'S6', 's53_harm', 's6_harm') and bs in (1, 2)
                ok_a = pn in ('D53', 'D7') and bs == 0
                if not (ok_p or ok_a): cost += 4200
            elif cn in ('S64', 's64_harm') and (pn != 'T53' or bs != 0): cost += 4200

        if pn == 'D64':
            ok_e = cn in ('T53', 'T6') and bs in (1, 2)
            if ok_e and prev_prev_node is not None:
                cost += (-140 if (prev[3] - prev_prev_node['pitches'][3]) * m3 > 0 else 2200)
            elif not ok_e: cost += 4500
        elif pn == 'T64':
            pp_n = prev_prev_node['chord_name'] if prev_prev_node is not None else None
            pp_b = prev_prev_node['pitches'][3] if prev_prev_node is not None else None
            ok_p = (
                cn in ('S53', 'S6', 's53_harm', 's6_harm') and bs in (1, 2)
                and pp_n in ('S53', 'S6', 's53_harm', 's6_harm')
            )
            ok_a = (
                cn in ('D53', 'D7', 'D7_inc') and bs == 0
                and pp_n in ('D53', 'D7', 'D7_inc') and pp_b == prev[3]
            )
            if ok_p:
                cost += (-130 if (prev[3] - pp_b) * m3 > 0 else 2200)
            elif ok_a:
                cost -= 115
            else:
                cost += 4500
        elif pn in ('S64', 's64_harm'):
            pp_ok = (prev_prev_node is None) or (prev_prev_node['chord_name'] == 'T53' and prev_prev_node['pitches'][3] == prev[3])
            cost += (-125 if (cn == 'T53' and m3 == 0 and pp_ok) else 4200)
        if pf == 'T' and cf == 'S': cost -= 55
        elif pg == 'T' and cg == 'VI': cost -= 35
        elif pg == 'VI' and cf == 'S': cost -= 65
        elif pf == 'S' and cf in ('D', 'K', 'DD'): cost -= 70
        elif pf == 'D' and cf == 'T': cost -= 65
    else:
        # Смена тональности
        if auto_mod and not curr_node.get('manual_key_change'):
            if prev_prev_node is not None:
                pp_key = (prev_prev_node['key_root'], prev_prev_node['key_mode'])
                p_key = (prev_node['key_root'], prev_node['key_mode'])
                c_key = (curr_node['key_root'], curr_node['key_mode'])
                if pp_key == c_key:
                    cost += 4500
                elif pp_key != p_key:
                    cost += 3500

            dist = tonal.key_distance(prev_node['key_fifths'], prev_node['key_mode'],
                                      curr_node['key_fifths'], curr_node['key_mode'])
            base_switch = 720 if dist <= 1 else (980 if dist == 2 else 1220)
            if mk == 'diatonic':
                cost += base_switch - 170 - (60 if cf in ('D', 'DD', 'S') else 0)
            elif mk == 'enharmonic':
                cost += base_switch - 290
            elif max_level >= 3 and (abs(m0) == 1 or abs(m1) == 1 or abs(m2) == 1 or abs(m3) == 1):
                cost += base_switch + 1000
            else:
                cost += 2800
        else:
            if mk == 'diatonic':
                cost -= 250 + (150 if cf in ('D', 'DD', 'S') else 0)
            elif mk == 'enharmonic':
                cost -= 150
            elif max_level >= 3 and (abs(m0) == 1 or abs(m1) == 1 or abs(m2) == 1 or abs(m3) == 1):
                cost += 1200
            else:
                cost += 2600
    # 9. Цезура (половинный каданс)
    if curr_node.get('is_caesura'):
        if cn == 'D53': cost -= 450 + (250 if pn == 'K64' else 0)
        elif cn == 'T53': cost -= 200
        elif cf in ('K', 'DD', 'SEC_D') or curr_node['seventh_voice'] is not None: cost += 2500

    # 10. Единство расположения и триграммы
    if prev_node['spacing'] != curr_node['spacing'] and abs(m0) <= 2 and not same_harmony:
        cost += 55
    if prev_prev_node is not None:
        pp = prev_prev_node['pitches']
        if task_type == 'bass' and pp[0] == prev[0] == curr[0]: cost += 320
        if task_type == 'melody' and pp[3] == prev[3] == curr[3] and cn not in ('D53','D7','D7_inc','T53'): cost += 180
        fv = 0 if task_type == 'bass' else 3
        pm1, pm2 = prev[fv] - pp[fv], moves[fv]
        if abs(pm1) >= 6 and pm1 * pm2 > 0 and abs(pm2) >= 4: cost += 450

    return cost

def analyze_transition(prev_node, curr_node, prev_prev_node=None, task_type='melody', max_level=3, has_meter=True):
    report, penalty = [], 0
    prev, curr = prev_node['pitches'], curr_node['pitches']
    moves = [curr[i] - prev[i] for i in range(4)]
    pn, cn = prev_node['chord_name'], curr_node['chord_name']
    pd, cd = prev_node['display'], curr_node['display']
    pf, cf = prev_node['func'], curr_node['func']
    same_key = (prev_node['key_root'] == curr_node['key_root'] and prev_node['key_mode'] == curr_node['key_mode'])
    same_harmony = same_key and (prev_node['group'] == curr_node['group']) and (pf != 'SEC_D' or ('VII' in pn) == ('VII' in cn))

    for i in range(4):
        for j in range(i + 1, 4):
            if moves[i] == 0 and moves[j] == 0: continue
            ip, ic = (prev[i] - prev[j]) % 12, (curr[i] - curr[j]) % 12
            if ip == ic and ic in (0, 7):
                lbl = 'октавы' if ic == 0 else 'квинты'
                if moves[i] * moves[j] > 0:
                    report.append(f"❌ Параллельные {lbl} ({VOICE_NAMES[i]}-{VOICE_NAMES[j]})")
                    penalty += 12000
                elif moves[i] * moves[j] < 0:
                    report.append(f"⚠️ Антипараллельные {lbl} ({VOICE_NAMES[i]}-{VOICE_NAMES[j]})")
                    penalty += 5500

    if all(m > 0 for m in moves) or all(m < 0 for m in moves):
        report.append("❌ Прямое движение всех 4 голосов"); penalty += 8000

    if (curr[1] > prev[0] or curr[2] > prev[1] or curr[3] > prev[2] or
        curr[0] < prev[1] or curr[1] < prev[2] or curr[2] < prev[3]):
        report.append("❌ Перекрещивание голосов"); penalty += 4500

    if moves[0] * moves[3] > 0 and (curr[0] - curr[3]) % 12 in (0, 7) and abs(moves[0]) > 2:
        report.append("⚠️ Скрытая октава/квинта (S-B)"); penalty += 3500

    if same_key:
        has_cr, i1, i2 = _cross_relation(prev_node, curr_node)
        if has_cr:
            report.append(f"⚠️ Перечение ({VOICE_NAMES[i1]}-{VOICE_NAMES[i2]})"); penalty += 3000

    for vi in range(4):
        if (vi == 0 and task_type == 'melody') or (vi == 3 and task_type == 'bass'): continue
        if abs(moves[vi]) == 3 and _is_aug2(prev[vi], curr[vi], curr_node['key_root']):
            report.append(f"❌ Ход на ув.2 ({VOICE_NAMES[vi]})"); penalty += 5000

    mk = None
    if not same_key:
        mk, mname = find_mediator(prev_node, curr_node['key_root'], curr_node['key_mode'], curr_node['key_fifths'], max_level)

    if not same_harmony:
        sv = prev_node['seventh_voice']
        if sv is not None:
            dd = prev[sv] - curr[sv]
            ok_7 = (
                (dd in (1, 2))
                or (dd == 0 and (curr_node['seventh_voice'] == sv or cn in ('K64','D64','S64')))
                or (pn == 'D43' and cn == 'T6' and dd in (-1, -2))
                or ((not same_key) and mk == 'enharmonic' and dd in (-1, 0, 1, 2))
            )
            if not ok_7:
                report.append(f"❌ Неразрешённая септима ({VOICE_NAMES[sv]})"); penalty += 6000
        nv = prev_node['ninth_voice']
        if nv is not None and (prev[nv] - curr[nv]) not in (1, 2):
            report.append(f"❌ Неразрешённая нона ({VOICE_NAMES[nv]})"); penalty += 5000

    if same_key and pn in ('D53_6', 'D7_6'):
        ds = curr[0] - prev[0]
        if not ((cf == 'T' and ds in (-3, -4)) or (cf == 'D' and ds in (-1, -2)) or (cn in ('D53_6', 'D7_6') and ds == 0)):
            report.append("❌ Неверное разрешение сексты в D(6)"); penalty += 5500

    if has_meter and same_harmony and curr_node.get('is_strong') and not prev_node.get('is_strong'):
        report.append("⚠️ Гармоническая синкопа через такт"); penalty += 4800

    if has_meter and cn == 'K64' and not curr_node.get('is_strong'):
        report.append("❌ K64 на слабой доле"); penalty += 5500
    if pn == 'K64' and (not same_key or cf != 'D'):
        report.append("❌ K64 не разрешён в D"); penalty += 7500

    if same_key:
        if pf == 'D' and cf == 'S' and prev_node['group'] != 'd_nat':
            report.append("❌ Запрещённый оборот D → S"); penalty += 4500
        if pf == 'SEC_D' and cn in constants.TARGET_CHORD_GROUPS.get(prev_node.get('target'), ()):
            report.append(f"✅ Отклонение {pd} → {cd}")
        elif pf == 'DD' and cf in ('K', 'D') and curr_node['group'] not in ('DVII', 'DVII7'):
            report.append(f"✅ Двойная доминанта {pd} → {cd}")
        elif pf == 'D' and cn == 'TSVI53':
            report.append("✅ Прерванный оборот")
        elif pn == 'D64' and cn in ('T53', 'T6') and abs(moves[3]) in (1, 2):
            report.append("✅ Проходящий D64")
        elif pn == 'T64' and cn in ('S53', 'S6', 's53_harm', 's6_harm') and abs(moves[3]) in (1, 2):
            if prev_prev_node is None or prev_prev_node['chord_name'] in ('S53', 'S6', 's53_harm', 's6_harm'):
                report.append("✅ Проходящий T64")
        elif pn == 'T64' and cn in ('D53', 'D7', 'D7_inc') and moves[3] == 0:
            if prev_prev_node is None or (prev_prev_node['chord_name'] in ('D53', 'D7', 'D7_inc') and prev[3] == prev_prev_node['pitches'][3]):
                report.append("✅ Вспомогательный T64")
    else:
        if mk == 'diatonic':
            report.append(f"✅ Посредник: {pd} = {mname}")
        elif mk == 'enharmonic':
            report.append(f"🎓 Энгарм. посредник: {pd} = {mname}")
        else:
            report.append("⚠️ Модуляция без посредника"); penalty += 2600
    return report, penalty
