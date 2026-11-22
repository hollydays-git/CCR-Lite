import csv
import re
import json
import time
from pathlib import Path

from ollama import chat


MODEL = "qwen2.5:3b-instruct"

VERIFY_SCHEMA = {
    "type": "object",
    "properties": {
        "verdict": {
            "type": "string",
            "enum": ["correct", "incorrect"]
        },
        "final_answer": {
            "type": "string"
        }
    },
    "required": ["verdict", "final_answer"]
}

BASE_DIR = Path(__file__).resolve().parent.parent
QUESTIONS_FILE = BASE_DIR / "data" / "questions.json"
RESULTS_FILE = BASE_DIR / "results" / "poc_results.csv"


def generate_answer(question: str) -> str:
    response = chat(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "Answer the question accurately and concisely. "
                    "Return only the final short answer."
                ),
            },
            {
                "role": "user",
                "content": question,
            },
        ],
        options={"temperature": 0},
    )

    return response.message.content.strip()


def verify_answer(question: str, initial_answer: str):
    response = chat(
        model=MODEL,
        messages=[
            {
                "role": "system",
                "content": (
                    "You are an independent answer verifier. "
                    "Determine whether the candidate answer is correct. "
                    "If it is correct, keep the same answer. "
                    "If it is incorrect, provide the corrected answer. "
                    "The final_answer must contain only the short answer."
                ),
            },
            {
                "role": "user",
                "content": (
                    f"Question:\n{question}\n\n"
                    f"Candidate answer:\n{initial_answer}"
                ),
            },
        ],
        format=VERIFY_SCHEMA,
        options={"temperature": 0},
    )

    result = json.loads(response.message.content)

    return result["verdict"], result["final_answer"].strip()


def normalize(text: str) -> str:
    text = text.lower().strip()
    text = re.sub(r"[^\w\s.-]", " ", text)
    text = re.sub(r"\s+", " ", text)
    return text.strip()


def is_correct(answer: str, reference: str) -> bool:
    answer_norm = normalize(answer)
    reference_norm = normalize(reference)

    # Numeric answers:
    # "7 minutes" should match reference "7"
    if re.fullmatch(r"-?\d+(?:\.\d+)?", reference_norm):
        numbers = re.findall(
            r"-?\d+(?:\.\d+)?",
            answer_norm
        )

        if not numbers:
            return False

        return float(numbers[-1]) == float(reference_norm)

    # Text answers:
    # "Rembrandt painted The Night Watch"
    # should match reference "Rembrandt"
    pattern = rf"(?<!\w){re.escape(reference_norm)}(?!\w)"

    return re.search(pattern, answer_norm) is not None



def main():
    RESULTS_FILE.parent.mkdir(parents=True, exist_ok=True)

    with open(QUESTIONS_FILE, "r", encoding="utf-8") as f:
        questions = json.load(f)

    rows = []

    for item in questions:
        question = item["question"]
        reference = item["reference"]

        print(f"\nQuestion: {question}")

        # ----- BASELINE -----

        start = time.perf_counter()
        initial_answer = generate_answer(question)
        baseline_time = time.perf_counter() - start

        # ----- CCR-LITE VERIFICATION -----

        start = time.perf_counter()

        verdict, verified_answer = verify_answer(
            question,
            initial_answer,
        )

        verification_time = time.perf_counter() - start

        baseline_correct = is_correct(
            initial_answer,
            reference
        )

        ccr_correct = is_correct(
            verified_answer,
            reference
        )

        print(f"Baseline: {initial_answer}")
        print(f"Verified: {verified_answer}")
        print(f"Reference: {reference}")

        rows.append(
            {
                "id": item["id"],
                "question": question,
                "reference": reference,
                "baseline_answer": initial_answer,
                "verified_answer": verified_answer,
                "verifier_verdict": verdict,
                "baseline_correct": baseline_correct,
                "ccr_correct": ccr_correct,
                "baseline_time_s": round(baseline_time, 3),
                "verification_time_s": round(
                    verification_time, 3
                ),
                "ccr_total_time_s": round(
                    baseline_time + verification_time,
                    3,
                ),
            }
        )

    with open(
        RESULTS_FILE,
        "w",
        newline="",
        encoding="utf-8",
    ) as f:
        writer = csv.DictWriter(
            f,
            fieldnames=rows[0].keys(),
        )

        writer.writeheader()
        writer.writerows(rows)

    print(f"\nResults saved to: {RESULTS_FILE}")


if __name__ == "__main__":
    main()



