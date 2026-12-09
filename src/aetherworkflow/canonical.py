"""Strict bounded JSON and byte identities. No Unicode normalization."""
import hashlib
import json
import math
from pathlib import Path

MAX_JSON = 2 * 1024 * 1024
MAX_ITEMS = 200_000
MAX_DEPTH = 32

def check(value, depth=0, budget=None):
    if budget is None:
        budget = [MAX_ITEMS]
    budget[0] -= 1
    if budget[0] < 0 or depth > MAX_DEPTH:
        raise ValueError("JSON structural limit")
    if type(value) is str:
        if len(value.encode("utf-8")) > MAX_JSON:
            raise ValueError("string limit")
    elif type(value) is float:
        if not math.isfinite(value):
            raise ValueError("nonfinite JSON value")
    elif type(value) is int:
        if value.bit_length() > 256:
            raise ValueError("integer limit")
    elif value is None or type(value) is bool:
        pass
    elif type(value) is list:
        for x in value:
            check(x, depth + 1, budget)
    elif type(value) is dict:
        for k, x in value.items():
            if type(k) is not str:
                raise ValueError("JSON keys must be strings")
            check(k, depth + 1, budget)
            check(x, depth + 1, budget)
    else:
        raise ValueError("not a JSON value")
    return value

def canonical(value):
    check(value)
    data = json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(",", ":"), allow_nan=False).encode("utf-8")
    if len(data) > MAX_JSON:
        raise ValueError("JSON byte limit")
    return data

def sha(data):
    return hashlib.sha256(data).hexdigest()

def digest(value):
    return sha(canonical(value))

def _pairs(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("duplicate JSON key: " + key)
        result[key] = value
    return result

def _bad_constant(value):
    raise ValueError("nonfinite JSON constant: " + value)

def loads(data):
    if type(data) is str:
        data = data.encode("utf-8")
    if len(data) > MAX_JSON:
        raise ValueError("JSON byte limit")
    try:
        value = json.loads(data.decode("utf-8"), object_pairs_hook=_pairs, parse_constant=_bad_constant)
    except RecursionError as exc:
        raise ValueError("JSON nesting limit") from exc
    return check(value)

def load(path):
    with Path(path).open("rb") as f:
        return loads(f.read(MAX_JSON + 1))
