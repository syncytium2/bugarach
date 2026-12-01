"""Shared helpers for MATLAB-reference parity tests."""

import re
from pathlib import Path

import numpy as np
import pytest


@pytest.fixture(autouse=True, scope="session")
def _tests_may_run_the_stale_settings():
    """The suite checks plumbing and parity at shipped settings, never reports their calls.

    ADR 2026-12-01-c7e4. ``tests/test_stale_settings_notice.py`` unsets it to test the refusal.
    """
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("BUGARACH_STALE_SETTINGS", "test suite")
        yield


_VIEWER = Path(__file__).resolve().parents[1] / "docs/site/raster_viewer.html"


def locust_suppressed_in_the_browser() -> bool:
    """Does the shipped page hold locust out of this build?

    Read from the artifact rather than from a constant in this suite, so a skip
    can only ever agree with what a user actually gets.

    ⚠ **THIS READ THE WRONG FIELD FOR A WHILE, AND WENT SILENTLY BLIND.** It
    looked for a truthy ``unavailable`` on the registry entry. That was the
    mechanism on 2026-08-29 morning; by the evening the page had moved to a
    ``WITHHELD`` set, because ``unavailable`` draws the row and states a reason
    and Tony asked for the detector to be absent instead — *"withold cicada
    locust entirely … there's no reason for cicada/locust to be present in the
    current webpage."* The helper then reported **not suppressed** while the page
    suppressed it, so every skip it guards would have quietly run against a
    detector with no controls at all: a check that cannot ring, which is the
    failure class this suite files incidents about.

    It reads **both** now. A detector is out of this build if it is in
    ``WITHHELD`` (absent: no option, no tick, no explanation) or carries
    ``unavailable`` (present, disabled, and saying why) — two different answers to
    "not in this build", and a test that exercises the detector wants to skip
    under either.

    The port, its MATLAB parity to 1e-9 and ``bugarach detect`` are untouched;
    what went away is the viewer offering it. Tests are keyed to this rather than
    deleted, so **they come back by themselves the day it does** — the behaviour
    they cover is not knowledge worth re-earning later.
    """
    src = _VIEWER.read_text(encoding="utf-8")

    held = re.search(r"const WITHHELD = new Set\(\[(.*?)\]\)", src, re.S)
    if held and '"cicada"' in held.group(1):
        return True

    entry = re.search(r"\n  cicada: \{(.*?)\n  \},", src, re.S)
    return bool(entry and "unavailable:" in entry.group(1))


def as1d(v):
    """MATLAB jsonencode collapses 1-element arrays to scalars, empties to [],
    and NaN/Inf to null — normalize back to a 1-D float array."""
    if v is None:
        return np.empty(0)
    if not isinstance(v, list):
        v = [v]
    return np.array([np.nan if x is None else x for x in v], dtype=float)


def as2d(v):
    """Normalize a jsonencode'd Kx2 matrix ([] / flat pair / nested lists)."""
    if v is None or v == []:
        return np.empty((0, 2))
    a = np.array(v, dtype=float)
    return a.reshape(1, 2) if a.ndim == 1 else a


def assert_close_naninf(ours, ref, rtol=1e-9, atol=1e-9, err_msg=""):
    """allclose where the reference is finite; where jsonencode nulled a
    NaN/Inf, require ours to be non-finite too."""
    ours = np.asarray(ours, dtype=float)
    assert ours.shape == ref.shape, f"{err_msg}: shape {ours.shape} vs {ref.shape}"
    finite = np.isfinite(ref)
    np.testing.assert_allclose(ours[finite], ref[finite], rtol=rtol, atol=atol,
                               err_msg=err_msg)
    assert not np.isfinite(ours[~finite]).any(), f"{err_msg}: finite vs null"


import pytest  # noqa: E402


@pytest.fixture(scope="module")
def pre_adr_0008_bench():
    """The bench as it was before 2026-09-25: no ADR-0008 floor on a recording or a detector.

    For a test that pins a measurement taken before the floor, or that exercises detector
    mechanics the floor has nothing to do with (a shift, a column mapping). Its numbers are
    pre-ADR-0008 by construction, and a test using this says so by naming it. The floor's own
    tests are in ``tests/test_bench_floor.py``.
    """
    # Module scope, because several of these modules build their recordings in module-scoped
    # fixtures, which a function-scoped patch reaches too late.
    with pytest.MonkeyPatch.context() as mp:
        mp.setenv("BUGARACH_BENCH_FLOOR", "off")
        yield


def _restore_the_stretch(mp):
    """Put the elevated-rate stretch back on every bench's planted recording, as it was until
    ADR-0009 took it off on 2026-09-25: 1200-1500 s, 30 s ramps, each bench's own stretch rate
    (the rate now held by that bench's ``ELEVATED_RATE_RECORDING``). Patched in place, because
    every recording maker reads ``BENCH_RECORDING`` when it is called."""
    from bugarach import bench, bench_combined, bench_slow

    for b in (bench, bench_slow, bench_combined):
        el = b.ELEVATED_RATE_RECORDING
        for k in ("hot_window", "hot_rate_hz", "ramp_sec"):
            mp.setitem(b.BENCH_RECORDING, k, el[k])


@pytest.fixture(scope="module")
def pre_adr_0009_bench():
    """The bench as it was before ADR-0009 decision 1: the elevated-rate stretch inside every
    planted recording (fast, slow, combined).

    For a test that pins a measurement taken on that bench. Its numbers are pre-ADR-0009 by
    construction, and are due for re-measurement on the current bench, not for re-baselining:
    ``docs/todo/2026-09-25-pinned-bench-measurements-predate-adr-0009.md``. The current bench's
    own tests are in ``tests/test_bench_adr_0009.py``. Module scope, like ``pre_adr_0008_bench``;
    for one test in a module that otherwise runs the current bench, use
    ``pre_adr_0009_bench_here``, which cannot leak into the tests after it.
    """
    with pytest.MonkeyPatch.context() as mp:
        _restore_the_stretch(mp)
        yield


@pytest.fixture
def pre_adr_0009_bench_here():
    """``pre_adr_0009_bench`` for a single test."""
    with pytest.MonkeyPatch.context() as mp:
        _restore_the_stretch(mp)
        yield


@pytest.fixture(scope="module")
def pre_adr_0010_bench():
    """The bench spacing as it was the default until 2026-10-07: planted events at least 120 s
    apart (``bench.SPACINGS``' ``"bench"``), and the search's pre-ADR-0010 bracketing.

    The realistic spacing became the default that day (ADR-0010 ruling 2; Tony: *"switch now"*).
    A test that pins the old bench's recordings, or a rule ADR-0010 replaced, names it with this
    rather than being re-baselined (``docs/todo/2026-09-25-make-the-realistic-bench-the-default.md``).
    Module scope, like ``pre_adr_0008_bench``; ``pre_adr_0010_bench_here`` for one test."""
    from bugarach import bench

    with pytest.MonkeyPatch.context() as mp:
        mp.setenv(bench.SPACING_ENV, "bench")
        yield


@pytest.fixture
def pre_adr_0010_bench_here():
    """``pre_adr_0010_bench`` for a single test."""
    from bugarach import bench

    with pytest.MonkeyPatch.context() as mp:
        mp.setenv(bench.SPACING_ENV, "bench")
        yield