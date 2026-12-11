import math

MOE_COEFF = 2.0 / 101
MARK_STEPS = (65, 85, 95, 100)
MIN_LEVEL = 5
# Regions of the Wargaming.net Public API, as the end of its host name (api.worldoftanks.eu).
API_REALMS = {'EU': 'eu', 'NA': 'com', 'ASIA': 'asia'}
LIMITS_LIFETIME = 3600.0
LIMITS_INTERVAL = 60.0
LIMITS_TIMEOUT = 10.0
LIMITS_STATUS = (200, 201, 304)
LIMITS_MAX_BYTES = 4 * 1024 * 1024


def _round(value, digits=0):
    # Python 2 rounds halves away from zero, Python 3 to even. Keep the client result everywhere.
    scale = 10 ** digits
    return math.copysign(math.floor(abs(value) * scale + 0.5) / scale, value)


def interpolate(points, target):
    """Read target off the polyline through the points sorted by key, from key 0 (value 0 unless given).

    A point returns its own value; past the last point the last value holds.
    """
    corners = dict(points)
    corners.setdefault(0, 0)
    if target in corners:
        return corners[target]
    line = sorted(corners.items())
    for (low, low_value), (high, high_value) in zip(line, line[1:]):
        if low < target < high:
            # The share still ahead is rounded to 1/100 % before scaling; the shown values depend on it.
            ahead = _round((high - target) * 100.0 / (high - low), 2)
            return low_value + (high_value - low_value) * (100 - ahead) / 100.0
    return line[-1][1]


def rating_for_damage(limits, damage):
    damage = max(0, damage)
    if not limits or not damage:
        return 0
    inverse = dict((value, rating) for rating, value in limits.items())
    return min(100, _round(interpolate(inverse, damage), 2))


def damage_for_rating(limits, rating):
    rating = max(0, min(100, rating))
    if not limits or not rating:
        return 0
    return max(0, int(interpolate(limits, rating)))


def predict_average(average, battle):
    return int(_round(average * (1 - MOE_COEFF) + battle * MOE_COEFF))


def battle_value(sums):
    return sums['damage'] - sums['team'] + max(sums['radio'], sums['track'], sums['stun'])


def next_mark(rating):
    for step in MARK_STEPS:
        if rating < step:
            return step
    return MARK_STEPS[-1]


def parse_thresholds(body):
    """wot/tanks/mastery of the Wargaming.net Public API:
    {"status": "ok", "data": {"distribution": {"<intCD>": {"20": damage, ...}}, "updated_at": t}}
    An error answer raises its message (e.g. INVALID_APPLICATION_ID) for the log."""
    if len(body) > LIMITS_MAX_BYTES:
        raise ValueError('answer exceeds %d bytes' % LIMITS_MAX_BYTES)
    return answer_thresholds(json.loads(body))


def fallback_thresholds(realm):
    """The region's thresholds in FALLBACK_JSON, the answers build.py packed in."""
    data = json.loads(FALLBACK_JSON) if FALLBACK_JSON else {}
    return answer_thresholds(data.get(realm)) if isinstance(data, dict) else {}


def answer_thresholds(data):
    """{intCD: {percent: damage}} from a decoded answer of wot/tanks/mastery."""
    if not isinstance(data, dict):
        return {}
    if data.get('status') == 'error' and isinstance(data.get('error'), dict):
        raise ValueError(data['error'].get('message'))
    if data.get('status') != 'ok':
        return {}
    items = data.get('data')
    items = items.get('distribution') if isinstance(items, dict) else None
    result = {}
    for ident, marks in items.items() if isinstance(items, dict) else ():
        try:
            ident = int(ident)
            limits = dict((int(k), v) for k, v in marks.items())
        except (TypeError, ValueError, AttributeError, OverflowError):
            continue
        # The API promises no whole numbers: damage is cut to whole points. Zero, unordered or
        # non-numeric damage would turn into nonsense percentages.
        if not all(type(v) in (int, float) and 0 < v < float('inf') for v in limits.values()):
            continue
        limits = dict((k, int(v)) for k, v in limits.items())
        values = [limits[k] for k in sorted(limits)]
        if (ident > 0 and values and all(0 < k <= 100 for k in limits)
                and all(a < b for a, b in zip(values, values[1:]))):
            result[ident] = limits
    return result
