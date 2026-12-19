import BigWorld
import BattleReplay
import GUI
import Keys
from BattleFeedbackCommon import BATTLE_EVENT_TYPE
from CurrentVehicle import g_currentVehicle
from PlayerEvents import g_playerEvents
from constants import ARENA_GUI_TYPE, CURRENT_REALM
from gui import InputHandler
from helpers import dependency, getClientLanguage, getShortClientVersion
from skeletons.gui.battle_session import IBattleSessionProvider
from skeletons.gui.shared import IItemsCache

__version__ = '@MOD_VERSION@'
WG_CLIENT_SERIES = '@WG_CLIENT_SERIES@'
_PREFIX = '[Marks of Excellence Calculator]'


def _supported_client(version):
    pattern = r'^(?:v\.)?%s(?:\.\d+)?$' % re.escape(WG_CLIENT_SERIES)
    return bool(version and re.match(pattern, version.strip()))


_LEVELS = {'error': 0, 'info': 1}
_log_cfg = {'logLevel': 'error'}


def _configure_logging(cfg):
    _log_cfg['logLevel'] = cfg.get('logLevel', 'error')


def _log(level, msg):
    if _LEVELS[level] > _LEVELS.get(_log_cfg['logLevel'], 0):
        return
    print('%s[%s] %s' % (_PREFIX, level, msg))


def _warn(error):
    _log('error', '%r' % (error,))


def _lang():
    try:
        return 'de' if (getClientLanguage() or '').lower().startswith('de') else 'en'
    except Exception:
        return 'en'


_notes = set()


def _once(key, level, msg):
    if key not in _notes:
        _notes.add(key)
        _log(level, msg)


# A path below the client's gui/flash.
_SWF = 'marks-of-excellence-calculator/card.swf'
_CARDS = {'garage': (320, 366), 'battle': (236, 145)}
# As FOLDED, LIST and SETTINGS in card/Card.hx; the help's height comes as infoHigh.
_FOLDED = 195
_LIST = 326
_SETTINGS = 306
# In front of the garage (0.5) and the battle (0.1), behind the bots menu (0.05).
_DEPTH = 0.08
# Width per size index at scale 1: MAP_SIZE in the client's battle.swf plus an 18 px frame.
_MINIMAP = (228, 278, 328, 408, 508, 628)
_GAP = 6


def _interface_scale():
    try:
        from skeletons.account_helpers.settings_core import ISettingsCore
        scale = float(dependency.instance(ISettingsCore).interfaceScale.get() or 1.0)
    except Exception:
        return 1.0
    return scale if scale > 0 else 1.0


def _minimap_size():
    """The client writes the size it shows back to this setting, also a smaller one than chosen."""
    try:
        from skeletons.account_helpers.settings_core import ISettingsCore
        index = dependency.instance(ISettingsCore).getSetting('minimapSize')
        return min(max(int(index), 0), len(_MINIMAP) - 1)
    except Exception as exc:
        # The largest minimap: the card stands beside the minimap, never on it.
        _once(('minimap', type(exc)), 'error', '%r' % (exc,))
        return len(_MINIMAP) - 1


def _view():
    return tuple(GUI.screenResolution()[:2]) + (_interface_scale(),)


def _cursor():
    # The cursor comes in clip space: -1 to 1 from left to right and from bottom to top.
    x, y = GUI.mcursor().position
    return (x + 1) / 2.0, (1 - y) / 2.0


class Panel(object):
    """The client draws a film from the screen's top left corner wherever its component is: the
    card's place goes into the film in screen pixels."""

    def __init__(self, on_moved, on_set):
        self.on_moved, self.on_set = on_moved, on_set
        self.scene = self.flash = self.card = None
        self.payload = self.sent = None
        self.waiting = 0
        self.timer = self.grab = None
        self.wanted = self.place = (0.0, 0.0)
        self.minimap = 0
        self.spot = self.put = None
        self.view = None
        self.size = (0, 0)
        self.held = False
        self.open, self.settings = False, 0
        self.caught = set()
        self.pressed = None

    def show(self, scene, place):
        try:
            if self.grab is None:
                self.wanted = None if place is None else (place[0], place[1])
            self.scene = scene
            if scene.get('garageAlwaysOpen'):
                self.open = True
            if self.flash is None:
                self.build()
            self.layout()
            if self.timer is None:
                # A button already held (a camera turn, a shot) must not start a drag.
                self.held = BigWorld.isKeyDown(Keys.KEY_LEFTMOUSE)
                self.timer = BigWorld.callback(0.1, self.tick)
                _once('shown', 'info', 'Panel shown')
        except Exception as exc:
            self.hide()
            _once(type(exc), 'error', '%r' % (exc,))

    def build(self):
        import SCALEFORM
        from gui.Scaleform.flash_wrapper import Flash, InputKeyMode
        flash = Flash(_SWF)
        try:
            component = flash.component
            # No input, like the client's crosshair: clicks come through mouse().
            component.wg_inputKeyMode = InputKeyMode.NO_HANDLE
            component.focus = component.moveFocus = False
            # Only the depth is ours, set before active() adds the film, as the client does: set
            # later, the card stays behind the battle interface.
            component.position.z = _DEPTH
            flash.movie.backgroundAlpha = 0.0
            flash.movie.scaleMode = SCALEFORM.eMovieScaleMode.NO_SCALE
            flash.addExternalCallback('moe.error', self.film_error)
            flash.addExternalCallback('moe.open', self.opened)
            flash.addExternalCallback('moe.set', self.chosen)
            flash.addExternalCallback('moe.settings', self.viewed)
            flash.active(True)
        except Exception as exc:
            try:
                flash.close()
            except Exception:
                pass  # The first error is the one to report.
            raise exc
        self.flash, self.card, self.sent, self.put, self.waiting = flash, None, None, None, 0
        # A new film shows the card's values.
        self.settings = 0

    def layout(self):
        width, height, scale = self.view = _view()
        self.minimap = _minimap_size()
        card = _CARDS[self.scene['card']]
        self.size = (card[0] * scale, card[1] * scale)
        self.payload = self.data()
        self.fit()
        self.send()

    def data(self):
        return json.dumps(dict(self.scene, scale=self.view[2], open=self.open), sort_keys=True,
                          separators=(',', ':'))

    def fit(self):
        width, height, scale = self.view
        wanted = self.wanted
        if wanted is None:
            gap = _GAP * scale
            wanted = ((width - _MINIMAP[self.minimap] * scale - gap) / float(width),
                      (height - gap - self.size[1] / 2.0) / float(height))
        # One larger than the screen keeps its middle or right edge on it.
        right, half = self.size[0] / float(width), self.size[1] / 2.0 / height
        self.place = (min(max(wanted[0], min(right, 1.0)), 1.0),
                      min(max(wanted[1], min(half, 0.5)), max(1.0 - half, 0.5)))
        self.spot = (int(_round(self.place[0] * width - self.size[0])),
                     int(_round(self.place[1] * height - self.size[1] / 2.0)))

    def send(self):
        if self.payload == self.sent and self.spot == self.put:
            return
        if self.card is None:
            self.card = getattr(getattr(self.flash.movie, 'root', None), 'card', None) or None
            if self.card is None:
                return  # Not ready yet: tick() tries again.
            _once('ready', 'info', 'Card film ready')
        if self.spot != self.put:
            self.card.moveTo(self.spot[0], self.spot[1])
            self.put = self.spot
        if self.payload != self.sent:
            self.card.setData(self.payload)
            self.sent = self.payload

    def film_error(self, *args):
        _once('film %r' % (args,), 'error', 'Card film: %r' % (args,))

    def opened(self, *args):
        # The film has this state already, so it is not sent again. No value: the other state.
        current = self.payload == self.sent
        self.open = args[0] in (True, 'true') if args else not self.open
        self.payload = self.data()
        if current:
            self.sent = self.payload

    def viewed(self, *args):
        shown = args[0] in (True, 'true') if args else not self.settings
        info = args[1:] and args[1] in (True, 'true')
        self.settings = (self.scene['infoHigh'] if info else _SETTINGS) if shown else 0

    def chosen(self, *args):
        try:
            self.on_set(*args)
        except Exception as exc:
            _once(type(exc), 'error', '%r' % (exc,))

    def hit(self, x, y):
        width, height, scale = self.view
        top = self.place[1] - self.size[1] / 2.0 / height
        # The card stands where the taller one with tiles would, so the list does not move it.
        shown = self.size[1]
        if self.scene['card'] == 'garage' and (self.settings or not self.open):
            shown = (self.settings or _FOLDED) * scale
        elif self.scene['card'] == 'garage' and self.scene['garageView'] == 'list':
            shown = _LIST * scale
        return (self.place[0] - self.size[0] / float(width) <= x <= self.place[0]
                and top <= y <= top + shown / height)

    def pointing(self):
        cursor = GUI.mcursor()
        return bool(cursor.visible and cursor.active)

    def movable(self):
        return bool(BigWorld.isKeyDown(Keys.KEY_LCONTROL)
                    or BigWorld.isKeyDown(Keys.KEY_RCONTROL)) and self.pointing()

    def covers(self, x, y):
        # The battle card takes no clicks: they could be shots.
        return (self.card is not None and self.scene['card'] == 'garage' and self.pointing()
                and self.hit(x, y))

    def mouse(self, event):
        """True keeps the button from the client: nothing behind the card is clicked with it, and
        a press beside the card still ends with the client."""
        key = event.key
        if event.isRepeatedEvent():
            return key in self.caught
        x, y = _cursor()
        if event.isKeyDown():
            self.caught.discard(key)
            if not self.covers(x, y):
                return False
            self.caught.add(key)
            if key == Keys.KEY_LEFTMOUSE:
                self.pressed = self.spot
            return True
        if key not in self.caught:
            return False
        self.caught.discard(key)
        if key == Keys.KEY_LEFTMOUSE and self.pressed == self.spot and self.covers(x, y):
            width, height, scale = self.view
            self.card.click((x * width - self.spot[0]) / scale, (y * height - self.spot[1]) / scale)
        return True

    def tick(self):
        self.timer = None
        try:
            held = BigWorld.isKeyDown(Keys.KEY_LEFTMOUSE)
            x, y = _cursor()
            if self.grab is not None:
                if held:
                    self.wanted = (x + self.grab[0], y + self.grab[1])
                else:
                    grab, self.grab = self.grab, None
                    # Not moved: a click, so the card keeps its place, e.g. beside the minimap.
                    if self.spot != grab[2]:
                        self.on_moved(self.place)
                    else:
                        self.wanted = grab[3]
            elif held and not self.held and self.movable() and self.hit(x, y):
                self.grab = (self.place[0] - x, self.place[1] - y, self.spot, self.wanted)
            self.held = held
            if _view() != self.view or self.wanted is None and _minimap_size() != self.minimap:
                self.layout()
            else:
                if self.grab is not None:
                    self.fit()
                self.send()
            if self.card is None and self.grab is None:
                # A drag ticks every frame and does not count.
                self.waiting += 1
                if self.waiting == 30:
                    _once('waiting', 'error', 'Card film not ready: no root.card in gui/flash/'
                          + _SWF)
        except Exception as exc:
            self.grab = None
            _once(type(exc), 'error', '%r' % (exc,))
        if self.flash is not None:
            self.timer = BigWorld.callback(0.0 if self.grab is not None else 0.1, self.tick)

    def hide(self):
        if self.timer is not None:
            try:
                BigWorld.cancelCallback(self.timer)
            except Exception as exc:
                _warn(exc)
            self.timer = None
        self.grab = None
        flash, self.flash, self.card, self.sent = self.flash, None, None, None
        if flash is not None:
            try:
                flash.close()
            except Exception as exc:
                _warn(exc)


def _key(name, fallback):
    code = getattr(Keys, name, None)
    if not isinstance(code, int) or code < 0:
        _warn('Unknown key %s, using %s' % (name, fallback))
        return getattr(Keys, fallback)
    return code
