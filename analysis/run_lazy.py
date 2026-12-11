"""Run one development question through the live lazy O/S gate."""
import argparse
import json
from pathlib import Path

import run_development_v1 as archive
from ccr_lite.demo import QWEN, ROSTER, live, model_for, questions
from ccr_lite.lazy_gate import lazy_gate


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--model", choices=ROSTER, default=QWEN)
    parser.add_argument("--id", help="Development question ID (default: first sorted ID)")
    args = parser.parse_args()
    data = questions(Path(__file__).resolve().parents[1])
    qid = args.id or min(data)
    if qid not in data:
        parser.error("Unknown development question ID")
    client = archive.Ollama("http://127.0.0.1:11434")
    model = model_for(client, args.model)
    records = live(client, data[qid], model, lazy=True)
    answer, reason = None, "invalid_baseline"
    if records["baseline"]["parsed"]["valid"]:
        candidate = records["baseline"]["parsed"]["answer_canonical"]
        (answer, reason), _ = lazy_gate(candidate, records["O"]["parsed"], lambda: records["S"]["parsed"])
    print(json.dumps(dict(id=qid, model=model, answer=answer, reason=reason, calls=list(records))))


if __name__ == "__main__":
    main()
