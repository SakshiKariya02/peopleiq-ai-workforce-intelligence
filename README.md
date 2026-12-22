
# PeopleIQ — AI-Powered Workforce Intelligence

PeopleIQ is an end-to-end workforce analytics platform integrating enterprise business intelligence, conversational analytics, Retrieval-Augmented Generation (RAG), and automated executive reporting.

## Project Overview

PeopleIQ demonstrates how traditional workforce reporting can be enhanced using modern Generative AI technologies.

The platform combines PostgreSQL, Python, Power BI, Ollama and Streamlit to provide data-grounded workforce reporting and business insights.

## Dataset

The project uses a reproducible synthetic workforce dataset:

- 10,000 unique employees
- 290,097 employee-month records
- 36 months of historical data
- 10 departments
- 8 locations
- 5 job grades

Reporting period: January 2023 to December 2025.

No real employee information is used.

## Key Features

- Enterprise workforce KPI reporting
- Python ETL pipeline
- PostgreSQL relational data model
- Power BI dashboards and DAX measures
- Natural-language workforce analytics
- LLM function calling
- Retrieval-Augmented Generation
- Semantic document retrieval
- Automated executive summaries
- Downloadable departmental reports
- AI evaluation framework

## Technology Stack

| Component | Technology |
|---|---|
| Programming | Python |
| Database | PostgreSQL |
| Reporting | Power BI, DAX |
| Data Processing | Pandas, NumPy |
| Generative AI | Qwen3 4B |
| Local LLM Runtime | Ollama |
| Embedding Model | Nomic Embed Text |
| RAG Retrieval | Cosine Similarity |
| User Interface | Streamlit |
| Version Control | Git, GitHub |

## AI Architecture

PeopleIQ uses two complementary AI approaches.

### Function Calling

Natural-language questions are interpreted by the LLM and translated into approved Python function arguments.

Workforce metrics are retrieved from PostgreSQL using parameterised SQL queries and a read-only database user.

### Retrieval-Augmented Generation

Knowledge base documents are converted into vector embeddings. Relevant information is retrieved using cosine similarity and provided to the LLM as context.

The assistant generates answers with supporting document references.

## Application Modules

1. Executive Workforce Overview
2. AI Workforce Copilot
3. Automated Executive Reporting
4. RAG Knowledge Assistant

## Evaluation Results

Initial RAG retrieval evaluation:

| Metric | Result |
|---|---:|
| Evaluation questions | 8 |
| Hit@1 | 100% |
| Hit@3 | 100% |

Selected numerical workforce queries were also manually validated against PostgreSQL results.

The full automated Copilot evaluation framework is included, although its initial run was not completed due to local inference latency.

## Responsible AI and Security

- Synthetic workforce data
- Read-only database access
- Parameterised SQL queries
- Approved metric definitions
- Knowledge source attribution
- No automated individual employment decisions
- Human review of AI-generated reports

## Limitations

- Local LLM inference speed depends on hardware.
- The initial evaluation dataset is small.
- Retrieval accuracy does not guarantee answer accuracy.
- Conversation history is displayed, but questions are processed independently.
- AI-generated insights require verification.
- This is a portfolio prototype, not a production HR platform.

## Getting Started

Install the Python dependencies:

```bash
pip install -r requirements.txt
```

Generate and validate the synthetic dataset:

```bash
python src/generate_data.py
python tests/validate_data.py
```

Install PostgreSQL and create a database named peopleiq.

Execute the database schema in sql/schema.sql, then load the datasets:

```bash
python src/etl.py
```

Execute sql/reporting_views.sql in the peopleiq database.

Create a peopleiq_reader login role with a secure password, granting CONNECT on the peopleiq database, USAGE on the public schema, and SELECT on vw_workforce_reporting.

Install Ollama and download both models:

```bash
ollama pull qwen3:4b
ollama pull nomic-embed-text
```

Start the application:

```bash
python -m streamlit run src/ai/app.py
```

Enter the read-only PostgreSQL password in the application sidebar.

## Author

Sakshi Kariya

Data Analytics | Business Intelligence | Applied AI

LinkedIn: https://www.linkedin.com/in/sakshikariya/

GitHub: https://github.com/SakshiKariya02
