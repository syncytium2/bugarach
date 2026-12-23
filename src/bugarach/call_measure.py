"""Renamed: :mod:`bugarach.event_width_and_strength` (Tony, 2026-12-22, "names a human can recognize").

The old name stays importable because ADR-0010, the glossary, and the September reviews and
handoffs cite ``bugarach.call_measure``. New code imports the new name. The runner is now
``tools/measure_event_width_and_strength.py`` (was ``tools/measure_calls.py``).
"""
from bugarach.event_width_and_strength import *  # noqa: F401,F403
from bugarach.event_width_and_strength import (  # noqa: F401
    DEFAULTS, CallMeasure, call_center, defaults_for, measure_call,
)
