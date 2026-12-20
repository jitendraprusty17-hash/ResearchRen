# ResearchRadar Lite

**Local-First Academic Literature Discovery, Ranking & Research Insights Platform**

ResearchRadar Lite is a local-first academic literature research platform designed to help users discover, rank, compare, and analyze relevant research papers.

The platform uses lexical relevance techniques to identify relevant literature and generate literature-derived research signals.

> **Project Status:** MVP in Development

## Key Features

- Academic literature search
- TF-IDF-based lexical relevance ranking
- Research paper comparison
- Literature-derived insights
- Candidate paper discovery
- Local SQLite database
- Interactive research dashboard

## Technology Stack

### Backend
- Python
- FastAPI
- SQLite3

### Frontend
- React
- Vite
- Tailwind CSS
- Recharts

## Core Methodology

ResearchRadar Lite uses lexical matching to rank literature against research queries.

**Important:** TF-IDF scores represent lexical relevance, not semantic similarity. Insights are presented as literature-derived signals, not definitive research gap findings.

## Project Structure

```text
ResearchRadar-Lite/
├── backend/
│   ├── app/
│   ├── data/
│   ├── scripts/
│   └── tests/
├── frontend/
├── .env.example
├── .gitignore
├── API_CONTRACT.md
├── ARCHITECTURE.md
├── DATABASE_SCHEMA.md
├── IMPLEMENTATION_PLAN.md
├── PROJECT_SPEC.md
├── TEST_PLAN.md
└── README.md
```

## Local Setup

Clone the repository:

```bash
git clone https://github.com/jitendraprusty17-hash/ResearchRen.git
cd ResearchRen
```

Create a Python virtual environment:

```bash
python -m venv .venv
```

Activate it on Windows:

```powershell
.venv\Scripts\Activate.ps1
```

Install backend dependencies:

```bash
pip install -r backend/requirements.txt
```

Configure environment variables using `.env.example`.

Start the backend using the actual application entry point and configuration.

Install frontend dependencies and start the Vite development server using the frontend package scripts.

## Documentation

- [Project Specification](PROJECT_SPEC.md)
- [Architecture](ARCHITECTURE.md)
- [API Contract](API_CONTRACT.md)
- [Database Schema](DATABASE_SCHEMA.md)
- [Implementation Plan](IMPLEMENTATION_PLAN.md)
- [Test Plan](TEST_PLAN.md)
- [Changelog](CHANGELOG.md)

## Project Constraints

- Local-first architecture
- No paid APIs
- No fabricated research data
- No semantic matching claims based on TF-IDF
- Research insights are literature-derived signals

## License

License not yet specified.
