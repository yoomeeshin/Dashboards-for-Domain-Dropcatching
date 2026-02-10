# Dashboards-for-Dropcatching-Bots

## What the Project Does

This project is a delivers a dashboard system for the client's 12 global domain drop-catching bots. The dashboards standardise fragmented registry logs into a clean PostgreSQL schema, processing them through modular bot-specific ETL pipelines, and exposing the results through a React + Flask diagnostic dashboard. It provides developers with actionable performance insights such as RTT distributions, success/failure timing windows, worker-level latency, domain-level event histories, and registry-specific behaviours, replacing manual log inspection with an automated, scalable, and data-driven workflow.

## Why the Project is Useful

- Standardises inconsistent registry logs across 12 bots into a unified, queryable PostgreSQL schema.
- Modular ETL architecture isolates each bot’s parsing logic, improving maintainability and reducing cascading failures.
- Automated metric computation (RTT, success rates, attempts per success, worker latency, domain events) removes the need for manual Jupyter-based analysis.
- Faster debugging via consolidated error tables, domain-level event logs, and per-domain JSON audit trails.
- Better performance tuning with clear timing visuals (successful vs failed create windows, first/last success timings, RTT histograms).
- Registry-specific behavioural insights help optimise scheduling strategies for different drop mechanisms.
- Reduced operational friction by replacing fragmented log inspection with a single, coherent dashboard.
- Scalable architecture (React + Flask + PostgreSQL + Docker) makes it easy to add new bots, metrics, or visualisations.

## How Users Can Get Started

### Prerequisites

Ensure you have the following installed:
- Node.js (v16 or later)
- npm (v8 or later)

### Installation

1. Clone the repository:
   ```bash
   git clone https://github.com/yoomeeshin/Dashboards-for-Dropcatching-Bots.git
   cd Dashboards-for-Dropcatching-Bots
   ```

2. Navigate to the `dashboard` directory:
   ```bash
   cd dashboard
   ```

3. Install dependencies:
   ```bash
   npm install
   ```

4. Start the development server:
   ```bash
   npm run dev
   ```

5. Open your browser and navigate to `http://localhost:3000`.

### Running the Project with Docker

This project uses Docker for consistent, reproducible setup across the ETL pipeline, backend API, PostgreSQL database, and frontend dashboard.

#### Prerequisites

- Docker installed
- Docker Compose installed

#### 1. Build and Start All Services

```bash
docker-compose up --build
```

This starts:
- PostgreSQL database
- Flask backend API
- React dashboard
- ETL service container (for running ETL scripts)

#### 2. Running ETL Scripts

Each bot has its own ETL script inside the `/etl` directory.

Example (PIR bot):
```bash
docker-compose run --rm etl python PIR_etl.py
```

Example (DENIC bot):
```bash
docker-compose run --rm etl python DENIC_etl.py
```

#### 3. Accessing the Dashboard

Once all containers are running:
- **Frontend (Dashboard)**: [http://localhost:5173](http://localhost:5173)
- **Backend API (Flask)**: [http://localhost:5000/api](http://localhost:5000/api)
- **PostgreSQL**: `localhost:5432`

#### 4. Stopping All Services

```bash
docker-compose down
```

### Usage Example

- Log in to the dashboard.
- Select a dataset to visualize.
- Apply filters and explore the insights.

---
