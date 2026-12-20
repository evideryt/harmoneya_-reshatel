# constants.py — база классической гармонии (1–4 курс музучилища)

NOTE_OFFSETS = {
    'c': 0, 'cis': 1, 'c#': 1, 'cisis': 2, 'c##': 2, 'ces': 11, 'cb': 11, 'ceses': 10, 'cbb': 10,
    'd': 2, 'dis': 3, 'd#': 3, 'disis': 4, 'd##': 4, 'des': 1, 'db': 1, 'deses': 0, 'dbb': 0,
    'e': 4, 'eis': 5, 'e#': 5, 'eisis': 6, 'e##': 6, 'es': 3, 'eb': 3, 'eses': 2, 'ebb': 2,
    'f': 5, 'fis': 6, 'f#': 6, 'fisis': 7, 'f##': 7, 'fes': 4, 'fb': 4, 'feses': 3, 'fbb': 3,
    'g': 7, 'gis': 8, 'g#': 8, 'gisis': 9, 'g##': 9, 'ges': 6, 'gb': 6, 'geses': 5, 'gbb': 5,
    'a': 9, 'ais': 10, 'a#': 10, 'aisis': 11, 'a##': 11, 'as': 8, 'ab': 8, 'asas': 7, 'abb': 7,
    'b': 10, 'bb': 10, 'bes': 10, 'heses': 9, 'bbb': 9,
    'h': 11, 'his': 0, 'h#': 0, 'hisis': 1, 'h##': 1,
    'до': 0, 'дод': 1, 'додд': 2, 'доб': 11, 'добб': 10,
    'ре': 2, 'ред': 3, 'редд': 4, 'реб': 1, 'ребб': 0,
    'ми': 4, 'мид': 5, 'мидд': 6, 'миб': 3, 'мибб': 2,
    'фа': 5, 'фад': 6, 'фадд': 7, 'фаб': 4, 'фабб': 3,
    'соль': 7, 'сольд': 8, 'сольдд': 9, 'сольб': 6, 'сольбб': 5,
    'ля': 9, 'ляд': 10, 'лядд': 11, 'ляб': 8, 'лябб': 7,
    'си': 11, 'сид': 0, 'сидд': 1, 'сиб': 10, 'сибб': 9,
}

GERMAN_NAMES_SHARP = {0:'C', 1:'Cis', 2:'D', 3:'Dis', 4:'E', 5:'F', 6:'Fis', 7:'G', 8:'Gis', 9:'A', 10:'Ais', 11:'H'}
GERMAN_NAMES_FLAT  = {0:'C', 1:'Des', 2:'D', 3:'Es',  4:'E', 5:'F', 6:'Ges', 7:'G', 8:'As',  9:'A', 10:'B',   11:'H'}

KEY_SIGNATURES = {
    '0':  {'root': 0,  'fifths': 0,  'name': 'C',   'min_name': 'a',   'acc': '#'},
    '1s': {'root': 7,  'fifths': 1,  'name': 'G',   'min_name': 'e',   'acc': '#'},
    '2s': {'root': 2,  'fifths': 2,  'name': 'D',   'min_name': 'h',   'acc': '#'},
    '3s': {'root': 9,  'fifths': 3,  'name': 'A',   'min_name': 'fis', 'acc': '#'},
    '4s': {'root': 4,  'fifths': 4,  'name': 'E',   'min_name': 'cis', 'acc': '#'},
    '5s': {'root': 11, 'fifths': 5,  'name': 'H',   'min_name': 'gis', 'acc': '#'},
    '6s': {'root': 6,  'fifths': 6,  'name': 'Fis', 'min_name': 'dis', 'acc': '#'},
    '7s': {'root': 1,  'fifths': 7,  'name': 'Cis', 'min_name': 'ais', 'acc': '#'},
    '1b': {'root': 5,  'fifths': -1, 'name': 'F',   'min_name': 'd',   'acc': 'b'},
    '2b': {'root': 10, 'fifths': -2, 'name': 'B',   'min_name': 'g',   'acc': 'b'},
    '3b': {'root': 3,  'fifths': -3, 'name': 'Es',  'min_name': 'c',   'acc': 'b'},
    '4b': {'root': 8,  'fifths': -4, 'name': 'As',  'min_name': 'f',   'acc': 'b'},
    '5b': {'root': 1,  'fifths': -5, 'name': 'Des', 'min_name': 'b',   'acc': 'b'},
    '6b': {'root': 6,  'fifths': -6, 'name': 'Ges', 'min_name': 'es',  'acc': 'b'},
    '7b': {'root': 11, 'fifths': -7, 'name': 'Ces', 'min_name': 'as',  'acc': 'b'},
}

SCALE_INTERVALS = {'maj': [0, 2, 4, 5, 7, 9, 11], 'min': [0, 2, 3, 5, 7, 8, 11]}

VOICE_RANGES = {'S': (60, 81), 'A': (53, 74), 'T': (48, 69), 'B': (40, 62)}
VOICE_RANGES_EXTENDED = {'S': (55, 88), 'A': (48, 79), 'T': (43, 72), 'B': (36, 67)}

LEVEL_NAMES = {
    1: "📘 1–2 курс (Базовый классический)",
    2: "📗 3 курс (+ Септаккорды, D9, Отклонения)",
    3: "🎓 4 курс (DD, Альтерации, Энгармонизм)",
}

TARGET_CHORD_GROUPS = {
    'S':       {'S53', 'S6', 'S64', 's53_harm', 's6_harm', 's64_harm'},
    'SII':     {'SII53', 'SII6', 'SII7', 'SII65', 'SII43', 'SII2', 'sII6_harm', 'sII7_harm', 'sII65_harm', 'sII43_harm'},
    'VI':      {'TSVI53', 'TSVI6', 'TSVI7'},
    'III':     {'TDIII53', 'TDIII6', 'III53_nat', 'III6_nat'},
    'VII_nat': {'VII53_nat', 'VII6_nat'},
}

DECEPTIVE_TARGET_GROUPS = {
    'S':       {'SII53', 'SII6', 'SII7', 'SII65'},
    'SII':     {'TSVI53', 'TSVI6'},
    'VI':      {'S53', 'S6'},
    'III':     {'T53', 'T6'},
    'VII_nat': {'T53', 'T6', 'S53', 'S6'},
}

def _c(deg, bass, func, modes, level, disp, group, cost, doubling='root', **kw):
    d = {'degrees': deg, 'bass': bass, 'func': func, 'modes': modes, 'level': level,
         'display': disp, 'group': group, 'base_cost': cost, 'doubling': doubling}
    d.update(kw)
    return d

M, N, MN = ('maj',), ('min',), ('maj', 'min')

CHORD_TABLE = {
    # Уровень 1: 1–2 курс
    'T53':     _c([1,3,5], 1, 'T', MN, 1, 'T53', 'T', 0),
    'T6':      _c([1,3,5], 3, 'T', MN, 1, 'T6', 'T', 20, 'root_or_fifth', forbid_double=(3,)),
    'T64':     _c([1,3,5], 5, 'T', MN, 1, 'T64', 'T64', 80, 'bass'),
    'T53_inc': _c([1,3],   1, 'T', MN, 1, 'T53*', 'T', 60, 'triple_root', is_incomplete=True),
    'K64':     _c([1,3,5], 5, 'K', MN, 1, 'K64', 'K', 40, 'bass'),

    'S53': _c([4,6,1], 4, 'S', MN, 1, 'S53', 'S', 10),
    'S6':  _c([4,6,1], 6, 'S', MN, 1, 'S6', 'S', 30, 'root_or_fifth', forbid_double=(6,)),
    'S64': _c([4,6,1], 1, 'S', MN, 1, 'S64', 'S64', 85, 'bass'),

    'D53':    _c([5,7,2],   5, 'D', MN, 1, 'D53', 'D', 10, leading=7, forbid_double=(7,)),
    'D6':     _c([5,7,2],   7, 'D', MN, 1, 'D6', 'D', 30, 'root_or_fifth', leading=7, forbid_double=(7,)),
    'D64':    _c([5,7,2],   2, 'D', MN, 1, 'D64', 'D64', 75, 'bass', leading=7, forbid_double=(7,)),
    'D7':     _c([5,7,2,4], 5, 'D', MN, 1, 'D7', 'D7', 20, seventh=4, leading=7),
    'D7_inc': _c([5,7,4],   5, 'D', MN, 1, 'D7*', 'D7', 25, 'double_root', seventh=4, leading=7, forbid_double=(7,4), is_incomplete=True),
    'D65':    _c([5,7,2,4], 7, 'D', MN, 1, 'D65', 'D7', 35, seventh=4, leading=7),
    'D43':    _c([5,7,2,4], 2, 'D', MN, 1, 'D43', 'D7', 40, seventh=4, leading=7),
    'D2':     _c([5,7,2,4], 4, 'D', MN, 1, 'D2', 'D7', 40, seventh=4, leading=7),

    'SII6':   _c([2,4,6], 4, 'S', MN, 1, 'SII6', 'SII', 35, 'bass'),
    'SII53':  _c([2,4,6], 2, 'S', M,  1, 'SII53', 'SII', 55, 'root_or_third'),
    'TSVI53': _c([6,1,3], 6, 'T', MN, 1, 'TSVI', 'VI', 50, 'root_or_third'),
    'TSVI6':  _c([6,1,3], 1, 'T', MN, 1, 'TSVI6', 'VI', 80, 'root_or_fifth'),
    'DVII6':  _c([7,2,4], 2, 'D', MN, 1, 'VII6', 'DVII', 65, 'bass_or_fifth', leading=7, forbid_double=(7,)),

    # Уровень 2: 3 курс
    'SII7':  _c([2,4,6,1], 2, 'S', MN, 2, 'SII7',  'SII7', 55, seventh=1),
    'SII65': _c([2,4,6,1], 4, 'S', MN, 2, 'SII65', 'SII7', 40, seventh=1),
    'SII43': _c([2,4,6,1], 6, 'S', MN, 2, 'SII43', 'SII7', 65, seventh=1),
    'SII2':  _c([2,4,6,1], 1, 'S', MN, 2, 'SII2',  'SII7', 75, seventh=1),

    'DVII7':       _c([7,2,4,6],    7,    'D', MN, 2, 'DVII7',   'DVII7', 65,  seventh=6, leading=7),
    'DVII65':      _c([7,2,4,6],    2,    'D', MN, 2, 'DVII65',  'DVII7', 75,  seventh=6, leading=7),
    'DVII43':      _c([7,2,4,6],    4,    'D', MN, 2, 'DVII43',  'DVII7', 80,  seventh=6, leading=7),
    'DVII2':       _c([7,2,4,6],    6,    'D', MN, 2, 'DVII2',   'DVII7', 95,  seventh=6, leading=7),
    'DVII7_harm':  _c([7,2,4,'b6'], 7,    'D', M,  2, 'DVII7г',  'DVII7', 95,  seventh='b6', leading=7),
    'DVII65_harm': _c([7,2,4,'b6'], 2,    'D', M,  2, 'DVII65г', 'DVII7', 105, seventh='b6', leading=7),
    'DVII43_harm': _c([7,2,4,'b6'], 4,    'D', M,  2, 'DVII43г', 'DVII7', 110, seventh='b6', leading=7),
    'DVII2_harm':  _c([7,2,4,'b6'], 'b6', 'D', M,  2, 'DVII2г',  'DVII7', 125, seventh='b6', leading=7),

    'D9':      _c([5,7,4,6],    5, 'D', MN, 2, 'D9',    'D9', 110, seventh=4, ninth=6, leading=7),
    'D9_harm': _c([5,7,4,'b6'], 5, 'D', M,  2, 'D9г',   'D9', 130, seventh=4, ninth='b6', leading=7),
    'D53_6':   _c([5,7,3],      5, 'D', MN, 2, 'D(6)',  'D',  95,  'double_root', leading=7, soprano_must_be=3, forbid_double=(7,3)),
    'D7_6':    _c([5,7,4,3],    5, 'D', MN, 2, 'D7(6)', 'D7', 105, seventh=4, leading=7, soprano_must_be=3),

    'TDIII53': _c([3,5,7],   3, 'T', M,  2, 'III53', 'III', 95,  forbid_double=(7,)),
    'TDIII6':  _c([3,5,7],   5, 'T', M,  2, 'III6',  'III', 105, 'root_or_fifth', forbid_double=(7,)),
    'TSVI7':   _c([6,1,3,5], 6, 'T', MN, 2, 'VI7',   'VI7', 115, seventh=5),

    'd53_nat':   _c([5,'b7',2],   5,    'D', N, 2, 'd(н)',    'd_nat',   120, is_natural_min=True),
    'd6_nat':    _c([5,'b7',2],   'b7', 'D', N, 2, 'd6(н)',   'd_nat',   100, 'root_or_fifth', forbid_double=('b7',), is_natural_min=True),
    'VII53_nat': _c(['b7',2,4],   'b7', 'D', N, 2, 'VII(н)',  'VII_nat', 115, is_natural_min=True),
    'VII6_nat':  _c(['b7',2,4],   2,    'D', N, 2, 'VII6(н)', 'VII_nat', 120, 'root_or_fifth', is_natural_min=True),
    'III53_nat': _c([3,5,'b7'],   3,    'T', N, 2, 'III(н)',  'III',     95,  is_natural_min=True),
    'III6_nat':  _c([3,5,'b7'],   5,    'T', N, 2, 'III6(н)', 'III',     105, 'root_or_fifth', is_natural_min=True),

    's53_harm':   _c([4,'b6',1],   4,    'S', M, 2, 's(г)',     'S',    120, forbid_double=('b6',)),
    's6_harm':    _c([4,'b6',1],   'b6', 'S', M, 2, 's6(г)',    'S',    125, 'root_or_fifth', forbid_double=('b6',)),
    's64_harm':   _c([4,'b6',1],   1,    'S', M, 2, 's64(г)',   'S64',  135, 'bass', forbid_double=('b6',)),
    'sII6_harm':  _c([2,4,'b6'],   4,    'S', M, 2, 'sII6(г)',  'SII',  120, 'bass', forbid_double=('b6',)),
    'sII7_harm':  _c([2,4,'b6',1], 2,    'S', M, 2, 'sII7(г)',  'SII7', 125, seventh=1),
    'sII65_harm': _c([2,4,'b6',1], 4,    'S', M, 2, 'sII65(г)', 'SII7', 115, seventh=1),
    'sII43_harm': _c([2,4,'b6',1], 'b6', 'S', M, 2, 'sII43(г)', 'SII7', 130, seventh=1),

    # Уровень 3: 4 курс (DD, DDVII, +6, N6, альтерированные D7)
    'DD53':        _c([2,'#4',6],      2,    'DD', M, 3, 'DD53',    'DD', 135, leading='#4', forbid_double=('#4',)),
    'DD6':         _c([2,'#4',6],      '#4', 'DD', M, 3, 'DD6',     'DD', 140, 'root_or_fifth', leading='#4', forbid_double=('#4',)),
    'DD7':         _c([2,'#4',6,1],    2,    'DD', M, 3, 'DD7',     'DD', 125, seventh=1, leading='#4'),
    'DD65':        _c([2,'#4',6,1],    '#4', 'DD', M, 3, 'DD65',    'DD', 130, seventh=1, leading='#4'),
    'DD43':        _c([2,'#4',6,1],    6,    'DD', M, 3, 'DD43',    'DD', 135, seventh=1, leading='#4'),
    'DD2':         _c([2,'#4',6,1],    1,    'DD', M, 3, 'DD2',     'DD', 140, seventh=1, leading='#4'),
    'DDVII7':      _c(['#4',6,1,3],    '#4', 'DD', M, 3, 'DDVII7',  'DD', 145, seventh=3, leading='#4'),
    'DDVII7_harm': _c(['#4',6,1,'b3'], '#4', 'DD', M, 3, 'DDVII7г', 'DD', 145, seventh='b3', leading='#4'),
    'DDVII65_harm':_c(['#4',6,1,'b3'], 6,    'DD', M, 3, 'DDVII65', 'DD', 150, seventh='b3', leading='#4'),
    'DDVII43_harm':_c(['#4',6,1,'b3'], 1,    'DD', M, 3, 'DDVII43', 'DD', 155, seventh='b3', leading='#4'),
    'DDVII2_harm': _c(['#4',6,1,'b3'], 'b3', 'DD', M, 3, 'DDVII2',  'DD', 160, seventh='b3', leading='#4'),

    'DD53_min':    _c([2,'#4','#6'],   2,    'DD', N, 3, 'DD53',   'DD', 135, leading='#4', forbid_double=('#4','#6')),
    'DD6_min':     _c([2,'#4','#6'],   '#4', 'DD', N, 3, 'DD6',    'DD', 140, 'root_or_fifth', leading='#4', forbid_double=('#4','#6')),
    'DD7_min':     _c([2,'#4','#6',1], 2,    'DD', N, 3, 'DD7',    'DD', 125, seventh=1, leading='#4'),
    'DD65_min':    _c([2,'#4','#6',1], '#4', 'DD', N, 3, 'DD65',   'DD', 130, seventh=1, leading='#4'),
    'DD43_min':    _c([2,'#4','#6',1], '#6', 'DD', N, 3, 'DD43',   'DD', 135, seventh=1, leading='#4'),
    'DD2_min':     _c([2,'#4','#6',1], 1,    'DD', N, 3, 'DD2',    'DD', 140, seventh=1, leading='#4'),
    'DDVII7_min':  _c(['#4','#6',1,3], '#4', 'DD', N, 3, 'DDVII7', 'DD', 140, seventh=3, leading='#4'),
    'DDVII65_min': _c(['#4','#6',1,3], '#6', 'DD', N, 3, 'DDVII65','DD', 145, seventh=3, leading='#4'),
    'DDVII43_min': _c(['#4','#6',1,3], 1,    'DD', N, 3, 'DDVII43','DD', 150, seventh=3, leading='#4'),
    'DDVII2_min':  _c(['#4','#6',1,3], 3,    'DD', N, 3, 'DDVII2', 'DD', 155, seventh=3, leading='#4'),

    'DD7b5_maj': _c([2,'#4','b6',1],   2,    'DD', M, 3, 'DD7b5', 'DD', 155, seventh=1, leading='#4'),
    'DD7b5_min': _c([2,'#4',6,1],      2,    'DD', N, 3, 'DD7b5', 'DD', 150, seventh=1, leading='#4'),
    'It+6_maj':  _c(['b6',1,'#4'],     'b6', 'DD', M, 3, 'It+6',  'DD', 160, 'tonic', leading='#4', forbid_double=('b6','#4')),
    'It+6_min':  _c([6,1,'#4'],        6,    'DD', N, 3, 'It+6',  'DD', 155, 'tonic', leading='#4', forbid_double=(6,'#4')),
    'Fr+6_maj':  _c(['b6',1,2,'#4'],   'b6', 'DD', M, 3, 'Fr+6',  'DD', 160, seventh=1, leading='#4'),
    'Fr+6_min':  _c([6,1,2,'#4'],      6,    'DD', N, 3, 'Fr+6',  'DD', 155, seventh=1, leading='#4'),
    'Ger+6_maj': _c(['b6',1,'b3','#4'],'b6', 'DD', M, 3, 'Ger+6', 'DD', 160, leading='#4'),
    'Ger+6_min': _c([6,1,3,'#4'],      6,    'DD', N, 3, 'Ger+6', 'DD', 155, leading='#4'),

    'N6_maj':  _c(['b2',4,'b6'], 4,    'S', M, 3, 'N6',  'N', 155, 'bass', forbid_double=('b2','b6')),
    'N6_min':  _c(['b2',4,6],    4,    'S', N, 3, 'N6',  'N', 145, 'bass', forbid_double=('b2',)),
    'N53_maj': _c(['b2',4,'b6'], 'b2', 'S', M, 3, 'N53', 'N', 220, forbid_double=('b6',)),
    'N53_min': _c(['b2',4,6],    'b2', 'S', N, 3, 'N53', 'N', 210),

    'D7#5_maj': _c([5,7,'#2',4], 5, 'D', M,  3, 'D7#5', 'D7', 165, seventh=4, leading=7),
    'D7b5':     _c([5,7,'b2',4], 5, 'D', MN, 3, 'D7b5', 'D7', 165, seventh=4, leading=7),
}

def _add_sec_dom(suffix, target, modes, disp_tgt, grp, deg4, triad=False, vii7=None, cost=130):
    r, l, f, s = deg4
    if triad:
        CHORD_TABLE[f'D53->{suffix}'] = _c([r,l,f], r, 'SEC_D', modes, 2, f'D→{disp_tgt}', grp, cost+5, target=target, leading=l, forbid_double=(l,))
        CHORD_TABLE[f'D6->{suffix}']  = _c([r,l,f], l, 'SEC_D', modes, 2, f'D6→{disp_tgt}', grp, cost+10, 'root_or_fifth', target=target, leading=l, forbid_double=(l,))
    for fig, bass, dc in (('D7', r, 0), ('D65', l, 5), ('D43', f, 10), ('D2', s, 10)):
        CHORD_TABLE[f'{fig}->{suffix}'] = _c(deg4, bass, 'SEC_D', modes, 2, f'{fig}→{disp_tgt}', grp, cost+dc, target=target, seventh=s, leading=l)
    if vii7:
        CHORD_TABLE[f'DVII7->{suffix}'] = _c(vii7, vii7[0], 'SEC_D', modes, 2, f'VII7→{disp_tgt}', grp, cost+25, target=target, seventh=vii7[3], leading=l)

_add_sec_dom('S_maj',   'S',       M, 'S',   'SEC_S',   [1,3,5,'b7'],      False, [3,5,'b7','b2'],   130)
_add_sec_dom('S_min',   'S',       N, 's',   'SEC_S',   [1,'#3',5,'b7'],   True,  ['#3',5,'b7','b2'],130)
_add_sec_dom('II',      'SII',     M, 'II',  'SEC_II',  [6,'#1',3,5],      True,  ['#1',3,5,'b7'],   135)
_add_sec_dom('VI_maj',  'VI',      M, 'VI',  'SEC_VI',  [3,'#5',7,2],      True,  ['#5',7,2,4],      135)
_add_sec_dom('VI_min',  'VI',      N, 'VI',  'SEC_VI',  [3,5,'b7','b2'],   False, None,              140)
_add_sec_dom('III_maj', 'III',     M, 'III', 'SEC_III', [7,'#2','#4',6],   False, ['#2','#4',6,1],   150)
_add_sec_dom('III_min', 'III',     N, 'III', 'SEC_III', ['b7',2,4,6],      False, None,              130)
_add_sec_dom('VII_min', 'VII_nat', N, 'VII', 'SEC_VII', [4,'#6',1,3],      False, None,              145)