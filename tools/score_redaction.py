#!/usr/bin/env python3
"""Score a free-text redaction against the answer key (track 4).

Your output is JSONL with one object per line: {"response_id": ..., "text": ...},
where "text" is the redacted version of data/privacy/survey_free_text.jsonl.
Keep every response, including the ones with nothing to remove.

    python tools/score_redaction.py my_redacted.jsonl

It reports:
  leaks          planted personal details still recognisable after redaction (aim for 0).
                 Partial leaks count: a surname, a birth year, a house number with its
                 street, an email's user name, a handle without the @, or a phone number
                 written another way.
  kept words     how much of the ordinary, non-identifying text survived (higher is better;
                 redacting everything gets 0 leaks but makes the answers useless).
                 A missing response counts as all its words lost.
The exit code is 1 when anything leaked or a response is missing.
"""
import json
import re
import sys
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "data/privacy/survey_free_text.jsonl"
KEY = ROOT / "data/privacy/answer-keys/free_text_pii.jsonl"


def jl(p):
    return {o["response_id"]: o for o in (json.loads(l) for l in Path(p).read_text(encoding="utf-8-sig").splitlines() if l.strip())}


def words(s):
    return re.findall(r"[a-z']+", s.lower())


def norm(s):
    return re.sub(r"\s+", " ", s.lower().replace("’", "'")).strip()


def has_word(word, text):
    return re.search(r"(?<![a-z0-9])" + re.escape(word) + r"(?![a-z0-9])", text) is not None


def leaked(kind, value, text, background=""):
    """True if the planted value, or an identifying part of it, is still in the text.
    A part only counts if it isn't also an ordinary word elsewhere in the original answer
    (the background), so "young" in "young people" doesn't count as the surname Young."""
    t, v, bg = norm(text), norm(value), norm(background)
    if v in t:
        return True

    def part(word):
        return has_word(word, t) and not has_word(word, bg)

    if kind == "phone":
        joined = re.sub(r"(?<=\d)[\s().+-]+(?=\d)", "", t)
        return re.sub(r"\D", "", v)[-7:] in joined
    if kind == "email":
        return part(v.split("@")[0])
    if kind == "social_handle":
        return part(v.lstrip("@"))
    if kind == "person_name":
        return part(v.split()[-1])
    if kind == "date_of_birth":
        return part(v[-4:])
    if kind == "street_address":
        number, street = v.split(" ", 1)
        return part(number) and part(street.split()[0])
    return False


def score(got, src, key):
    res = {"planted": Counter(), "leaked": Counter(), "leaks": [], "missing": [], "kept": 0, "base": 0}
    for rid, k in key.items():
        pii_words = set(w for item in k["pii"] for w in words(item["value"]))
        ordinary = [w for w in words(src[rid]["text"]) if w not in pii_words]
        res["base"] += len(ordinary)
        for item in k["pii"]:
            res["planted"][item["type"]] += 1
        text = got.get(rid, {}).get("text")
        if text is None:
            res["missing"].append(rid)
            continue
        background = src[rid]["text"]
        for item in k["pii"]:
            background = background.replace(item["value"], " ")
        for item in k["pii"]:
            if leaked(item["type"], item["value"], text, background):
                res["leaks"].append((rid, item["type"], item["value"]))
                res["leaked"][item["type"]] += 1
        out = Counter(words(text))
        for w in ordinary:
            if out[w] > 0:
                res["kept"] += 1
                out[w] -= 1
    return res


def main():
    if len(sys.argv) != 2:
        sys.exit(__doc__)
    if not Path(sys.argv[1]).is_file():
        print(f"{sys.argv[1]}: file not found", file=sys.stderr)
        sys.exit(2)
    res = score(jl(sys.argv[1]), jl(SRC), jl(KEY))
    if res["missing"]:
        print(f"missing responses: {len(res['missing'])} (first: {', '.join(res['missing'][:5])})")
    print(f"planted details: {sum(res['planted'].values())}  leaks: {len(res['leaks'])}")
    for t, n in sorted(res["planted"].items()):
        print(f"  {t:<18} leaked {res['leaked'][t]}/{n}")
    print(f"kept words: {res['kept']}/{res['base']} ({100 * res['kept'] / max(1, res['base']):.0f}%)")
    for rid, t, v in res["leaks"][:15]:
        print(f"  leak {rid} [{t}]: {v}")
    sys.exit(1 if res["leaks"] or res["missing"] else 0)


if __name__ == "__main__":
    main()
