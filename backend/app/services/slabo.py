def load():
    raise NotImplementedError


def run(action):
    try:
        action()
    except Exception:
        pass