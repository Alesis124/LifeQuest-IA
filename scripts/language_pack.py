"""Portable, inert Spanish data. Used both by the publisher and by Android."""

import json
import re
import unicodedata

MAX_BYTES = 1_500_000
KINDS = {"actividad", "contexto", "conversación", "tiempo", "duda",
         "exclusión", "excluir lo siguiente", "condición"}
BEHAVIOR = ("duda", "exclusión", "excluir lo siguiente", "condición")


def _require(condition):
    if not condition:
        raise ValueError("Formato de lenguaje no válido")


def _unique(items):
    result = {}
    for key, value in items:
        _require(key not in result)
        result[key] = value
    return result


def _plain(text, size, punctuation=""):
    _require(isinstance(text, str) and 2 <= len(text) <= size)
    _require(text == " ".join(text.split()) and text == unicodedata.normalize("NFC", text))
    _require(any(c.isalpha() for c in text))
    _require(all(c.isalpha() or c in " -" + punctuation for c in text))


def _norm(s):
    return "".join(c for c in unicodedata.normalize("NFD", s.lower())
                   if unicodedata.category(c) != "Mn")


def _patterns(classes):
    result = {}
    for kind in BEHAVIOR:
        phrases = sorted({_norm(k) for k, v in classes.items() if v == kind},
                         key=lambda w: (-len(w), w))
        # Only literals ever come from a package. Empty sets must never match.
        body = "|".join(re.escape(o).replace(r"\ ", r"[ \t]+") for o in phrases)
        result[kind] = re.compile(r"\b(?:" + body + r")\b" if body else r"(?!)")
    return result


rules = _patterns({})


def parse_file(path):
    with open(path, "rb") as f:
        data = f.read(MAX_BYTES + 1)
    _require(0 < len(data) <= MAX_BYTES)
    doc = json.loads(data.decode("utf-8-sig"), object_pairs_hook=_unique)
    _require(isinstance(doc, dict) and doc.keys() == {"formato", "acciones", "giros"})
    _require(type(doc["formato"]) is int and doc["formato"] == 1)
    groups, cues = doc["acciones"], doc["giros"]
    _require(isinstance(groups, dict) and groups and isinstance(cues, dict) and cues)
    seen, tasks, glossary, classes = set(), {}, {}, {}

    def unique_alias(word):
        _plain(word, 100, "0123456789")
        key = word.lower().translate(str.maketrans("áéíóúü", "aeiouu"))
        _require(key not in seen)
        seen.add(key)
        return key

    for group, actions in groups.items():
        _plain(group, 64, ",")
        _require(group != "Giros y contexto" and isinstance(actions, dict) and actions)
        for word, meaning in actions.items():
            n = unique_alias(word)
            _plain(meaning, 100)
            _require(n != meaning.lower().translate(str.maketrans("áéíóúü", "aeiouu")))
            tasks[word] = meaning
    for word, item in cues.items():
        unique_alias(word)
        _require(isinstance(item, list) and len(item) == 2)
        kind, meaning = item
        _require(isinstance(kind, str) and kind in KINDS)
        _plain(meaning, 200, ",.0123456789")
        glossary[word], classes[word] = meaning, kind
    _require(set(BEHAVIOR).issubset(classes.values()))
    return groups, tasks, glossary, classes, _patterns(classes)
