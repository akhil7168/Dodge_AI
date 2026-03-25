# Enterprise Context Graph Query System

## Overview

This project is a Graph-Based Data Modeling and Query System designed to unify fragmented Order-to-Cash (O2C) data (Orders, Deliveries, Invoices, Customers, Products) into a single context graph. It features an LLM-powered natural language query interface that translates user questions into graph queries (Cypher) and executes them against an embedded graph database, returning both tabular data and a visual representation of the graph.

## Architecture Decisions

### 1. Database Choice: Kùzu Embedded Graph Database
- **Why Kùzu?** Traditional graph databases like Neo4j require a separate server process, managing credentials, and complex orchestration. Kùzu is an embedded graph database (like SQLite but for graphs) that runs directly within the Python process.
- **Tradeoffs:** High read/query speed, zero setup overhead, zero maintenance, and native Cypher support (crucial for LLM code generation). Tradeoff is it is slightly less feature-rich for distributed transactions compared to Neo4j Enterprise, but perfect for analytical workloads on O2C data.

### 2. LLM Prompting Strategy: Text-to-Cypher
- **Model:** Google Gemini (Free Tier). 
- **Prompt Architecture:** The LLM is provided with the exact Node and Edge schemas of the Kùzu graph. A few-shot approach is used within the system prompt to guide the model on traversing complex paths (e.g., Sales Order -> Delivery -> Billing -> Customer). By converting Natural Language to Cypher natively, the LLM hallucinates less and relies on exact database counts and flows.

### 3. Frontend & Graph Visualization
- **Stack:** React (Vite) + TailwindCSS.
- **Library:** `React Flow`. It provides a clean, interactive canvas for visualizing nodes and edges. The chat UI sits alongside the graph, allowing real-time context updates when queries return graph sub-sections.

## Guardrails
The system explicitly restricts queries to the dataset domain.
- **System Prompt Boundaries:** The LLM is instructed: `If the user query is NOT about the dataset or general information, reply ONLY with exactly: "INVALID:"`.
- **Application Logic:** The Python backend catches the "INVALID:" trigger and responds cleanly to the user with a standard rejection message: `This system is designed to answer questions related to the provided dataset only.` This prevents injection or irrelevant generation.

## How to Run Locally

### Prerequisites
- Python 3.10+
- Node.js 18+

### Setup

1. **Clone Repo and Setup Environment**
   ```bash
   git clone <repo-url>
   cd graph-query-system
   python -m venv venv
   source venv/bin/activate  # On Windows: .\venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```

2. **Add API Key**
   Create a `.env` file in the root directory:
   ```env
   GEMINI_API_KEY=your_gemini_api_key_here
   ```

3. **Ingest Data**
   Extract the dataset to `data/sap-o2c-data` and run the ingestion script:
   ```bash
   python backend/ingest_data.py
   ```

4. **Start Backend**
   ```bash
   uvicorn backend.main:app --host 0.0.0.0 --port 8000
   ```

5. **Start Frontend**
   ```bash
   cd frontend
   npm install
   npm run dev
   ```

## Folder Structure
- `/backend`: FastAPI Server, Kùzu DB integration, Ingestion Script, and LLM text-to-Cypher chain.
- `/frontend`: Vite React App with Chat panel and React Flow canvas.
- `/data`: Unzipped O2C dataset (ignored in git).

## Running via Docker
You can orchestrate both the frontend and backend using Docker Compose. Make sure you have created your `.env` file first.
```bash
docker-compose up --build
```
The frontend will be available at `http://localhost:5173` and the backend at `http://localhost:8000`.

## Testing
We have added automated test suites for both components.
### Backend Tests (Pytest)
```bash
pytest backend/tests/
```
### Frontend Tests (Vitest)
```bash
cd frontend
npm run test
```
