_controller = Controller()


def init():
    if _controller.events:
        return
    try:
        version = getShortClientVersion()
        if not _supported_client(version):
            _warn('Unsupported client %s' % version)
            return
        _controller.subscribe()
    except Exception as exc:
        _controller.close()
        _warn(exc)


def fini():
    _controller.close()
