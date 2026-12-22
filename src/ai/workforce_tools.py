
from datetime import date
from getpass import getpass

import psycopg
from psycopg import sql


# Approved workforce metrics

METRICS = {
    "headcount": "SUM(closing_headcount)",

    "fte": "SUM(closing_fte)",

    "joiners": "SUM(joiners)",

    "leavers": "SUM(leavers)",

    "net_movement": "SUM(joiners) - SUM(leavers)",

    "absence_rate": """
        ROUND(
            100.0 * SUM(absence_hours)
            / NULLIF(SUM(scheduled_hours), 0),
            2
        )
    """,

    "attrition_rate": """
        ROUND(
            100.0 * SUM(leavers)
            / NULLIF(
                (
                    SUM(opening_headcount)
                    + SUM(closing_headcount)
                ) / 2.0,
                0
            ),
            2
        )
    """,

    "payroll": "SUM(gross_base_pay_gbp)"
}


# Approved breakdown dimensions

DIMENSIONS = {
    "department": "department_name",
    "location": "location_name",
    "grade": "grade_name"
}


def get_workforce_metric(
    conn,
    metric,
    month,
    group_by=None
):

    if metric not in METRICS:
        raise ValueError("Unsupported metric")

    reporting_month = date.fromisoformat(
        f"{month}-01"
    )

    expression = sql.SQL(METRICS[metric])

    if group_by is None:

        query = sql.SQL("""
            SELECT
                'All workforce' AS category,
                {} AS value
            FROM public.vw_workforce_reporting
            WHERE month_start = %s
            HAVING COUNT(*) > 0;
        """).format(expression)

    else:

        if group_by not in DIMENSIONS:
            raise ValueError("Unsupported dimension")

        dimension = sql.Identifier(
            DIMENSIONS[group_by]
        )

        query = sql.SQL("""
            SELECT
                {} AS category,
                {} AS value
            FROM public.vw_workforce_reporting
            WHERE month_start = %s
            GROUP BY {}
            ORDER BY value DESC NULLS LAST;
        """).format(
            dimension,
            expression,
            dimension
        )

    with conn.cursor() as cursor:

        cursor.execute(
            query,
            (reporting_month,)
        )

        results = cursor.fetchall()

    return [
        {
            "category": category,
            "value": float(value)
            if value is not None else None
        }
        for category, value in results
    ]


# Test the retrieval tool

if __name__ == "__main__":

    password = getpass(
        "Enter PostgreSQL reader password: "
    )

    with psycopg.connect(
        host="localhost",
        port=5432,
        dbname="peopleiq",
        user="peopleiq_reader",
        password=password
    ) as conn:

        print("\nTOTAL HEADCOUNT")

        print(
            get_workforce_metric(
                conn,
                metric="headcount",
                month="2025-12"
            )
        )

        print("\nABSENCE BY DEPARTMENT")

        for result in get_workforce_metric(
            conn,
            metric="absence_rate",
            month="2025-12",
            group_by="department"
        ):
            print(result)
