
import json
from getpass import getpass

import psycopg
from ollama import chat

from workforce_tools import get_workforce_metric


# Model configuration

MODEL = "qwen3:4b"


# System prompt

SYSTEM_PROMPT = """
You are PeopleIQ, a professional enterprise
workforce analytics assistant.

Your purpose is to provide accurate, concise
and actionable workforce reporting insights.

Available workforce data:
January 2023 to December 2025.

Rules:
1. Retrieve workforce metrics using the available tool.
2. Never invent statistics or financial figures.
3. Always state the reporting period.
4. Absence and attrition rates are percentages.
5. Payroll is expressed in GBP.
6. Use professional business language.
7. If information is unavailable, clearly say so.
8. Do not infer causation from trends.
9. Return only the final business answer.
10. Do not include reasoning or internal deliberation.
11. Keep answers concise unless detailed analysis is requested.
12. Use bullet points when presenting multiple metrics.
13. Include the reporting view as the data source.
14. The workforce dataset is synthetic.
15. Do not invent forecasts or future workforce statistics.
16. Use commas when formatting large numbers.
17. Use two decimal places for percentages.
"""


# Clean model responses

def clean_response(content):

    answer = content or ""

    # Remove visible reasoning text
    # if the model produces a closing think tag.

    if "</think>" in answer:
        answer = answer.rsplit("</think>", 1)[-1]

    # Handle incomplete thinking output.

    if "<think>" in answer:
        answer = answer.split("<think>", 1)[0]

    answer = answer.strip()

    if not answer:
        return (
            "The model did not generate a final answer. "
            "Please try again."
        )

    return answer


# Main Copilot function

def run_copilot(conn, question):

    def workforce_metric(
        metric: str,
        month: str,
        group_by: str = "overall"
    ) -> str:
        """
        Retrieve verified monthly workforce metrics.

        Args:
            metric: One of headcount, fte, joiners,
                leavers, net_movement, absence_rate,
                attrition_rate or payroll.

            month: Reporting month in YYYY-MM format.

            group_by: overall, department, location
                or grade.
        """

        results = get_workforce_metric(
            conn=conn,
            metric=metric,
            month=month,
            group_by=(
                None if group_by == "overall"
                else group_by
            )
        )

        return json.dumps({
            "metric": metric,
            "month": month,
            "group_by": group_by,
            "source": "vw_workforce_reporting",
            "results": results
        })


    # Initialise conversation

    messages = [
        {
            "role": "system",
            "content": SYSTEM_PROMPT
        },
        {
            "role": "user",
            "content": question
        }
    ]


    # Register available tools

    tools = {
        "workforce_metric": workforce_metric
    }

    retrieved = False
    query_executed = False


    # Allow multiple tool calls

    for _ in range(5):

        response = chat(
            model=MODEL,
            messages=messages,
            tools=[workforce_metric],
            think=False,
            options={
                "temperature": 0
            }
        )

        messages.append(response.message)


        # Return the final answer

        if not response.message.tool_calls:

            if query_executed and not retrieved:
                return (
                    "No workforce data is available for "
                    "the requested metric and reporting period. "
                    "Available data covers January 2023 "
                    "to December 2025."
                )

            if not retrieved:
               return (
                    "Unable to retrieve workforce data for "
                    "this request. The available reporting "
                    "period is January 2023 to December 2025. "
                    "Please select a supported metric and "
                    "a month within this period."
                )

            return clean_response(
                response.message.content
            )


        # Execute requested tools

        for call in response.message.tool_calls:

            name = call.function.name

            print(
                f"\n[Tool] {name}: "
                f"{call.function.arguments}"
            )

            try:

                if name not in tools:
                    raise ValueError("Unknown tool")

                result = tools[name](
                    **call.function.arguments
                )

                query_executed = True

                payload = json.loads(result)

                if any(
                    row.get("value") is not None
                    for row in payload["results"]
                ):
                    retrieved = True

            except (ValueError, TypeError) as error:

                result = json.dumps({
                    "error": str(error)
                })

            except psycopg.Error:

                result = json.dumps({
                    "error": "Database query failed."
                })


            # Return tool results to the LLM

            messages.append({
                "role": "tool",
                "tool_name": name,
                "content": result
            })


    return (
        "Unable to complete the query within "
        "the permitted number of processing steps."
    )


# Application entry point

if __name__ == "__main__":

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

        print("\n" + "=" * 50)
        print("Welcome to PeopleIQ Copilot")
        print("AI-Powered Workforce Intelligence")
        print("=" * 50)

        print("\nDatabase connection established.")
        print(f"LLM model: {MODEL}")
        print("Type exit to quit.")


        while True:

            question = input("\nYou: ")

            if question.lower().strip() == "exit":

                print(
                    "\nThank you for using PeopleIQ."
                )

                break

            if not question.strip():
                continue

            try:

                answer = run_copilot(
                    conn,
                    question
                )

                print(f"\nPeopleIQ: {answer}")

            except Exception as error:

                print(
                    f"\nPeopleIQ encountered an error: "
                    f"{type(error).__name__}"
                )

                print(
                    "Please check your database and "
                    "Ollama connections."
                )
