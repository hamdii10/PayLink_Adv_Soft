"""Fallback trace-based executable-line estimate; CI uses official pytest-cov."""
import dis
import sys
import threading
from pathlib import Path
import types
import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
modules = ["fees", "fraud", "payment_state", "accounts", "payments"]
paths = {str(ROOT / "app" / (m + ".py")) for m in modules}
hits = {p: set() for p in paths}
def tracer(frame, event, arg):
    filename = frame.f_code.co_filename
    if event == "call":
        return tracer if filename in paths else None
    if event == "line" and filename in paths:
        hits[filename].add(frame.f_lineno)
    return tracer
def lines(code):
    result = {lineno for _, lineno in dis.findlinestarts(code) if lineno is not None and lineno > 0}
    for child in code.co_consts:
        if isinstance(child, types.CodeType):
            result.update(lines(child))
    return result
threading.settrace(tracer)
sys.settrace(tracer)
try:
    status = pytest.main(["-q"])
finally:
    sys.settrace(None)
    threading.settrace(None)
total = covered = 0
for name in sorted(paths):
    code = compile(Path(name).read_text(encoding="utf-8"), name, "exec")
    expected = lines(code)
    observed = hits[name] & expected
    total += len(expected)
    covered += len(observed)
    print(f"{Path(name).name}: {len(observed)}/{len(expected)} = {len(observed)/len(expected):.1%}")
print(f"LOCAL TRACE ESTIMATE: {covered}/{total} = {covered/total:.1%}")
print("Official CI coverage uses pytest-cov; trace estimate is not a coverage.py measurement.")
sys.exit(status)

