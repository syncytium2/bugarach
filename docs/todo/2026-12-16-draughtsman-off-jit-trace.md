---
status: open
filed: 2026-12-16
---

# Move draughtsman off `torch.jit.trace`, re-vendor it, and lift the torch ceiling

**What broke.** torch 2.16.0 has no `torch.jit.trace`. CI picked 2.16.0 up from 2026-12-15, because
`pyproject.toml` asked only for `torch>=2.0`. The vendored `third_party/draughtsman/tracing.py`
reads the model's graph with `torch.jit.trace` (line 281). With 2.16.0 installed it raises, and
`tests/test_architecture_diagram_is_current.py` fails with *"the generator refused to build the
model it draws: tube"*. Every CI run after main's last green (2026-12-14, on torch 2.15.0) was red.

**What was done in the meantime.** `pyproject.toml` caps torch below 2.16, in both the `dl` extra
and the `dev` list. That is a ceiling on a dependency, not a fix. It will go stale as torch moves
on, and a fresh machine can't reproduce the figure on a current torch.

**The fix.** Upstream, in [draughtsman](https://github.com/syncytium2/draughtsman), not in the
vendored copy. Vendored files are never edited in place. Its tracing header explains why it uses
`jit.trace`: on bugarach's first model, `torch.fx.symbolic_trace` raised a `TypeError` on a
`Proxy`, and `torch.export.export` raised `GuardOnDataDependentSymNode`.

1. In draughtsman, find what replaces `torch.jit.trace` in 2.16. Re-measure `fx` and `export` on
   `build_tube()` under 2.16, because both may have changed since that header was written.
2. The tracer must still give what `jit.trace` gave: every operation, and a shape on every tensor
   value. Its own checks (`check.py`) decide that, not a by-eye comparison of the figure.
3. Re-vendor it into `third_party/draughtsman/` and remove the `<2.16` ceiling in both places in
   `pyproject.toml`. CI on a current torch then proves the figure still builds.

**Where it's asked.** Tony, through the 064 orchestrator, 2026-12-16 (*"fix the ci problem"*). The
ceiling is fix A; this todo is fix B.
