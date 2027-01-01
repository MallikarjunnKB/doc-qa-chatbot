
"""Measure time to first token versus complete answer."""

import time

from app.core.graph import stream_answer

QUESTIONS = [
    "Is smoking allowed on the campus?",
    "When is Dr. Ramesh Rao available?",
    "What does an ICU bed cost per day?",
    "How to bake a cake?",
]

# Warm up the model
for _ in stream_answer("What is the emergency phone number?", "demo"):
    pass

# Benchmark each question
for question in QUESTIONS:
    start = time.perf_counter()
    first_token = None
    token_count = 0

    for event in stream_answer(question, "demo"):
        if event["type"] == "token":
            token_count += 1

            if first_token is None:
                first_token = time.perf_counter() - start

    total = time.perf_counter() - start

    first_token_display = (
        f"{first_token:.2f}s" if first_token is not None else "no tokens"
    )

    print(f"\nQuestion: {question}")
    print(f"First token: {first_token_display}")
    print(f"Total time: {total:.2f}s")
    print(f"Token count: {token_count}")
