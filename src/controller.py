_EVENT_SUMS = {
    BATTLE_EVENT_TYPE.DAMAGE: 'damage',
    BATTLE_EVENT_TYPE.RADIO_ASSIST: 'radio',
    BATTLE_EVENT_TYPE.TRACK_ASSIST: 'track',
    BATTLE_EVENT_TYPE.STUN_ASSIST: 'stun',
}


class Controller(object):
    def __init__(self):
        self.events = []
        self.battle_events = []
        self.lobby_listener = None
        self.banner_shown = False
        # The settings in use, and those of config.jsonc without what was set in the game.
        self.cfg = self.defaults = None
        # Keys set in the game (dragged places, chosen settings), the ones display.json holds.
        self.kept = set()
        self.key = None
        self.items = None
        self.in_battle = False
        self.active = False
        self.pending = None
        self.vehicle = None
        self.team = None
        self.own_id = None
        self.arena_dp = None
        self.sums = None
        # Garage values per intCD, taken in the garage and read again in battle.
        self.snapshots = {}
        # Thresholds per intCD: {percent: damage}, only in memory.
        self.limits = {}
        # Vehicle names per intCD from the garage, for the battle card.
        self.names = {}
        self.fetching = False
        self.fetched_at = self.requested_at = float('-inf')
        self.panel = Panel(self.moved, self.chosen)
        # Last scene and its config key ('garagePosition' or 'battlePosition'), kept while hidden.
        self.shown = None
        self.hidden = False
        # The lobby shows another page than the garage: battle results, research and so on.
        self.elsewhere = False
        # The lobby's route event the mod listens to. The client starts it anew with every lobby.
        self.route = None
        # A window lies above the lobby: the menu, the settings, a dialog.
        self.covered = False
        # The client's windows manager the mod listens to.
        self.windows = None
        # The mod's function in front of the client's GUI.handleKeyEvent, and that one.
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
        """Asks the card about a mouse button before the client's interface gets it. The client
        hands every mouse button to its whole interface first (GUI.handleKeyEvent in game.py),
        and there the lobby took a click on the card as well: what lay behind the card was
        clicked with it (seen in the game). The client has no place to register for that, so
        the mod puts its own function in front of the client's."""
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
            # Without it the card shows but takes no clicks.
            _warn(exc)

    def unguard_clicks(self):
        if self.clicks is not None:
            (handle, client), self.clicks = self.clicks, None
            try:
                # A function another mod put in front of this one stays there. This one then
                # only passes on: without a card on screen it keeps no button.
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
        # Until the API answers, the thresholds the build packed in (mastery_fallback.json).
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
        """Follows the page the lobby shows, as the client's own garage widgets do
        (gui/impl/lobby/user_missions/hangar_widget/overlap_ctrl.py)."""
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
        """Follows the windows above the lobby, such as the menu and the settings."""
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
            # The layers of the client's own rule for a window above the garage (the help layout
            # in gui/Scaleform/daapi/view/lobby/hangar/Hangar.py), without the one of the windows
            # that float beside the card, such as a chat.
            layers = (WindowLayer.TOP_SUB_VIEW, WindowLayer.FULLSCREEN_WINDOW,
                      WindowLayer.TOP_WINDOW, WindowLayer.OVERLAY)

            def covers(window):
                if (window.typeFlag in (WindowFlags.TOOLTIP, WindowFlags.CONTEXT_MENU)
                        or window.layer not in layers):
                    return False
                # The client reports a new window while it is still being built: asked for its
                # status then, it fails, and the client only prints that (seen in the game). So
                # the reported window has the reported status, and one that cannot tell has none.
                state = (status if window.uniqueID == window_id
                         else getattr(window, 'windowStatus', None))
                return state in (WindowStatus.LOADING, WindowStatus.LOADED)

            above = self.windows.findWindows(covers)
            names = '%r' % (above,)
        except Exception as exc:
            # A question the client fails to answer is not asked again: the card then stands
            # under every window.
            self.unwatch_windows()
            above, names = [], 'unknown'
            _warn(exc)
        if bool(above) != self.covered:
            self.covered = bool(above)
            _log('info', 'Windows above the lobby: %s' % names)
            # The battle card does not ask for them.
            if self.shown is not None and self.shown[1] == 'garagePosition':
                self.show(*self.shown)

    # Takes the lobby event like the other mods: test_build_options.py calls it that way.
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
        """Store the selected vehicle's dossier values and show them in the garage."""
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
                    record = descr['achievements']
                    self.snapshots[item.intCD] = (int(record['movingAvgDamage']),
                                                  record['damageRating'] / 100.0,
                                                  int(record['marksOnGun']))
                snapshot = self.snapshots.get(item.intCD)
            name = item.userName
            if isinstance(name, bytes):
                name = name.decode('utf-8', 'replace')
            self.names[item.intCD] = name
            _log('info', 'Garage: vehicle %s, tier %s, garage values %s, thresholds %s'
                 % (item.intCD, item.level, snapshot is not None, item.intCD in self.limits))
            # Below tier V and without dossier values there is nothing to show.
            self.show(None if snapshot is None else garage_scene(
                _lang(), name, item.level, snapshot, self.limits.get(item.intCD), self.folder),
                'garagePosition')
        except Exception as exc:
            _warn(exc)

    def show(self, scene, place=None):
        self.shown = (scene, place) if scene is not None else None
        # The garage card stands only in the garage itself: not on the lobby's other pages and
        # not under a window such as the menu.
        if (self.shown is None or self.hidden
                or place == 'garagePosition' and (self.elsewhere or self.covered)):
            self.panel.hide()
        else:
            # The settings behind the garage card's wheel hold for both cards.
            self.panel.show(dict(scene, transparency=self.cfg['transparency'],
                                 garageAlwaysOpen=self.cfg['garageAlwaysOpen'],
                                 theme=self.cfg['theme']), self.cfg[place])

    def moved(self, place):
        key = self.shown[1]
        self.cfg[key] = [round(place[0], 4), round(place[1], 4)]
        self.kept.add(key)
        save_saved(self.cfg, self.kept)
        _log('info', 'Panel moved: %s %r' % (key, self.cfg[key]))

    def chosen(self, key, value):
        """A setting from the card's wheel: kept like a dragged place, and the card shown anew.
        "reset" drops all that was set in the game, the places too."""
        key = str(key)
        if key == 'reset':
            # The card stands as at the first start: at its place from config.jsonc and folded,
            # unless always open there.
            self.cfg, self.kept, self.panel.open = dict(self.defaults), set(), False
        else:
            if key == 'transparency':
                value = int(float(value))
            elif key == 'garageAlwaysOpen':
                # The film has folded or unfolded the card already and said so ("moe.open").
                value = value in (True, 'true')
            elif key == 'theme':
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
            player = BigWorld.player()
            arena = player.arena
            if arena.guiType not in (ARENA_GUI_TYPE.RANDOM, ARENA_GUI_TYPE.MAPBOX):
                _log('info', 'Battle inactive: arena type %s' % arena.guiType)
                return
            provider = dependency.instance(IBattleSessionProvider)
            self.arena_dp = provider.getArenaDP()
            info = self.arena_dp.getVehicleInfo()
            if info.vehicleType.level < MIN_LEVEL:
                _log('info', 'Battle inactive: tier %s' % info.vehicleType.level)
                return
            self.vehicle = info.vehicleType.compactDescr
            self.team = info.team
            self.own_id = player.playerVehicleID
            self.sums = dict.fromkeys(('damage', 'team', 'radio', 'track', 'stun'), 0)
            # The client forwards battle events here only while the own vehicle is observed.
            for event, listener in ((provider.shared.feedback.onPlayerFeedbackReceived,
                                     self.on_feedback),
                                    (arena.onVehicleHealthChanged, self.on_health)):
                event += listener
                self.battle_events.append((event, listener))
            self.active = True
            _log('info', 'Battle active: vehicle %s, garage values %s, thresholds %s'
                 % (self.vehicle, self.vehicle in self.snapshots, self.vehicle in self.limits))
            self.update()
        except Exception as exc:
            self.stop()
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

    def on_health(self, vehicle_id, attacker_id, damage, *args):
        try:
            if attacker_id != self.own_id or vehicle_id == attacker_id:
                return
            if self.arena_dp.getVehicleInfo(vehicle_id).team != self.team:
                return
            self.sums['team'] += max(0, damage)
            self.schedule()
        except Exception as exc:
            self.stop()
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
                    return
            _log('info', 'No thresholds from source %d (HTTP %s)'
                 % (index + 1, response.responseCode))
        except Exception as exc:
            _log('info', 'Invalid thresholds from source %d: %r' % (index + 1, exc))
        self.next_source(index, realm)

    def next_source(self, index, realm):
        if index + 1 < len(self.cfg['thresholdUrls']):
            self.fetch(index + 1, realm)
