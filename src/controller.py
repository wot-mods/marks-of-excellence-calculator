_EVENT_SUMS = {
    BATTLE_EVENT_TYPE.DAMAGE: 'damage',
    BATTLE_EVENT_TYPE.RADIO_ASSIST: 'radio',
    BATTLE_EVENT_TYPE.TRACK_ASSIST: 'track',
    BATTLE_EVENT_TYPE.STUN_ASSIST: 'stun',
}


def _text(value):
    return value.decode('utf-8', 'replace') if isinstance(value, bytes) else value


def _snapshot(dossier):
    record = dossier['achievements']
    return (int(record['movingAvgDamage']), record['damageRating'] / 100.0,
            int(record['marksOnGun']))


class Controller(object):
    def __init__(self):
        self.events = []
        self.battle_events = []
        self.lobby_listener = None
        self.banner_shown = False
        self.cfg = self.defaults = None
        self.kept = set()
        self.key = None
        self.items = None
        self.in_battle = False
        self.active = False
        self.pending = None
        self.vehicle = None
        self.sums = None
        self.snapshots = {}
        self.limits = {}
        self.names = {}
        self.fetching = False
        self.fetched_at = self.requested_at = float('-inf')
        self.panel = Panel(self.moved, self.chosen)
        self.shown = None
        self.hidden = False
        self.elsewhere = False
        # The client starts the lobby's state machine anew with every lobby.
        self.route = None
        self.covered = False
        self.windows = None
        self.clicks = None

    def subscribe(self):
        self.defaults = load_config()
        self.cfg, self.kept = load_saved(dict(self.defaults))
        self.folder = _data_folder()
        _configure_logging(self.cfg)
        self.key = _key(self.cfg['infoKey'], 'KEY_NUMPAD3')
        self.items = dependency.instance(IItemsCache)
        for event, listener in (
                (g_playerEvents.onAccountBecomeNonPlayer, self.leave_garage),
                (g_playerEvents.onAvatarReady, self.start),
                (g_playerEvents.onAvatarBecomeNonPlayer, self.leave),
                (g_playerEvents.onDisconnected, self.leave),
                (InputHandler.g_instance.onKeyDown, self.key_down),
                (g_currentVehicle.onChanged, self.remember),
                (self.items.onSyncCompleted, self.remember)):
            event += listener
            self.events.append((event, listener))

        try:
            from gui.shared import events, g_eventBus
            key = events.GUICommonEvent.LOBBY_VIEW_LOADED
            g_eventBus.addListener(key, self.on_lobby)
            self.lobby_listener = (g_eventBus, key)
        except Exception as exc:
            _warn(exc)
        self.guard_clicks()

    def guard_clicks(self):
        """The client hands every mouse button to its whole interface first, so the lobby clicked
        what lay behind the card too. It has no place to register for that."""
        self.unguard_clicks()
        try:
            client = GUI.handleKeyEvent

            def handle(event):
                try:
                    if event.isMouseButton() and self.panel.mouse(event):
                        return True
                except Exception as exc:
                    # The client's input must go on: the button goes to the client instead.
                    _once(('mouse', type(exc)), 'error', '%r' % (exc,))
                return client(event)

            GUI.handleKeyEvent = handle
            self.clicks = (handle, client)
        except Exception as exc:
            _warn(exc)

    def unguard_clicks(self):
        if self.clicks is not None:
            (handle, client), self.clicks = self.clicks, None
            try:
                # A function another mod put in front later stays; ours then only passes on.
                if GUI.handleKeyEvent is handle:
                    GUI.handleKeyEvent = client
            except Exception as exc:
                _warn(exc)

    def on_lobby(self, event):
        # Back in the garage, whatever order logout and disconnect came in.
        self.in_battle = False
        self.watch_route()
        self.watch_windows()
        self.show_banner()
        self.use_fallback()
        self.remember()
        self.request_limits()

    def use_fallback(self):
        if self.limits:
            return
        try:
            realm = API_REALMS.get(CURRENT_REALM)
            self.limits = fallback_thresholds(realm) if realm else {}
            if self.limits:
                _log('info', 'Fallback thresholds for %d vehicles' % len(self.limits))
        except Exception as exc:
            _warn(exc)

    def watch_route(self):
        self.unwatch_route()
        try:
            from gui.Scaleform.lobby_entry import getLobbyStateMachine
            machine = getLobbyStateMachine()
            machine.onVisibleRouteChanged += self.on_route
            self.route = machine.onVisibleRouteChanged
            self.on_route(machine.visibleRouteInfo)
        except Exception as exc:
            # Without the client's state machine the card stands on every page of the lobby.
            self.elsewhere = False
            _warn(exc)

    def unwatch_route(self):
        if self.route is not None:
            route, self.route = self.route, None
            try:
                route -= self.on_route
            except Exception as exc:
                _warn(exc)

    def on_route(self, info, *args):
        # Listener of a client event that passes errors on to the client: never raise.
        try:
            from gui.lobby_state_machine.states import isHangarState
            # No page yet (the lobby is still loading) is not the garage either.
            self.elsewhere = not isHangarState(info.state)
            _log('info', 'Lobby shows %r: garage card %s'
                 % (info.state, 'off' if self.elsewhere else 'on'))
            if self.shown is not None:
                self.show(*self.shown)
        except Exception as exc:
            self.elsewhere = False
            _warn(exc)

    def watch_windows(self):
        self.unwatch_windows()
        try:
            from skeletons.gui.impl import IGuiLoader
            windows = dependency.instance(IGuiLoader).windowsManager
            windows.onWindowStatusChanged += self.on_window
            self.windows = windows
            self.on_window()
        except Exception as exc:
            # Without the client's windows manager the card stands under every window.
            self.covered = False
            _warn(exc)

    def unwatch_windows(self):
        if self.windows is not None:
            windows, self.windows = self.windows, None
            try:
                windows.onWindowStatusChanged -= self.on_window
            except Exception as exc:
                _warn(exc)

    def on_window(self, window_id=None, status=None, *args):
        # Listener of a client event that passes errors on to the client: never raise.
        try:
            from frameworks.wulf import WindowFlags, WindowLayer, WindowStatus
            # The client's rule for a covered garage (Hangar.py), without the floating WINDOW layer.
            layers = (WindowLayer.TOP_SUB_VIEW, WindowLayer.FULLSCREEN_WINDOW,
                      WindowLayer.TOP_WINDOW, WindowLayer.OVERLAY)

            def covers(window):
                if (window.typeFlag in (WindowFlags.TOOLTIP, WindowFlags.CONTEXT_MENU)
                        or window.layer not in layers):
                    return False
                # A new window is reported while still being built, when asking its status fails:
                # it has the reported status, and one that cannot tell has none.
                state = (status if window.uniqueID == window_id
                         else getattr(window, 'windowStatus', None))
                return state in (WindowStatus.LOADING, WindowStatus.LOADED)

            above = self.windows.findWindows(covers)
            names = '%r' % (above,)
        except Exception as exc:
            # Not asked again after a failure: the card then stands under every window.
            self.unwatch_windows()
            above, names = [], 'unknown'
            _warn(exc)
        if bool(above) != self.covered:
            self.covered = bool(above)
            _log('info', 'Windows above the lobby: %s' % names)
            if self.shown is not None and self.shown[1] == 'garagePosition':
                self.show(*self.shown)

    # test_build_options.py passes the lobby event.
    def show_banner(self, *args):
        if self.banner_shown:
            return
        try:
            from gui import SystemMessages
            message = ('<font size="16" color="#00b034">%s</font>'
                       '<font size="14" color="#F5DEB3"><tab><tab><b> ver. </b></font>'
                       '<font size="16" color="#00F5FF">%s</font>'
                       '<br><font size="15" color="#FFFF00">WG client up to %s</font>'
                       % (u'@MOD_NAME@', __version__, WG_CLIENT_SERIES))
            SystemMessages.pushMessage(message, SystemMessages.SM_TYPE.GameGreeting)
            self.banner_shown = True
            print('[Marks of Excellence Calculator] greeting delivered: '
                  'marks-of-excellence-calculator %s' % __version__)
        except Exception as exc:
            _warn(exc)

    def close(self):
        if self.lobby_listener is not None:
            bus, key = self.lobby_listener
            self.lobby_listener = None
            try:
                bus.removeListener(key, self.on_lobby)
            except Exception as exc:
                _warn(exc)
        self.unwatch_route()
        self.unwatch_windows()
        self.unguard_clicks()
        self.leave()
        while self.events:
            event, listener = self.events.pop()
            try:
                event -= listener
            except Exception as exc:
                _warn(exc)

    def remember(self, *args):
        if self.in_battle:
            return
        try:
            item = g_currentVehicle.item
            if item is None:
                self.show(None)
                return
            snapshot = None
            if item.level >= MIN_LEVEL:
                descr = self.items.items.getVehicleDossier(item.intCD).getDossierDescr()
                if descr is not None:
                    self.snapshots[item.intCD] = _snapshot(descr)
                snapshot = self.snapshots.get(item.intCD)
            name = self.names[item.intCD] = _text(item.userName)
            _log('info', 'Garage: vehicle %s, tier %s, garage values %s, thresholds %s'
                 % (item.intCD, item.level, snapshot is not None, item.intCD in self.limits))
            self.show(None if snapshot is None else garage_scene(
                _lang(), name, snapshot, self.limits.get(item.intCD), self.folder),
                'garagePosition')
        except Exception as exc:
            _warn(exc)

    def show(self, scene, place=None):
        self.shown = (scene, place) if scene is not None else None
        if (self.shown is None or self.hidden
                or place == 'garagePosition' and (self.elsewhere or self.covered)):
            self.panel.hide()
        else:
            self.panel.show(dict(scene, transparency=self.cfg['transparency'],
                                 garageAlwaysOpen=self.cfg['garageAlwaysOpen'],
                                 theme=self.cfg['theme'], garageView=self.cfg['garageView']),
                            self.cfg[place])

    def moved(self, place):
        key = self.shown[1]
        self.cfg[key] = [round(place[0], 4), round(place[1], 4)]
        self.kept.add(key)
        save_saved(self.cfg, self.kept)
        _log('info', 'Panel moved: %s %r' % (key, self.cfg[key]))

    def chosen(self, key, value):
        key = str(key)
        if key == 'reset':
            self.cfg, self.kept, self.panel.open = dict(self.defaults), set(), False
        else:
            if key == 'transparency':
                value = int(float(value))
            elif key == 'garageAlwaysOpen':
                # The film has folded or unfolded the card already and said so ("moe.open").
                value = value in (True, 'true')
            elif key in ('theme', 'garageView'):
                value = str(value)
            else:
                raise ValueError(key)
            cfg = dict(self.cfg)
            cfg[key] = value
            self.cfg = _validate_config(cfg)
            self.kept.add(key)
        save_saved(self.cfg, self.kept)
        _log('info', 'Setting chosen: %s %r' % (key, value))
        if self.shown is not None:
            self.show(*self.shown)

    def key_down(self, event):
        # Passive listener. Always return None, even for a matching key.
        try:
            if event.key != self.key or event.isRepeatedEvent():
                return
            self.hidden = not self.hidden
            _log('info', 'Panel %s by key' % ('hidden' if self.hidden else 'shown'))
            if self.shown is not None:
                self.show(*self.shown)
        except Exception as exc:
            _warn(exc)

    def start(self, *args):
        self.stop()
        self.in_battle = True
        try:
            if BattleReplay.isPlaying():
                _log('info', 'Battle inactive: replay')
                return
            arena = BigWorld.player().arena
            if arena.guiType not in (ARENA_GUI_TYPE.RANDOM, ARENA_GUI_TYPE.MAPBOX):
                _log('info', 'Battle inactive: arena type %s' % arena.guiType)
                return
            provider = dependency.instance(IBattleSessionProvider)
            info = provider.getArenaDP().getVehicleInfo()
            if info.vehicleType.level < MIN_LEVEL:
                _log('info', 'Battle inactive: tier %s' % info.vehicleType.level)
                return
            self.vehicle = info.vehicleType.compactDescr
            self.names.setdefault(self.vehicle, _text(info.vehicleType.name))
            # A client restarted during a battle joins it without loading the garage.
            if self.vehicle not in self.snapshots:
                self.recall()
            if not self.limits:
                self.use_fallback()
                self.request_limits()
            self.sums = dict.fromkeys(('damage', 'radio', 'track', 'stun'), 0)
            feedback = provider.shared.feedback
            for event, listener in (
                    (feedback.onPlayerFeedbackReceived, self.on_feedback),
                    (feedback.onPlayerSummaryFeedbackReceived, self.on_totals)):
                event += listener
                self.battle_events.append((event, listener))
            from gui.battle_control.battle_constants import FEEDBACK_EVENT_ID
            # After a reconnect the client can have the totals before the battle is ready.
            totals = feedback.getCachedEvent(FEEDBACK_EVENT_ID.DAMAGE_LOG_SUMMARY)
            if totals is not None:
                self.on_totals(totals)
            self.active = True
            _log('info', 'Battle active: vehicle %s, garage values %s, thresholds %s'
                 % (self.vehicle, self.vehicle in self.snapshots, self.vehicle in self.limits))
            self.update()
        except Exception as exc:
            self.stop()
            _warn(exc)

    def recall(self):
        """Garage values from the dossiers the client keeps on disk: in battle IItemsCache is
        empty and DossierCache.get() refuses, so only its private dict is left."""
        try:
            import Account
            from constants import DOSSIER_TYPE
            from dossiers2.custom.builders import getVehicleDossierDescr
            cache = Account.g_accountRepository.dossierCache._DossierCache__cache
            entry = cache.get((DOSSIER_TYPE.VEHICLE, self.vehicle))
            if entry is not None:
                self.snapshots[self.vehicle] = _snapshot(getVehicleDossierDescr(entry[1]))
        except Exception as exc:
            _warn(exc)

    def leave_garage(self, *args):
        # The panel would otherwise stay on the loading screen. in_battle means "outside the garage".
        self.in_battle = True
        self.show(None)

    def leave(self, *args):
        self.in_battle = False
        self.stop()

    def stop(self, *args):
        self.active = False
        self.show(None)
        if self.pending is not None:
            try:
                BigWorld.cancelCallback(self.pending)
            except Exception as exc:
                _warn(exc)
            self.pending = None
        while self.battle_events:
            event, listener = self.battle_events.pop()
            try:
                event -= listener
            except Exception as exc:
                _warn(exc)

    def on_feedback(self, events, *args):
        try:
            changed = False
            for event in events:
                name = _EVENT_SUMS.get(getattr(event, 'getBattleEventType', lambda: None)())
                extra = event.getExtra() if name else None
                if extra is None:
                    continue
                if name == 'damage' and not (extra.isShot() or extra.isRam() or extra.isFire()):
                    continue
                self.sums[name] += extra.getDamage()
                changed = True
            if changed:
                self.schedule()
        except Exception as exc:
            self.stop()
            _warn(exc)

    def on_totals(self, event, *args):
        try:
            # The event's getters give radio and track assist only as one sum.
            self.sums = {'damage': event.getTotalDamage(), 'stun': event.getTotalStunDamage(),
                         'radio': event._BattleSummaryFeedbackEvent__radioAssistDamage,
                         'track': event._BattleSummaryFeedbackEvent__trackAssistDamage}
            _log('info', 'Battle totals from the client: %r' % (self.sums,))
            self.schedule()
        except Exception as exc:
            _warn(exc)

    def schedule(self):
        # Collect bursts (fire, several assists) into one update per second.
        if self.pending is None:
            self.pending = BigWorld.callback(1.0, self.flush)

    def flush(self):
        self.pending = None
        try:
            if self.active:
                self.update()
        except Exception as exc:
            self.stop()
            _warn(exc)

    def update(self):
        self.show(battle_scene(_lang(), self.names.get(self.vehicle, u''), self.sums,
                               self.snapshots.get(self.vehicle), self.limits.get(self.vehicle)),
                  'battlePosition')

    def request_limits(self):
        try:
            urls = self.cfg['thresholdUrls']
            realm = API_REALMS.get(CURRENT_REALM)
            now = BigWorld.time()
            # A chain whose answer never came counts as finished after all timeouts.
            busy = self.fetching and now - self.requested_at < LIMITS_TIMEOUT * (len(urls) + 1)
            if (not urls or not self.cfg['applicationId'] or realm is None or busy
                    or now - self.fetched_at < LIMITS_LIFETIME
                    or now - self.requested_at < LIMITS_INTERVAL):
                return
            self.requested_at = now
            self.fetch(0, realm)
        except Exception as exc:
            _warn(exc)

    def fetch(self, index, realm):
        try:
            # The validated URL is ASCII; Python 2 json gives unicode, the client wants str.
            url = str(self.cfg['thresholdUrls'][index].replace('{realm}', realm)
                      .replace('{applicationId}', _plain_id(self.cfg['applicationId'])))
            self.fetching = True
            BigWorld.fetchURL(url, lambda response: self.on_limits(response, index, realm),
                              (), LIMITS_TIMEOUT, 'GET')
        except Exception as exc:
            self.fetching = False
            _warn(exc)
            self.next_source(index, realm)

    def on_limits(self, response, index, realm):
        self.fetching = False
        if not self.events:
            return
        try:
            if response.responseCode in LIMITS_STATUS:
                limits = parse_thresholds(response.body)
                if limits:
                    # The API's values win; a vehicle it leaves out keeps the fallback's.
                    self.limits.update(limits)
                    self.fetched_at = BigWorld.time()
                    _log('info', 'Thresholds for %d vehicles from source %d'
                         % (len(limits), index + 1))
                    self.remember()
                    if self.active:
                        self.schedule()
                    return
            _log('info', 'No thresholds from source %d (HTTP %s)'
                 % (index + 1, response.responseCode))
        except Exception as exc:
            _log('info', 'Invalid thresholds from source %d: %r' % (index + 1, exc))
        self.next_source(index, realm)

    def next_source(self, index, realm):
        if index + 1 < len(self.cfg['thresholdUrls']):
            self.fetch(index + 1, realm)
