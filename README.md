# PeopleIQ — AI-Powered Workforce Intelligence

PeopleIQ is a local workforce reporting and applied AI application that combines governed SQL metrics, interactive dashboards, conversational analytics and retrieval-augmented generation (RAG).

It demonstrates how an analyst can move beyond static reporting by building a natural-language interface to validated workforce metrics and a separate knowledge assistant for reporting definitions.

**Technology:** Python · PostgreSQL · Streamlit · Altair · Ollama · Qwen3 · RAG · Power BI (companion reporting work)

## Application showcase

### Executive overview

Eight workforce KPIs, month-on-month comparisons, departmental analysis and downloadable reporting data.

![PeopleIQ executive overview](screenshots/executive_overview.png)

### Workforce trends

Monthly headcount, absence and attrition for the selected period and up to 11 preceding months.

![PeopleIQ workforce trends](screenshots/workforce_trends.png)

### AI workforce copilot

Ask natural-language questions about workforce metrics. The local language model requests predefined, parameterized metric tools rather than executing unrestricted model-generated SQL.

![PeopleIQ AI copilot](screenshots/ai_copilot.png)

### Executive report

Generate a management summary using retrieved workforce metrics and departmental absence data, then download the draft as Markdown.

![PeopleIQ executive report](screenshots/executive_report.png)

### Knowledge assistant

Retrieve relevant KPI definitions and governance documentation through semantic similarity search. Answers are accompanied by retrieved source IDs, source text and similarity scores.

![PeopleIQ knowledge assistant](screenshots/knowledge_assistant.png)

## System architecture

```mermaid
flowchart LR
    A["Synthetic workforce data"] --> B["Python generation, validation and ETL"]
    B --> C[("PostgreSQL")]
    C --> D["Aggregate reporting view"]
    D --> E["Parameterized metric tools"]
    D --> F["Dashboard and trends"]
    E --> G["Qwen3 4B via Ollama"]
    G --> E
    E --> H["Executive report generation"]
    G --> I["Streamlit application"]
    F --> I
    H --> I
    J["JSON knowledge base"] --> K["Nomic embeddings"]
    K --> L["Cosine similarity retrieval"]
    L --> G
    L --> I
    D --> M["Power BI companion reporting"]
```

The project separates numerical retrieval from language generation. SQL performs workforce calculations; the model interprets questions and presents results. The knowledge assistant retrieves definitions from documentation rather than from employee records.

## Dataset

The project uses a reproducible, fully synthetic UK workforce. It does not contain real employee or employer data.

| Dataset property | Value |
|---|---:|
| Unique fictional employees | 10,000 |
| Employee-month records | 290,097 |
| Reporting periods | 36 months |
| Observation window | January 2023 – December 2025 |
| Departments | 10 |
| Locations | 8 |
| Job grades | 5 |
| Default random seed | 42 |

The dimensional model includes departments, locations, grades, months, employees and the workforce_monthly fact table. The fact grain is one employee per relevant reporting month. Employee movements, FTE, scheduled hours, absence hours and fictional GBP payroll are included.

### KPI methodology

| Metric | Calculation |
|---|---|
| Closing headcount | Sum of active end-of-month employee flags |
| Closing FTE | Sum of end-of-month FTE |
| Joiners / leavers | Sum of movement flags within the reporting month |
| Net movement | Joiners minus leavers |
| Opening headcount | Closing headcount minus joiners plus leavers |
| Absence rate | Total absence hours divided by scheduled hours × 100 |
| Monthly attrition | Leavers divided by average opening and closing headcount × 100 |
| Gross base payroll | Sum of prorated contractual base pay in GBP |

Rates are calculated from aggregated numerators and denominators, not by averaging departmental percentages. Headcount is a snapshot measure and must not be summed across reporting months. Changes in percentage rates are reported in percentage points.

### Example output: December 2025

| Metric | Observed value |
|---|---:|
| Closing headcount | 7,906 |
| Closing FTE | 7,493.60 |
| Joiners | 53 |
| Leavers | 72 |
| Net movement | −19 |
| Absence rate | 4.80% |
| Monthly attrition | 0.91% |
| Gross base payroll | £28,722,466.80 |

Customer Service recorded the highest departmental absence rate (6.38%), followed by Operations (6.30%). These are descriptive findings from synthetic data, not evidence of causation.

## Getting started

### Prerequisites

- Python 3.10+ with a version supported by the installed dependencies (developed and tested locally with Python 3.14).
- PostgreSQL (developed with version 17).
- Ollama running locally.
- Git, if cloning the repository.

The commands below use the Windows Python launcher (`py`). On other systems, replace it with the appropriate Python command and use Bash-compatible paths.

### 1. Install dependencies

From the repository root:

```powershell
py -m pip install -r requirements.txt
```

Altair is used directly by the visualisations and should be included as a dependency. If necessary, install it with `py -m pip install altair`.

### 2. Generate and validate the dataset

```powershell
py src/generate_data.py
py tests/validate_data.py
```

Generated CSV files are intentionally excluded from version control. The generator recreates them locally. The validation script checks relational integrity, headcount reconciliation, employment and FTE flags, and absence constraints.

### 3. Create the PostgreSQL database

For a fresh installation, create the `peopleiq` database as a PostgreSQL administrator.

The examples below use the default Windows PostgreSQL 17 path (adjust it if necessary):

```powershell
$psql = "C:\Program Files\PostgreSQL\17\bin\psql.exe"
& $psql -h localhost -U postgres -d postgres -c "CREATE DATABASE peopleiq;"
& $psql -h localhost -U postgres -d peopleiq -f sql/schema.sql
py src/etl.py
& $psql -h localhost -U postgres -d peopleiq -f sql/reporting_views.sql
```

The ETL script prompts for the PostgreSQL administrator password and loads the generated CSVs. Run the schema and ETL steps only against a fresh database, because the ETL prevents duplicate loads.

To create a dedicated reader role, connect as the administrator:

```powershell
& $psql -h localhost -U postgres -d peopleiq
```

Then run the following inside psql for a new role:

```sql
CREATE ROLE peopleiq_reader LOGIN;
\password peopleiq_reader
GRANT CONNECT ON DATABASE peopleiq TO peopleiq_reader;
GRANT USAGE ON SCHEMA public TO peopleiq_reader;
GRANT SELECT ON public.vw_workforce_reporting TO peopleiq_reader;
ALTER ROLE peopleiq_reader SET default_transaction_read_only = on;
\q
```

If the role already exists, skip the creation step. The application uses this limited reader account; do not give it administrator or raw employee-table privileges. Enter passwords through the prompts, never in committed source code.

To inspect the monthly reporting results directly:

```powershell
& $psql -h localhost -U postgres -d peopleiq -f sql/overview.sql
```

### 4. Download the local AI models

Start Ollama, then run:

```powershell
py -c "from ollama import pull; print(pull('qwen3:4b'))"
py -c "from ollama import pull; print(pull('nomic-embed-text'))"
```

Qwen3 is used for language generation and tool calling. Nomic Embed Text produces the 768-dimensional embeddings used in semantic retrieval.

### 5. Launch PeopleIQ

```powershell
py -m streamlit run src/ai/app.py --server.address 127.0.0.1
```

Open [http://127.0.0.1:8501](http://127.0.0.1:8501). Enter the PostgreSQL reader password in the application sidebar to unlock workforce reporting. The knowledge assistant uses local documentation and does not require a database connection.

For the standalone conversational interface:

```powershell
py src/ai/copilot.py
```

## Repository structure

```text
peopleiq/
├── .streamlit/
│   └── config.toml
├── data/                         # Generated locally
├── screenshots/
│   ├── executive_overview.png
│   ├── workforce_trends.png
│   ├── ai_copilot.png
│   ├── executive_report.png
│   └── knowledge_assistant.png
├── sql/
│   ├── schema.sql
│   ├── overview.sql
│   └── reporting_views.sql
├── src/
│   ├── generate_data.py
│   ├── etl.py
│   └── ai/
│       ├── workforce_tools.py
│       ├── copilot.py
│       ├── rag.py
│       ├── knowledge_base.json
│       └── app.py
├── tests/
│   ├── validate_data.py
│   └── evaluate_ai.py
├── .gitignore
├── requirements.txt
└── README.md
```

## Evaluation and verification

### Data quality

The supplied validation script passed checks for schema constraints, foreign keys, headcount reconciliation, active/FTE flags and absence validity.

### RAG retrieval

Eight predefined questions were used to evaluate whether the expected knowledge document was retrieved.

| Retrieval measure | Observed result |
|---|---:|
| Hit@1 | 8/8 (100%) |
| Hit@3 | 8/8 (100%) |

These results apply only to this small project-specific test set. They measure retrieval of the expected source, not answer accuracy or real-world generalisation.

### Copilot numerical checks

| Question | Observed result |
|---|---|
| December 2025 headcount | 7,906 — correct |
| December 2025 joiners and leavers | 53 and 72 — correct |
| March 2027 headcount outside the available dataset | Abstained; no workforce data retrieved |

The full automated numerical evaluation was not completed because of local inference latency, so no general numerical accuracy score is claimed. The first automated numerical test and the listed manual checks succeeded.

Run the evaluation locally:

```powershell
py tests/evaluate_ai.py
```

Local model response time varies with hardware. Allow time for the language model and embedding model to load.

## Governance and limitations

- Only synthetic records are used.
- The Copilot retrieves predefined metrics through a constrained, parameterized SQL interface and limited reader account.
- It does not provide unrestricted SQL execution or individual employee recommendations.
- The application is bound to localhost; it is a local prototype, not a production-deployed or externally security-audited system.
- Model-generated answers and executive summaries can contain errors and require human review against verified source metrics.
- The current Copilot evaluates questions independently; displayed conversation history is not full conversational memory.
- Semantic similarity is a retrieval relevance signal, not an answer confidence score.
- Data generation simplifies payroll, employment and absence patterns. The dataset is not representative of a specific employer.
- The dataset ends in December 2025. The application reports observed historical metrics; it does not forecast future workforce outcomes.
- No individual employment decisions should be based on this prototype.

## What this project demonstrates

- **Reporting and analytics:** KPI definitions, workforce movement, weighted rates, dashboards, trend analysis and executive reporting.
- **Data engineering:** relational modelling, synthetic data generation, ETL and data-quality validation.
- **Applied AI:** local LLM integration, controlled tool calling, semantic retrieval, source-grounded generation and evaluation.
- **Application development:** multi-page Streamlit UI, interactive charts, report export and separated backend components.
- **Responsible AI:** least-privilege database access, bounded historical data, documented limitations and human verification.

## Author

**Sakshi Kariya** — Data Analytics, Reporting and Applied AI

[LinkedIn](https://www.linkedin.com/in/sakshikariya/) · [GitHub](https://github.com/SakshiKariya02)
