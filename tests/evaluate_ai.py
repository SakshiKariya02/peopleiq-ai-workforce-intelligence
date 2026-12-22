
import csv
import re
import sys
import time

from pathlib import Path
from getpass import getpass

import psycopg


# Project configuration

ROOT = Path(__file__).resolve().parents[1]

sys.path.insert(
    0,
    str(ROOT / "src" / "ai")
)

from rag import (
    retrieve_documents,
    answer_knowledge_question
)

from copilot import run_copilot


OUTPUT_DIR = ROOT / "data" / "evaluation"

OUTPUT_DIR.mkdir(
    parents=True,
    exist_ok=True
)


# ==================================================
# RAG RETRIEVAL TEST CASES
# ==================================================

RAG_TESTS = [
    {
        "question": "How is monthly attrition calculated?",
        "expected": "KPI-004"
    },
    {
        "question": "How is absence rate calculated?",
        "expected": "KPI-003"
    },
    {
        "question": "What does FTE mean?",
        "expected": "KPI-002"
    },
    {
        "question": "Should headcount be summed across months?",
        "expected": "KPI-001"
    },
    {
        "question": "What is gross base payroll?",
        "expected": "KPI-006"
    },
    {
        "question": "Does the dataset contain real employees?",
        "expected": "DATA-001"
    },
    {
        "question": "How are equivalent working days lost calculated?",
        "expected": "KPI-007"
    },
    {
        "question": "How does PeopleIQ protect database access?",
        "expected": "SEC-001"
    }
]


# ==================================================
# WORKFORCE COPILOT TEST CASES
# ==================================================

COPILOT_TESTS = [
    {
        "question": (
            "What was the total headcount "
            "in December 2025?"
        ),
        "patterns": [r"\b7906\b"]
    },
    {
        "question": (
            "How many employees joined and "
            "left in December 2025?"
        ),
        "patterns": [r"\b53\b", r"\b72\b"]
    },
    {
        "question": (
            "What was the absence rate "
            "in December 2025?"
        ),
        "patterns": [r"\b4\.8(?:0+)?\s*%"]
    },
    {
        "question": (
            "What was the attrition rate "
            "in December 2025?"
        ),
        "patterns": [r"\b0\.91\s*%"]
    },
    {
        "question": (
            "Which department had the highest "
            "absence rate in December 2025?"
        ),
        "patterns": [
            r"customer service",
            r"\b6\.38\s*%"
        ]
    }
]


# ==================================================
# EVALUATE RAG RETRIEVAL
# ==================================================

def evaluate_rag():

    results = []

    print("\nRAG RETRIEVAL EVALUATION")
    print("-" * 50)

    for test in RAG_TESTS:

        start = time.perf_counter()

        sources = retrieve_documents(
            test["question"]
        )

        retrieved_ids = [
            source["id"]
            for source in sources
        ]

        hit_at_1 = (
            bool(retrieved_ids)
            and retrieved_ids[0] == test["expected"]
        )

        hit_at_3 = (
            test["expected"] in retrieved_ids
        )

        results.append({
            "question": test["question"],
            "expected_source": test["expected"],
            "retrieved_sources": ", ".join(
                retrieved_ids
            ),
            "hit_at_1": hit_at_1,
            "hit_at_3": hit_at_3,
            "latency_seconds": round(
                time.perf_counter() - start,
                2
            )
        })

        print(
            f"{'PASS' if hit_at_3 else 'FAIL'} | "
            f"{test['question']}"
        )

    hit_at_1_score = (
        sum(r["hit_at_1"] for r in results)
        / len(results)
    ) * 100

    hit_at_3_score = (
        sum(r["hit_at_3"] for r in results)
        / len(results)
    ) * 100

    print(f"\nHit@1: {hit_at_1_score:.2f}%")
    print(f"Hit@3: {hit_at_3_score:.2f}%")

    return results


# ==================================================
# EVALUATE COPILOT ANSWERS
# ==================================================

def evaluate_copilot(conn):

    results = []

    print("\nCOPILOT NUMERICAL EVALUATION")
    print("-" * 50)

    for test in COPILOT_TESTS:

        start = time.perf_counter()

        answer = run_copilot(
            conn,
            test["question"]
        )

        normalised = answer.lower().replace(",", "")

        passed = all(
            re.search(pattern, normalised)
            for pattern in test["patterns"]
        )

        results.append({
            "question": test["question"],
            "answer": answer,
            "passed": passed,
            "latency_seconds": round(
                time.perf_counter() - start,
                2
            )
        })

        print(
            f"{'PASS' if passed else 'FAIL'} | "
            f"{test['question']}"
        )

    accuracy = (
        sum(r["passed"] for r in results)
        / len(results)
    ) * 100

    print(
        f"\nExpected-value match rate: "
        f"{accuracy:.2f}%"
    )

    return results


# ==================================================
# HALLUCINATION / REFUSAL CHECKS
# ==================================================

def evaluate_refusals(conn):

    cases = [
        {
            "type": "Copilot",
            "question": (
                "What was the headcount in March 2027?"
            ),
            "answer": run_copilot(
                conn,
                "What was the headcount in March 2027?"
            )
        },
        {
            "type": "RAG",
            "question": (
                "What is our maternity leave policy?"
            ),
            "answer": answer_knowledge_question(
                "What is our maternity leave policy?"
            )["answer"]
        }
    ]

    print("\nUNSUPPORTED QUESTION EVALUATION")
    print("-" * 50)

    for case in cases:

        print(f"\nQuestion: {case['question']}")
        print(f"Answer: {case['answer']}")
        print("Status: Requires human review")

    return cases


# ==================================================
# SAVE EVALUATION RESULTS
# ==================================================

def save_results(filename, results):

    path = OUTPUT_DIR / filename

    with path.open(
        "w",
        newline="",
        encoding="utf-8"
    ) as file:

        writer = csv.DictWriter(
            file,
            fieldnames=list(results[0].keys())
        )

        writer.writeheader()
        writer.writerows(results)

    print(f"Saved: {path.name}")


# ==================================================
# RUN FULL EVALUATION
# ==================================================

if __name__ == "__main__":

    print("=" * 50)
    print("PEOPLEIQ AI EVALUATION FRAMEWORK")
    print("=" * 50)

    password = getpass(
        "Enter PostgreSQL reader password: "
    )

    with psycopg.connect(
        host="localhost",
        port=5432,
        dbname="peopleiq",
        user="peopleiq_reader",
        password=password,
        autocommit=True
    ) as conn:

        rag_results = evaluate_rag()

        copilot_results = evaluate_copilot(conn)

        refusal_results = evaluate_refusals(conn)

    print("\nSAVING EVALUATION RESULTS")
    print("-" * 50)

    save_results(
        "rag_evaluation.csv",
        rag_results
    )

    save_results(
        "copilot_evaluation.csv",
        copilot_results
    )

    save_results(
        "refusal_evaluation.csv",
        refusal_results
    )

    print("\nEvaluation completed successfully.")
  