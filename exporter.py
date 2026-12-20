# exporter.py — генерация MIDI (.mid) и MusicXML (.musicxml) с поддержкой длительностей и посредников

import struct
from xml.sax.saxutils import escape as xml_esc
import spelling

def _vlq(val):
    buf = [val & 0x7F]
    val >>= 7
    while val:
        buf.append((val & 0x7F) | 0x80)
        val >>= 7
    buf.reverse()
    return bytes(buf)

def _track_chunk(events):
    data = bytearray()
    last_t = 0
    for t, msg in events:
        data.extend(_vlq(max(0, t - last_t)))
        data.extend(msg)
        last_t = t
    data.extend(b'\x00\xFF\x2F\x00')
    return b'MTrk' + struct.pack('>I', len(data)) + bytes(data)

def _item_dur_eighths(item, is_last):
    if 'dur_eighths' in item and item['dur_eighths']:
        return float(item['dur_eighths'])
    if is_last:
        return 4.0
    return 1.0 if item.get('is_passing') else 2.0

def _is_tied_from_prev(prev_item, curr_item, vname):
    """Определяет, должен ли голос тянуться лигой без повторного удара (НАЗ, орнаменты, задержания и выдержанные голоса внутри такта)."""
    if prev_item is None or curr_item is None or int(curr_item[vname]) != int(prev_item[vname]):
        return False
    c_nct = curr_item.get('nct_type')
    p_nct = prev_item.get('nct_type')
    if curr_item.get('is_passing') or c_nct in ('passing', 'neighbor', 'anticipation', 'explicit', 'ornament', 'suspension'):
        return True
    if p_nct == 'suspension':
        return True
    same_bar_harmony = (
        not curr_item.get('is_bar_start')
        and prev_item.get('bar_idx') == curr_item.get('bar_idx')
        and prev_item.get('key_root') == curr_item.get('key_root')
        and prev_item.get('key_mode') == curr_item.get('key_mode')
        and prev_item.get('group') == curr_item.get('group')
    )
    if same_bar_harmony:
        # После вспомогательного/проходящего выдержанные голоса тянутся без повторного удара
        if p_nct in ('passing', 'neighbor', 'explicit'):
            return True
        # На перемещении того же аккорда внутри такта неподвижный бас/средние голоса тянутся, но мелодия при повторе не склеивается
        if prev_item.get('chord_name') == curr_item.get('chord_name') and curr_item.get('pitches') != prev_item.get('pitches'):
            if vname != 'S' or int(curr_item['B']) != int(prev_item['B']):
                return True
    return False

def build_midi_bytes(result_path, bpm=120):
    tpq = 480
    tempo = int(60_000_000 / bpm)
    meta_events = [(0, b'\xFF\x51\x03' + tempo.to_bytes(3, 'big'))]
    tracks = [_track_chunk(meta_events)]

    velocities = (92, 76, 76, 86)
    for vi, vname in enumerate(('S', 'A', 'T', 'B')):
        ev = [(0, bytes([0xC0 + vi, 0]))]
        segs = []
        t = 0
        for idx, item in enumerate(result_path):
            d8 = _item_dur_eighths(item, idx == len(result_path) - 1)
            dur = max(60, int(round(tpq * (d8 / 2.0))))
            pitch = max(0, min(127, int(item[vname])))
            prev_item = result_path[idx - 1] if idx > 0 else None
            if segs and _is_tied_from_prev(prev_item, item, vname):
                segs[-1][1] += dur
            else:
                segs.append([t, t + dur, pitch])
            t += dur

        for start_t, end_t, pitch in segs:
            ev.append((start_t, bytes([0x90 + vi, pitch, velocities[vi]])))
            ev.append((max(start_t + 20, end_t - 10), bytes([0x80 + vi, pitch, 0])))
        tracks.append(_track_chunk(ev))

    header = b'MThd' + struct.pack('>IHHH', 6, 1, len(tracks), tpq)
    return header + b''.join(tracks)

def _xml_dur_type(d8):
    # divisions = 4 (16th=1, 8th=2, 8th.=3, quarter=4, quarter.=6, half=8, half.=12, whole=16)
    divs = max(1, int(round(d8 * 2)))
    table = {
        1: ('16th', False),
        2: ('eighth', False),
        3: ('eighth', True),
        4: ('quarter', False),
        6: ('quarter', True),
        8: ('half', False),
        12: ('half', True),
        16: ('whole', False),
    }
    if divs in table:
        nt, dot = table[divs]
        return divs, nt, dot
    if divs < 2: return 1, '16th', False
    if divs < 4: return 2, 'eighth', False
    if divs < 8: return 4, 'quarter', False
    if divs < 16: return 8, 'half', False
    return 16, 'whole', False

def _note_xml(midi, sp_pair, voice, staff, stem, dur=4, ntype='quarter', dot=False, label=None, tie_start=False, tie_stop=False):
    li, acc = sp_pair
    step = spelling.XML_LETTERS[li]
    octave = ((midi - acc) // 12) - 1
    parts = []
    if label:
        parts.append(f'<direction placement="below"><direction-type><words font-size="10">{xml_esc(label)}</words></direction-type></direction>')
    parts.append('<note>')
    parts.append(f'<pitch><step>{step}</step>')
    if acc != 0:
        parts.append(f'<alter>{acc}</alter>')
    parts.append(f'<octave>{octave}</octave></pitch>')
    parts.append(f'<duration>{dur}</duration>')
    if tie_stop:
        parts.append('<tie type="stop"/>')
    if tie_start:
        parts.append('<tie type="start"/>')
    parts.append(f'<voice>{voice}</voice><type>{ntype}</type>')
    if dot:
        parts.append('<dot/>')
    parts.append(f'<stem>{stem}</stem><staff>{staff}</staff>')
    if tie_stop or tie_start:
        parts.append('<notations>')
        if tie_stop:
            parts.append('<tied type="stop"/>')
        if tie_start:
            parts.append('<tied type="start"/>')
        parts.append('</notations>')
    parts.append('</note>')
    return ''.join(parts)

def build_musicxml_bytes(result_path, title="Гармония SATB"):
    if not result_path:
        return b''
    measures, cur_bar, buf = [], result_path[0].get('bar_idx', 1), []
    for g_idx, item in enumerate(result_path):
        b = item.get('bar_idx', 1)
        if b != cur_bar and buf:
            measures.append(buf)
            buf, cur_bar = [], b
        buf.append((g_idx, item))
    if buf:
        measures.append(buf)

    # Автоопределение размера (3/4, 2/4 или 4/4) по полным тактам
    beats = 4
    bar_quarters = [round(sum(_item_dur_eighths(x[1], False) for x in m) / 2.0) for m in measures[1:-1]] if len(measures) >= 3 else []
    if bar_quarters and all(q == 3 for q in bar_quarters):
        beats = 3
    elif bar_quarters and all(q == 2 for q in bar_quarters):
        beats = 2

    out = [
        '<?xml version="1.0" encoding="UTF-8"?>',
        '<!DOCTYPE score-partwise PUBLIC "-//Recordare//DTD MusicXML 3.1 Partwise//EN" "http://www.musicxml.org/dtds/partwise.dtd">',
        '<score-partwise version="3.1">',
        f'<work><work-title>{xml_esc(title)}</work-title></work>',
        '<part-list><score-part id="P1"><part-name>SATB</part-name></score-part></part-list>',
        '<part id="P1">',
    ]

    n_all = len(result_path)
    prev_fifths = None
    for m_num, pairs in enumerate(measures, 1):
        out.append(f'<measure number="{m_num}">')
        fifths = pairs[0][1].get('key_fifths', 0)
        mode = 'minor' if pairs[0][1].get('key_mode') == 'min' else 'major'
        if m_num == 1:
            out.append(
                f'<attributes><divisions>4</divisions>'
                f'<key><fifths>{fifths}</fifths><mode>{mode}</mode></key>'
                f'<time><beats>{beats}</beats><beat-type>4</beat-type></time><staves>2</staves>'
                f'<clef number="1"><sign>G</sign><line>2</line></clef>'
                f'<clef number="2"><sign>F</sign><line>4</line></clef></attributes>'
            )
            prev_fifths = fifths
        elif fifths != prev_fifths:
            out.append(f'<attributes><key><fifths>{fifths}</fifths><mode>{mode}</mode></key></attributes>')
            prev_fifths = fifths

        dur_specs = [_xml_dur_type(_item_dur_eighths(it, g_idx == n_all - 1))
                     for g_idx, it in pairs]
        total_dur = sum(d[0] for d in dur_specs)

        def emit_voice(vname, voice_no, staff, stem, show_label=False):
            vi = ('S', 'A', 'T', 'B').index(vname)
            for idx, (g_idx, it) in enumerate(pairs):
                dur, nt, dot = dur_specs[idx]
                lbl = (it.get('pivot_display') or it['display']) if show_label else None
                prev_it = result_path[g_idx - 1] if g_idx > 0 else None
                next_it = result_path[g_idx + 1] if g_idx + 1 < n_all else None
                t_stop = _is_tied_from_prev(prev_it, it, vname)
                t_start = _is_tied_from_prev(it, next_it, vname)
                out.append(_note_xml(
                    it[vname], it['spellings'][vi], voice_no, staff, stem,
                    dur, nt, dot, label=lbl, tie_start=t_start, tie_stop=t_stop
                ))

        emit_voice('S', 1, 1, 'up')
        out.append(f'<backup><duration>{total_dur}</duration></backup>')
        emit_voice('A', 2, 1, 'down')
        out.append(f'<backup><duration>{total_dur}</duration></backup>')
        emit_voice('T', 5, 2, 'up')
        out.append(f'<backup><duration>{total_dur}</duration></backup>')
        emit_voice('B', 6, 2, 'down', show_label=True)
        out.append('</measure>')

    out.append('</part></score-partwise>')
    return '\n'.join(out).encode('utf-8')
