# theory_core.py — генерация академически корректных 4-голосий (SATB)

import constants
import spelling

_META_CACHE = {}

def get_scale_notes(key_root, mode='maj'):
    return tuple((key_root + iv) % 12 for iv in constants.SCALE_INTERVALS[mode])

def parse_degree(degree_str, scale_notes):
    s = str(degree_str)
    if s.startswith('##'):   alt, idx = 2, int(s[2:]) - 1
    elif s.startswith('bb'): alt, idx = -2, int(s[2:]) - 1
    elif s.startswith('#'):  alt, idx = 1, int(s[1:]) - 1
    elif s.startswith('b'):  alt, idx = -1, int(s[1:]) - 1
    else:                    alt, idx = 0, int(s) - 1
    return (scale_notes[idx] + alt) % 12

def get_chord_metadata(chord_name, key_root, mode, fifths):
    ck = (chord_name, key_root, mode, fifths)
    if ck in _META_CACHE:
        return _META_CACHE[ck]

    scale_notes = get_scale_notes(key_root, mode)
    info = constants.CHORD_TABLE[chord_name]
    degrees = info['degrees']
    deg_to_pc, pc_to_spelling, tones = {}, {}, set()

    for d in degrees:
        pc = parse_degree(d, scale_notes)
        tones.add(pc)
        deg_to_pc[d] = pc
        pc_to_spelling[pc] = spelling.spell_degree(d, fifths, mode, scale_notes)

    forbid = {deg_to_pc[d] for d in info.get('forbid_double', ()) if d in deg_to_pc}
    alt_up, alt_dn = set(), set()
    for d in degrees:
        sd = str(d)
        if sd.startswith('#'):
            alt_up.add(deg_to_pc[d]); forbid.add(deg_to_pc[d])
        elif sd.startswith('b'):
            alt_dn.add(deg_to_pc[d]); forbid.add(deg_to_pc[d])

    meta = {
        'tones': frozenset(tones), 'num_tones': len(tones),
        'bass_pc': deg_to_pc[info['bass']], 'root_pc': deg_to_pc[degrees[0]],
        'third_pc': deg_to_pc[degrees[1]] if len(degrees) >= 2 else None,
        'fifth_pc': deg_to_pc[degrees[2]] if len(degrees) >= 3 else None,
        'tonic_pc': scale_notes[0],
        'seventh_pc': deg_to_pc[info['seventh']] if 'seventh' in info else None,
        'ninth_pc': deg_to_pc[info['ninth']] if 'ninth' in info else None,
        'leading_pc': deg_to_pc[info['leading']] if 'leading' in info else None,
        'soprano_must_pc': deg_to_pc[info['soprano_must_be']] if 'soprano_must_be' in info else None,
        'forbid_double_pcs': frozenset(forbid),
        'alt_up_pcs': frozenset(alt_up), 'alt_down_pcs': frozenset(alt_dn),
        'pc_to_spelling': pc_to_spelling,
    }
    _META_CACHE[ck] = meta
    return meta

def get_chord_tones(chord_name, scale_notes):
    info = constants.CHORD_TABLE[chord_name]
    tones = {parse_degree(d, scale_notes) for d in info['degrees']}
    bass = parse_degree(info['bass'], scale_notes)
    sev = parse_degree(info['seventh'], scale_notes) if 'seventh' in info else None
    return tones, bass, sev

def _check_doubling(chord_name, info, meta, pcs):
    counts = {}
    for p in pcs:
        counts[p] = counts.get(p, 0) + 1
    rule = info.get('doubling', 'root')

    if meta['num_tones'] == 4:
        return (len(counts) == 4), 0, None
    if rule == 'triple_root':
        ok = counts.get(meta['root_pc'], 0) == 3 and counts.get(meta['third_pc'], 0) == 1
        return ok, 0, (meta['root_pc'] if ok else None)
    if len(counts) != 3:
        return False, 0, None

    dbl = next((p for p, c in counts.items() if c == 2), None)
    if dbl is None or dbl in meta['forbid_double_pcs']:
        return False, 0, None

    if rule == 'bass':
        if dbl == meta['bass_pc']: return True, 0, dbl
        if chord_name in ('SII6', 'sII6_harm') and dbl == meta['root_pc']: return True, 220, dbl
        return False, 0, None
    if rule == 'double_root':
        return (dbl == meta['root_pc']), 0, dbl
    if rule == 'tonic':
        return (dbl == meta['tonic_pc']), 0, dbl
    if rule == 'bass_or_fifth':
        if dbl == meta['bass_pc']: return True, 0, dbl
        if dbl == meta['fifth_pc']: return True, 40, dbl
        return False, 0, None
    if rule == 'root_or_fifth':
        if dbl == meta['root_pc']: return True, 0, dbl
        if dbl == meta['fifth_pc']: return True, 35, dbl
        return False, 0, None
    if rule == 'root_or_third':
        if dbl == meta['root_pc']: return True, 0, dbl
        if dbl == meta['third_pc']: return True, 20, dbl
        if dbl == meta['fifth_pc']: return True, 160, dbl
        return False, 0, None
    if dbl == meta['root_pc']: return True, 0, dbl
    if dbl == meta['fifth_pc']: return True, 130, dbl
    if dbl == meta['third_pc']: return True, 320, dbl
    return False, 0, None

def _build_voicings(chord_name, fixed_note, key_root, mode, fifths, is_bass=False):
    info = constants.CHORD_TABLE[chord_name]
    if mode not in info['modes']:
        return []
    meta = get_chord_metadata(chord_name, key_root, mode, fifths)
    fixed_pc = fixed_note % 12
    if fixed_pc not in meta['tones']: return []
    if is_bass and fixed_pc != meta['bass_pc']: return []
    if (not is_bass) and meta['soprano_must_pc'] is not None and fixed_pc != meta['soprano_must_pc']: return []

    def get_notes(v, only_pc=None):
        lo, hi = constants.VOICE_RANGES_EXTENDED[v]
        if only_pc is not None:
            return [n for n in range(lo, hi + 1) if n % 12 == only_pc]
        return [n for n in range(lo, hi + 1) if n % 12 in meta['tones']]

    sopranos = get_notes('S', meta['soprano_must_pc']) if is_bass else [fixed_note]
    basses   = [fixed_note] if is_bass else get_notes('B', meta['bass_pc'])
    altos, tenors = get_notes('A'), get_notes('T')
    std = constants.VOICE_RANGES
    base_cost = info.get('base_cost', 0)
    sev_pc, nin_pc, lead_pc = meta['seventh_pc'], meta['ninth_pc'], meta['leading_pc']
    sp_map = meta['pc_to_spelling']

    variants = []
    for s in sopranos:
        s_pc = s % 12
        for a in altos:
            if not (s - 12 <= a <= s): continue
            a_pc = a % 12
            for t in tenors:
                if not (a - 12 <= t <= a): continue
                t_pc = t % 12
                for b in basses:
                    if b > t or (t - b) > 24: continue
                    b_pc = b % 12
                    pcs = (s_pc, a_pc, t_pc, b_pc)
                    ok, dbl_cost, dbl_pc = _check_doubling(chord_name, info, meta, pcs)
                    if not ok: continue

                    ninth_v, ninth_cost = None, 0
                    if nin_pc is not None:
                        pitches = (s, a, t, b)
                        ni, ti = pcs.index(nin_pc), pcs.index(meta['third_pc'])
                        if pitches[ni] - b < 13 or pitches[ni] < pitches[ti]: continue
                        ninth_v = ni
                        if ni != 0: ninth_cost = 180

                    sa, at, tb = s - a, a - t, t - b
                    if sa <= 7 and at <= 7 and (s - t) <= 11: spacing = 'close'
                    elif sa >= 5 and at >= 5 and (s - t) >= 12: spacing = 'open'
                    else: spacing = 'mixed'

                    uc = base_cost + dbl_cost + ninth_cost
                    if tb > 15: uc += (tb - 15) * 14
                    if tb > 19: uc += (tb - 19) * 28
                    if sa == 0 or at == 0: uc += 60
                    if tb == 0: uc += 45
                    if spacing == 'mixed': uc += 35
                    if (not is_bass) and b < 45:
                        uc += (45 - b) * 14

                    for vn, pv in (('S', s), ('A', a), ('T', t), ('B', b)):
                        if (vn == 'S' and not is_bass) or (vn == 'B' and is_bass): continue
                        lo, hi = std[vn]
                        if pv < lo: uc += (lo - pv) * 60
                        elif pv > hi: uc += (pv - hi) * 60

                    sev_v = lead_v = None
                    au, ad = [], []
                    for iv, ppc in enumerate(pcs):
                        if sev_pc is not None and ppc == sev_pc: sev_v = iv
                        if lead_pc is not None and ppc == lead_pc: lead_v = iv
                        if ppc in meta['alt_up_pcs']: au.append(iv)
                        if ppc in meta['alt_down_pcs']: ad.append(iv)

                    variants.append({
                        'S': s, 'A': a, 'T': t, 'B': b, 'pitches': (s, a, t, b), 'pcs': pcs,
                        'spellings': (sp_map[s_pc], sp_map[a_pc], sp_map[t_pc], sp_map[b_pc]),
                        'chord_name': chord_name, 'display': info['display'], 'func': info['func'],
                        'group': info['group'], 'target': info.get('target'), 'doubled_pc': dbl_pc,
                        'spacing': spacing, 'seventh_voice': sev_v, 'ninth_voice': ninth_v,
                        'leading_voice': lead_v, 'alt_up_voices': tuple(au), 'alt_down_voices': tuple(ad),
                        'unary_cost': uc, 'tones': meta['tones'],
                    })

    if is_bass and len(variants) > 30:
        by_s = {}
        for v in variants: by_s.setdefault(v['S'], []).append(v)
        out = []
        for lst in by_s.values():
            lst.sort(key=lambda x: x['unary_cost'])
            out.extend(lst[:3])
        return out
    if (not is_bass) and len(variants) > 26:
        by_b = {}
        for v in variants: by_b.setdefault((v['B'], v['spacing']), []).append(v)
        out = []
        for lst in by_b.values():
            lst.sort(key=lambda x: x['unary_cost'])
            out.extend(lst[:2])
        return out
    return variants

def generate_voicings(chord_name, midi, key_root, mode, fifths):
    return _build_voicings(chord_name, midi, key_root, mode, fifths, is_bass=False)

def generate_voicings_for_bass(chord_name, midi, key_root, mode, fifths):
    return _build_voicings(chord_name, midi, key_root, mode, fifths, is_bass=True)
