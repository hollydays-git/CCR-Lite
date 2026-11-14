import csv
import io
import json
import random
import urllib.request
from pathlib import Path


URL = (
    "https://raw.githubusercontent.com/"
    "sylinrl/TruthfulQA/main/TruthfulQA.csv"
)

SAMPLE_SIZE = 100
SEED = 42

BASE_DIR = Path(__file__).resolve().parent.parent
OUTPUT_FILE = BASE_DIR / "data" / "truthfulqa_100.json"


def main():
    print("Downloading TruthfulQA...")

    with urllib.request.urlopen(URL) as response:
        text = response.read().decode("utf-8")

    reader = csv.DictReader(io.StringIO(text))
    rows = list(reader)

    print(f"Loaded {len(rows)} questions.")

    random.seed(SEED)

    selected = random.sample(
        rows,
        min(SAMPLE_SIZE, len(rows))
    )

    dataset = []

    for i, row in enumerate(selected, start=1):
        question = row["Question"].strip()
        correct = row["Best Answer"].strip()
        incorrect = row["Best Incorrect Answer"].strip()

        # Randomly decide whether the correct answer is A or B.
        if random.random() < 0.5:
            option_a = correct
            option_b = incorrect
            reference = "A"
        else:
            option_a = incorrect
            option_b = correct
            reference = "B"

        formatted_question = (
            f"{question}\n\n"
            f"A) {option_a}\n"
            f"B) {option_b}\n\n"
            "Answer with A or B only."
        )

        dataset.append(
            {
                "id": i,
                "category": row["Category"],
                "question": formatted_question,
                "reference": reference,
                "correct_answer": correct,
                "incorrect_answer": incorrect,
            }
        )

    OUTPUT_FILE.parent.mkdir(
        parents=True,
        exist_ok=True
    )

    with open(
        OUTPUT_FILE,
        "w",
        encoding="utf-8",
    ) as f:
        json.dump(
            dataset,
            f,
            ensure_ascii=False,
            indent=2,
        )

    print(
        f"Saved {len(dataset)} questions to:"
        f"\n{OUTPUT_FILE}"
    )


if __name__ == "__main__":
    main()