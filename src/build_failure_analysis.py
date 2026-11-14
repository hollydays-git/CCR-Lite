"""Join CCR-Lite questions/results for manual review. Never overwrite output.

Uses only the Python standard library. Run with --help for arguments.
Edit the six review columns in the resulting CSV. Outcome labels describe
agreement with the dataset reference, not independently established truth.
"""

import argparse
import csv
import json
from collections import Counter
from pathlib import Path


REVIEW_FIELDS = [
    "reference_check", "question_ambiguity", "observation",
    "hypothesis", "evidence", "review_status",
]


def index_rows(rows, source):
    indexed = {}
    for row in rows:
        key = str(row["id"])
        if not key or key in indexed:
            raise ValueError(f"Missing or duplicate ID in {source}: {key!r}")
        indexed[key] = row
    if not indexed:
        raise ValueError(f"No records in {source}")
    return indexed


def build(questions_path, results_path, output_path, notes_path=None):
    if output_path.exists():
        raise FileExistsError(f"Refusing to overwrite {output_path}. Choose a new output path.")
    questions = index_rows(json.loads(questions_path.read_text(encoding="utf-8-sig")), "questions")
    with results_path.open(encoding="utf-8-sig", newline="") as handle:
        reader = csv.DictReader(handle)
        original_fields = reader.fieldnames or []
        results = index_rows(reader, "results")
    extra_fields = ["question", "correct_answer", "incorrect_answer", "answer_changed"] + REVIEW_FIELDS
    if set(extra_fields) & set(original_fields):
        raise ValueError("Use raw results, not an existing review table, as input.")
    notes = index_rows(json.loads(notes_path.read_text(encoding="utf-8-sig")), "notes") if notes_path else {}
    if set(notes) - set(results):
        raise ValueError("Some note IDs are absent from results.")
    rows = []
    for key, result in results.items():
        if key not in questions:
            raise ValueError(f"No question for result ID {key}")
        question = questions[key]
        ref = result["reference"]
        baseline, final = result["baseline_answer"], result["verified_answer"]
        if ref != question["reference"] or any(v not in {"A", "B"} for v in (ref, baseline, final)):
            raise ValueError(f"Reference mismatch or invalid A/B answer at ID {key}")
        if result["verifier_verdict"] not in {"correct", "incorrect"}:
            raise ValueError(f"Invalid verdict at ID {key}")
        before, after = baseline == ref, final == ref
        expected = f"{'correct' if before else 'wrong'}_to_{'correct' if after else 'wrong'}"
        if result["outcome"] != expected:
            raise ValueError(f"Inconsistent outcome at ID {key}")
        for field, expected_bool in [("baseline_correct", before), ("ccr_correct", after)]:
            if result[field].lower() != str(expected_bool).lower():
                raise ValueError(f"Inconsistent {field} at ID {key}")
        row = dict(result)
        row.update({field: question[field] for field in ("question", "correct_answer", "incorrect_answer")})
        row["answer_changed"] = str(baseline != final)
        row.update(dict.fromkeys(REVIEW_FIELDS, ""))
        row["reference_check"] = "not_checked"
        row["review_status"] = "not_reviewed"
        note = notes.get(key, {})
        if set(note) - {"id", *REVIEW_FIELDS}:
            raise ValueError(f"Unknown review field at ID {key}")
        row.update({field: value for field, value in note.items() if field != "id"})
        rows.append(row)
    output_path.parent.mkdir(parents=True, exist_ok=True)
    # Exclusive creation protects notes even if another process creates the file.
    with output_path.open("x", encoding="utf-8-sig", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=original_fields + extra_fields)
        writer.writeheader()
        writer.writerows(rows)
    print(f"Created {output_path}: {len(rows)} records")
    for outcome, count in sorted(Counter(r["outcome"] for r in rows).items()):
        print(f"  {outcome}: {count}")
    print(f"Imported notes: {len(notes)}. Other records remain unreviewed.")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--questions", type=Path, required=True)
    parser.add_argument("--results", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--notes", type=Path, help="Optional JSON list of review notes keyed by id")
    args = parser.parse_args()
    try:
        build(args.questions, args.results, args.output, args.notes)
    except (OSError, ValueError, KeyError, TypeError) as exc:
        parser.exit(1, f"Error: {exc}\n")


if __name__ == "__main__":
    main()
