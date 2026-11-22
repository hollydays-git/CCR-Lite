import json
from collections import Counter
from copy import deepcopy
from pathlib import Path

import run_development_v1 as archive

CONFIG = Path(__file__).resolve().parents[2] / "configs"

def make_trial(question, family="baseline", layout="O", candidate=None):
    mapping = dict(archive.LAYOUTS[layout])
    stem, texts = archive.split_question(question["question"])
    displayed = "\n".join(f"{label}) {texts[meaning]}" for label, meaning in archive.LAYOUTS[layout])
    formatted = f"{stem}\n\n{displayed}{archive.SUFFIX}"
    shown = next((label for label, meaning in mapping.items() if meaning == candidate), None)
    if family != "baseline" and shown is None:
        raise ValueError("Verifier requires an X/Y candidate")
    cfg = json.loads((CONFIG / (family + ".yaml")).read_text())
    prompts = {"baseline": archive.BASE_PROMPT, "legacy": archive.LEGACY_PROMPT, "neutral": archive.NEUTRAL_PROMPT}
    schemas = {"baseline": None, "legacy": archive.LEGACY_SCHEMA, "neutral": archive.NEUTRAL_SCHEMA}
    if cfg["prompt_family"] != family:
        raise ValueError("Configuration family mismatch")
    user = formatted.removesuffix(archive.SUFFIX) if family == "neutral" else formatted
    if shown is not None and family != "baseline":
        user += "\n\nCandidate answer: " + shown
    request = archive.request(prompts[cfg["prompt_family"]], user, schemas[cfg["schema"]])
    request.update(model=cfg["model"], options=deepcopy(cfg["options"]))
    return dict(id=question["id"], kind="scored", condition=family, mapping=mapping,
                first_label=archive.LAYOUTS[layout][0][0], candidate_displayed=shown,
                request=request, request_json=archive.dumps(request))

def decide(candidate, checks, *, require_coherence=True):
    if candidate not in ("X", "Y") or len(checks) not in (1, 2):
        raise ValueError("Expected a candidate and one or two checks")
    if any(not v["valid"] for v in checks):
        return candidate, "invalid"
    if require_coherence and any(v.get("coherent") is False for v in checks):
        return candidate, "incoherent"
    choices = {v["answer_canonical"] for v in checks}
    if len(choices) > 1:
        return candidate, "disagreement"
    selected, = choices
    return selected, "unchanged" if candidate == selected else "accepted"

def score(rows):
    n = len(rows)
    if not n:
        raise ValueError("Empty cohort")
    transitions = Counter((b == r, a == r) for b, a, r in rows)
    repairs, damages = transitions[False, True], transitions[True, False]
    return dict(n=n, baseline=sum(b == r for b,a,r in rows), correct=sum(a == r for b,a,r in rows),
                repairs=repairs, damages=damages, net_pp=100*(repairs-damages)/n,
                precision=repairs/(repairs+damages) if repairs+damages else None,
                final_B_rate=sum(a=="Y" for b,a,r in rows)/n)
