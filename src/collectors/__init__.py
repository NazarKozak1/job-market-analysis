# src/collectors/__init__.py
from .djinni import DjinniCollector
from .remoteok import RemoteokCollector
from .jooble import JoobleCollector

__all__ = ["DjinniCollector", "RemoteokCollector", "JoobleCollector"]