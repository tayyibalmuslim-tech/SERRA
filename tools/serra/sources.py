"""سجل المصادر (ملحق السيرة 1). المفتاح ثابت للأبد. يُقرأ منه data/sources.js."""
import json, os, re
ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))

def _lessons():
    s = open(os.path.join(ROOT, 'data', 'lessons.js'), encoding='utf-8').read()
    out = {}
    for m in re.finditer(r'"n":\s*(\d+),\s*"t":\s*"([^"]*)",\s*"f":\s*"([^"]*)"', s):
        out[int(m.group(1))] = (m.group(2), m.group(3))
    return out

_L = _lessons()
def lesson_files(): return {n: v[1] for n, v in _L.items()}
def title(n): return _L[n][0]

SOURCES = {
    'sergany': {'n': 'السيرة النبوية — د. راغب السرجاني', 'short': 'السرجاني', 'kind': 'lectures', 'dir': 'lessons/',
                'items': {n: {'t': t, 'f': 'lessons/' + f} for n, (t, f) in sorted(_L.items())}}
}
