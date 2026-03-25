# Demo Script: Enterprise Context Graph Query System

*This script is designed to help you record a 2-3 minute Loom video or perform a live demonstration of your project.*

## Introduction (0:00 - 0:30)
"Hi, I'm [Your Name], and I'm excited to present my take-home assignment for Dodge AI. For this project, I built the Enterprise Context Graph Query System—a full-stack application that translates natural language into Cypher queries against an embedded Kùzu graph database holding Order-to-Cash data."

"The technology stack uses React, Vite, and React Flow on the frontend, and FastAPI with Python on the backend. Everything is seamlessly tied together with the Google Gemini LLM."

## Demonstration (0:30 - 1:30)
*Action: Have the application open at `http://localhost:5173`.*
"Let's look at the UI. We have a split-pane layout: a Chat Assistant on the right, and a React Flow canvas on the left to dynamically visualize the graph."

"Let's try a query. I'll type: **'Show me the top 5 customers and their orders'**."
*(Type the query and hit send)*
"As you can see, the LLM intercepts the natural language, understands our specific Database Schema perfectly, and generates this Cypher query."
*(Point to the generated green Cypher syntax in the chat)*
"The backend immediately executes it, and we receive both a tabular response and a beautiful, interactive graph visualization drawn by React Flow on the left."

## Security Guardrails (1:30 - 2:00)
"A crucial requirement for this project was to enforce strict domain boundaries."
"If I try to ask it something outside the scope of our database, like: **'Tell me about Apple Airpods specifications'** or **'Tell me a joke'**..."
*(Type query and hit send)*
"The system completely blocks it. My prompt architecture strictly enforces that the LLM responds with a designated invalid flag, which the backend catches to safely reply: *'This system is designed to answer questions related to the provided dataset only.'*"

## Testing and Infrastructure (2:00 - 2:30)
"In addition to the core features, I've ensured this project is robust and production-ready."
"I've fully **Dockerized** the application. Using `docker-compose up`, reviewers can start both the frontend and backend instantly."
"I've also implemented automated test coverage using `pytest` for the API and `vitest` for the React components, ensuring high reliability."

"Thank you for your time, and I look forward to your feedback!"
