# -*- coding: utf-8 -*-
DEFAULT_JSON = b'{"garagePosition": [0.81, 0.57], "battlePosition": null, "transparency": 10, "garageAlwaysOpen": false, "theme": "classic", "infoKey": "KEY_NUMPAD3", "applicationId": "YOUR_APPLICATION_ID", "thresholdUrls": ["https://api.worldoftanks.{realm}/wot/tanks/mastery/?application_id={applicationId}&distribution=damage&percentile=20,40,55,65,75,85,95,100"], "logLevel": "error"}'
# Thresholds per region from mastery_fallback.json ({"eu": <answer of wot/tanks/mastery>, ...}),
# embedded by build.py only with <masteryFallback>true</masteryFallback> in meta.xml; empty here.
# The mod shows them until the API answers.
FALLBACK_JSON = b''
import base64
import json
import os
import re
import sys


def _parse_config(raw):
    if isinstance(raw, bytes):
        raw = raw.decode('utf-8-sig')
    # Match quoted strings first so an embedded // (as in a URL) survives.
    raw = re.sub(r'"(?:[^"\\]|\\.)*"|//[^\r\n]*',
                 lambda m: '' if m.group().startswith('//') else m.group(), raw)
    data = json.loads(raw)
    if not isinstance(data, dict):
        raise ValueError('expected a JSON object')
    return data


def _plain_id(value):
    """applicationId in config.jsonc is encoded, ROT47 and then Base64, so that the plain ID
    stands in no source file. Empty stays empty."""
    text = base64.b64decode(str(value)).decode('ascii') if value else ''
    return ''.join(chr(33 + (ord(c) - 33 + 47) % 94) for c in text)


def _validate_config(data):
    # Build.py execs this function and _plain_id in isolation via AST, so they use only json, re
    # and base64.
    text = (str, type(u''))
    for name in ('garagePosition', 'battlePosition'):
        place = data[name]
        # null: the battle card stands bottom left of the minimap, whatever its size.
        if name == 'battlePosition' and place is None:
            continue
        if (not isinstance(place, list) or len(place) != 2
                or any(type(v) not in (int, float) or not 0 <= v <= 1 for v in place)):
            raise ValueError(name)
    clear = data['transparency']
    if type(clear) not in (int, float) or not 0 <= clear <= 70:
        raise ValueError('transparency')
    if type(data['garageAlwaysOpen']) is not bool:
        raise ValueError('garageAlwaysOpen')
    if data['theme'] not in ('modern', 'classic'):
        raise ValueError('theme')
    key = data['infoKey']
    if not isinstance(key, text) or not re.match(r'KEY_[A-Z0-9_]+\Z', key):
        raise ValueError('infoKey')
    app = data['applicationId']
    try:
        plain = _plain_id(app) if isinstance(app, text) else None
    except (TypeError, ValueError):
        plain = None
    if plain is None or not re.match(r'(?:[0-9a-fA-F]{32})?\Z', plain):
        raise ValueError('applicationId')
    urls = data['thresholdUrls']
    if not isinstance(urls, list) or len(urls) > 8:
        raise ValueError('thresholdUrls')
    for url in urls:
        if (not isinstance(url, text) or url.count('{realm}') != 1
                or url.count('{applicationId}') > 1
                or not re.match(r'https?://[!-~]+\Z', url)):
            raise ValueError('thresholdUrls')
    if data['logLevel'] not in ('error', 'info'):
        raise ValueError('logLevel')
    return data


def _config_path(name):
    root = os.getcwd()
    if os.path.basename(root).lower() in ('win32', 'win64'):
        root = os.path.dirname(root)
    return os.path.join(root, 'mods', 'configs', 'marks-of-excellence-calculator', name)


def _data_folder():
    """The mod's folder as text, for the help: there the user finds what to back up."""
    folder = os.path.dirname(_config_path('display.json'))
    if isinstance(folder, bytes):
        # The client's Python 2 gives the working folder as bytes.
        folder = folder.decode(sys.getfilesystemencoding() or 'utf-8', 'replace')
    return folder


def load_config():
    """Overlay an optional local file. Never write to the user's settings."""
    defaults = _validate_config(_parse_config(DEFAULT_JSON))
    try:
        with open(_config_path('marks-of-excellence-calculator.jsonc'), 'rb') as stream:
            raw = stream.read(65537)
        if len(raw) > 65536:
            raise ValueError('file exceeds 64 KiB')
        overrides = _parse_config(raw)
        data = dict(defaults)
        for key in defaults:
            if key in overrides:
                data[key] = overrides[key]
        return _validate_config(data)
    except (IOError, OSError) as exc:
        if exc.errno != 2:
            _warn('Cannot read local config. Using packaged settings.')
    except (KeyError, ValueError, TypeError, OverflowError, RuntimeError):
        _warn('Invalid local config. Using packaged settings.')
    return defaults


# What the game itself sets: dragged places and the settings behind the card's wheel.
SAVED_KEYS = ('garagePosition', 'battlePosition', 'transparency', 'garageAlwaysOpen', 'theme')
# The file that holds them, and its former name: read while the new one is missing, so nothing
# set before is lost. The next save writes the new one.
_SAVED = ('display.json', 'positions.json')


def _read_saved():
    for name in _SAVED:
        try:
            with open(_config_path(name), 'rb') as stream:
                return stream.read(4096)
        except (IOError, OSError) as exc:
            if exc.errno != 2 or name == _SAVED[-1]:
                raise


def load_saved(cfg):
    """Places dragged and settings chosen in the game take precedence over config.jsonc. Returns
    the config and the keys taken from display.json."""
    try:
        saved = json.loads(_read_saved().decode('utf-8-sig'))
        data = dict(cfg)
        keys = set(key for key in SAVED_KEYS if key in saved)
        for key in keys:
            data[key] = saved[key]
        return _validate_config(data), keys
    except (IOError, OSError) as exc:
        if exc.errno != 2:
            _warn('Cannot read saved settings.')
    except (KeyError, ValueError, TypeError, OverflowError, RuntimeError):
        _warn('Invalid saved settings. Using config values.')
    return cfg, set()


def save_saved(cfg, keys):
    """Writes only what was set in the game: the other keys keep following config.jsonc."""
    path = _config_path(_SAVED[0])
    try:
        os.makedirs(os.path.dirname(path))
    except OSError:
        pass  # The folder usually exists already; open() reports real problems.
    try:
        with open(path, 'wb') as stream:
            data = dict((key, cfg[key]) for key in keys)
            stream.write(json.dumps(data).encode('utf-8'))
    except (IOError, OSError) as exc:
        _warn(exc)
