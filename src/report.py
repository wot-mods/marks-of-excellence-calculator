# Card data for the film (card/Card.hx): formatted texts, states and bar shares. The film draws
# design B with the layout measured in the design and shortens names that do not fit with "…".
_TEXTS = {
    'en': {
        'tier': u'TIER {0}', 'marks': u'{0} OF 3 MARKS', 'progress': u'PROGRESS',
        'average': u'AVERAGE', 'next': u'NEXT TARGET', 'mark': u'MARK {0}', 'max': u'MAX',
        'percent': u'PERCENT', 'to_go': u'TO GO', 'thresholds': u'THRESHOLDS',
        'live': u'LIVE FORECAST', 'no_limits': u'NO THRESHOLDS', 'no_garage': u'NO GARAGE VALUES',
        'pct': u'{0}%', 'transparency': u'TRANSPARENCY',
        'always': u'ALWAYS OPEN', 'folded': u'FOLDED', 'modern': u'MODERN', 'classic': u'CLASSIC',
        'reset': u'RESET ALL', 'resetAsk': u'RESET ALL?', 'yes': u'YES', 'no': u'NO',
        'backup': u'BACKUP', 'stored': u'Saved in display.json in the folder:',
        # The help behind the info button: blocks split by "||", each a heading and its lines.
        'help': (u'MOVE|Hold left Ctrl and drag the card with the left|mouse button – in the '
                 u'garage and in battle.|In battle, Ctrl shows the cursor.||'
                 u'RESET|Open the gear, choose “Reset all” and “Yes”:|position and settings '
                 u'return to their defaults.||'
                 u'DATA SOURCE|Thresholds from the Wargaming.net Public API.|'
                 u'© Wargaming.net. All rights reserved.'),
    },
    'de': {
        'tier': u'STUFE {0}', 'marks': u'{0} VON 3 MARKEN', 'progress': u'FORTSCHRITT',
        'average': u'SCHNITT', 'next': u'NÄCHSTES ZIEL', 'mark': u'{0}. MARKE', 'max': u'MAX',
        'percent': u'PROZENT', 'to_go': u'NOCH', 'thresholds': u'GRENZWERTE',
        'live': u'LIVE-PROGNOSE', 'no_limits': u'KEINE GRENZWERTE',
        'no_garage': u'KEINE GARAGENWERTE', 'pct': u'{0} %',
        'transparency': u'TRANSPARENZ', 'always': u'IMMER OFFEN', 'folded': u'ZUGEKLAPPT',
        'modern': u'MODERN', 'classic': u'KLASSIK', 'reset': u'ALLES ZURÜCKSETZEN',
        'resetAsk': u'ALLES ZURÜCKSETZEN?', 'yes': u'JA', 'no': u'NEIN',
        'backup': u'DATEN SICHERN', 'stored': u'Gespeichert in display.json im Ordner:',
        'help': (u'VERSCHIEBEN|Linke Strg-Taste halten und die Card mit der|linken Maustaste '
                 u'ziehen – in der Garage und im|Gefecht. Im Gefecht zeigt Strg den Mauszeiger.||'
                 u'ZURÜCKSETZEN|Zahnrad öffnen, »Alles zurücksetzen« und »Ja«|wählen: alles '
                 u'wieder wie beim ersten Start.||'
                 # The notice the terms of the Wargaming.net Public API require, word for word.
                 u'DATENQUELLE|Grenzwerte aus der Wargaming.net Public API.|'
                 u'© Wargaming.net. All rights reserved.'),
    },
}
_ROMAN = (u'I', u'II', u'III', u'IV', u'V', u'VI', u'VII', u'VIII', u'IX', u'X', u'XI')
_DASH = u'–'
# Transparency the card's settings offer, in percent; config.py allows up to the last one.
CLEAR_STEPS = (0, 10, 20, 30, 40, 50, 60, 70)
# Characters of the film's font, exactly as card/Card.hx embeds them (test.py compares both).
_FONT_RANGES = ((0x20, 0x7e), (0xa0, 0x148), (0x14a, 0x17f), (0x400, 0x45f), (0x2013, 0x2014),
                (0x2018, 0x2019), (0x201c, 0x201d), (0x2026, 0x2026), (0x20ac, 0x20ac))


# Characters per line of the help (12.5 px across 334 px).
_HELP = 48


def _printable(text):
    """Characters outside the font become "?"; the film would leave them out."""
    return u''.join(ch if any(a <= ord(ch) <= b for a, b in _FONT_RANGES) else u'?'
                    for ch in text)


def _wrap_path(path, width=_HELP):
    """A folder in lines of at most width characters, broken after a separator. A longer name
    keeps its own line; the film shortens it."""
    parts, start = [], 0
    for i, ch in enumerate(path):
        if ch in u'/\\':
            parts.append(path[start:i + 1])
            start = i + 1
    parts.append(path[start:])
    lines = []
    for part in parts:
        if lines and len(lines[-1]) + len(part) <= width:
            lines[-1] += part
        else:
            lines.append(part)
    return [line for line in lines if line]


def _info_high(blocks):
    """Height of the card that shows the help, as help() in card/Card.hx lays it out: 18 px
    per line, 16 px between blocks, 114 px for the head and the margins."""
    return sum(18 * len(block) + 16 for block in blocks) + 114


def garage_scene(lang, name, tier, snapshot, limits, folder):
    """folder: the mod's folder in the game, for the help."""
    texts = _TEXTS[lang]
    average, rating, marks = snapshot
    marks = min(max(marks, 0), 3)
    roman = _ROMAN[tier - 1] if 0 < tier <= len(_ROMAN) else u'%d' % tier
    target = next_mark(rating)
    index = MARK_STEPS.index(target)
    # Marks stay once earned: for a mark already held the target is only the percent.
    step = (texts['max'] if target == MARK_STEPS[-1] else texts['mark'].format(index + 1)
            if index >= marks else texts['pct'].format(target))
    need = damage_for_rating(limits, target) if limits else None
    data = {
        'card': 'garage', 'title': _printable(name), 'tier': texts['tier'].format(roman),
        'marks': marks, 'marksLabel': texts['marks'].format(marks),
        'progress': texts['progress'], 'big': u'%.2f' % rating, 'unit': u'%',
        'fill': min(max(rating, 0.0), 100.0) / 100,
        'avgLabel': texts['average'], 'avg': u'Ø %d' % average,
        # Ticks on the bar: percent, label and whether the rating reached it.
        'ticks': [[s, u'%d' % s, rating >= s] for s in MARK_STEPS[:3]],
        'next': texts['next'], 'pill': step,
        'stats': [[texts['percent'], texts['pct'].format(target)],
                  [texts['average'], _DASH if need is None else u'~%d' % need],
                  [texts['to_go'], _DASH if need is None else u'+%d' % max(need - average, 0)]],
        'thLabel': texts['thresholds'],
        'th': [[texts['pct'].format(s), u'~%d' % damage_for_rating(limits, s) if limits else _DASH,
                rating >= s] for s in MARK_STEPS],
        # The settings behind the wheel: the transparency steps, the two ways to fold, the two
        # themes and the button that resets them and the cards' places.
        'clearLabel': texts['transparency'],
        'steps': [texts['pct'].format(s) for s in CLEAR_STEPS],
        'modes': [texts['always'], texts['folded']],
        'themes': [texts['modern'], texts['classic']], 'reset': texts['reset'],
        # The question the reset button turns into, and its answers.
        'resetAsk': texts['resetAsk'], 'yes': texts['yes'], 'no': texts['no'],
    }
    # The help behind the info button: how to move the cards, how to put them back, where the
    # file with what was set in the game lies, for a backup, and where the thresholds come from
    # (last, with the notice the API's terms require). Its height follows the folder's lines.
    blocks = [block.split(u'|') for block in texts['help'].split(u'||')]
    blocks.insert(2, [texts['backup'], texts['stored']] + _wrap_path(_printable(folder)))
    data['help'], data['infoHigh'] = blocks, _info_high(blocks)
    return data


def battle_scene(lang, name, sums, snapshot, limits):
    """Expected rating, its change and the current percent; less without garage values."""
    texts = _TEXTS[lang]
    data = {'card': 'battle', 'live': texts['live'], 'name': _printable(name), 'accent': 'gold',
            'tilde': False, 'unit': u'', 'change': None, 'arrow': 0, 'bar': None, 'right': u''}
    battle = battle_value(sums)
    if snapshot is None:
        data.update(big=u'%d' % battle, left=texts['no_garage'])
        return data
    average, rating = snapshot[0], snapshot[1]
    predicted = predict_average(average, battle)
    if limits:
        expected = rating_for_damage(limits, predicted)
        delta = _round(expected - rating, 2)
        value, change = u'%.2f' % expected, texts['pct'].format(
            u'%+.2f' % delta if delta else u'±0.00')
        # The bar spans the current whole percent: grey up to the lower value, the change in colour.
        low = min(int(expected), 99)
        old, new = [min(max(v - low, 0.0), 1.0) for v in (rating, expected)]
        data.update(unit=u'%', bar=[min(old, new), max(old, new)], left=texts['pct'].format(low),
                    right=texts['pct'].format(low + 1))
    else:
        delta = predicted - average
        value, change = u'%d' % predicted, u'%+d' % delta if delta else u'±0'
        data['left'] = texts['no_limits']
    data.update(tilde=True, big=value, change=change, arrow=(delta > 0) - (delta < 0),
                accent='green' if delta > 0 else 'red' if delta < 0 else 'gold')
    return data
