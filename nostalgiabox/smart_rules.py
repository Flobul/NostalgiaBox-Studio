"""Pure predicates for Studio channels; no media or network access."""

from .programming import fold

_TEXT = {'genre', 'tag', 'collection', 'language', 'text'}
_BOUNDS = {'year_min': (1880, 2100), 'year_max': (1880, 2100),
           'minutes_min': (1, 9999), 'minutes_max': (1, 9999), 'days': (1, 3650)}


def validate(rule):
    if type(rule) is not dict or not rule:
        return False
    for key, value in rule.items():
        if key in _TEXT:
            if not (type(value) is str and 1 <= len(value) <= 64 and value.isprintable() and value.strip()):
                return False
        elif key in _BOUNDS:
            low, high = _BOUNDS[key]
            if type(value) is not int or not low <= value <= high:
                return False
        elif key == 'kind':
            if value not in ('movie', 'episode'):
                return False
        elif key != 'unseen' or value is not True:
            return False
    return (rule.get('year_min', 1880) <= rule.get('year_max', 2100)
            and rule.get('minutes_min', 1) <= rule.get('minutes_max', 9999))

def _within(rule, key, value):
    return (value > 0 and (key + '_min' not in rule or value >= rule[key + '_min'])
            and (key + '_max' not in rule or value <= rule[key + '_max']))


def matches(rule, meta, technical, seen, now):
    """Evaluate a validated rule against one catalogue entry, using epoch seconds."""
    if rule.get('unseen') and seen:
        return False
    if 'kind' in rule and bool(meta.get('episode')) != (rule['kind'] == 'episode'):
        return False
    if 'days' in rule:
        added = meta.get('added')
        if type(added) not in (int, float) or not 0 < added <= now or now - added > rule['days'] * 86400:
            return False
    try:
        if 'year_min' in rule or 'year_max' in rule:
            if not _within(rule, 'year', int(meta.get('year') or 0)):
                return False
        if 'minutes_min' in rule or 'minutes_max' in rule:
            minutes = int(meta.get('minutes') or 0) or (technical.get('duration') or 0) / 60
            if not _within(rule, 'minutes', minutes):
                return False
    except (ValueError, TypeError, OverflowError):
        return False
    if 'language' in rule:
        language = rule['language'].strip().casefold()
        if not any(track.get('language', '').casefold() == language for track in technical.get('audio', ())):
            return False
    if 'genre' in rule and fold(rule['genre'].strip()) not in fold(meta.get('genre', '')):
        return False
    for key in ('tag', 'collection'):
        if key in rule:
            wanted = fold(rule[key].strip())
            if not any(fold(item) == wanted for item in meta.get(key + 's', ())):
                return False
    if 'text' in rule:
        fields = [str(meta.get(k, '')) for k in ('title', 'subtitle', 'episode', 'genre', 'year')]
        text = ' '.join([*fields, *meta.get('tags', ()), *meta.get('collections', ())])
        if fold(rule['text'].strip()) not in fold(text):
            return False
    return True
