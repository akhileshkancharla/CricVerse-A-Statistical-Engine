import json
import logging
import sys


def configure_logging() -> None:
    handler = logging.StreamHandler(sys.stdout)
    handler.setFormatter(logging.Formatter("%(message)s"))
    root = logging.getLogger()
    root.handlers.clear()
    root.addHandler(handler)
    root.setLevel(logging.INFO)


def event(name: str, **fields: object) -> None:
    logging.getLogger("cricverse").info(json.dumps({"event": name, **fields}, default=str))
