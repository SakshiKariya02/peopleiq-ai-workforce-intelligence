
import json
from pathlib import Path
from functools import lru_cache

import numpy as np
from ollama import embed, chat
from copilot import clean_response, MODEL


EMBEDDING_MODEL = "nomic-embed-text"

KNOWLEDGE_PATH = (
    Path(__file__).resolve().parent
    / "knowledge_base.json"
)


@lru_cache(maxsize=1)
def build_index():

    with KNOWLEDGE_PATH.open(
        encoding="utf-8"
    ) as file:
        documents = json.load(file)

    texts = [
        "search_document: "
        + doc["title"]
        + "\n"
        + doc["content"]
        for doc in documents
    ]

    response = embed(
        model=EMBEDDING_MODEL,
        input=texts
    )

    return documents, np.asarray(
        response.embeddings
    )


def retrieve_documents(question, top_k=3):

    documents, vectors = build_index()

    response = embed(
        model=EMBEDDING_MODEL,
        input="search_query: " + question
    )

    query_vector = np.asarray(
        response.embeddings[0]
    )

    numerator = vectors @ query_vector

    denominator = (
        np.linalg.norm(vectors, axis=1)
        * np.linalg.norm(query_vector)
    )

    scores = np.divide(
        numerator,
        denominator,
        out=np.zeros_like(numerator),
        where=denominator != 0
    )

    indices = np.argsort(scores)[::-1][:top_k]

    return [
        {
            **documents[i],
            "similarity_score": float(scores[i])
        }
        for i in indices
    ]


def answer_knowledge_question(question):

    sources = retrieve_documents(question)

    context = "\n\n".join(
        f"[{doc['id']}] {doc['title']}\n"
        f"{doc['content']}"
        for doc in sources
    )

    prompt = f"""
    You are the PeopleIQ knowledge assistant.

    Answer using only the provided context.
    Include relevant source IDs in your answer.

    If the information is unavailable,
    clearly state that you cannot answer.

    Do not invent definitions or policies.
    Return only the final answer.

    Context:
    {context}

    Question:
    {question}
    """

    response = chat(
        model=MODEL,
        messages=[
            {
                "role": "user",
                "content": prompt
            }
        ],
        think=False,
        options={"temperature": 0}
    )

    return {
        "answer": clean_response(
            response.message.content
        ),
        "sources": sources
    }


if __name__ == "__main__":

    print("\nPeopleIQ Knowledge Assistant")
    print("Type exit to quit.")

    while True:

        question = input("\nYou: ")

        if question.lower().strip() == "exit":
            break

        if not question.strip():
            continue

        result = answer_knowledge_question(question)

        print("\nPeopleIQ:", result["answer"])

        print("\nRetrieved sources:")

        for source in result["sources"]:

            print(
                f"- {source['id']}: "
                f"{source['title']} "
                f"(Similarity: "
                f"{source['similarity_score']:.3f})"
            )
