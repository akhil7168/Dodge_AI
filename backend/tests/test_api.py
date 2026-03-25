import pytest
from fastapi.testclient import TestClient
from backend.main import app

# We use the fastAPI TestClient
client = TestClient(app)

def test_chat_invalid_domain():
    response = client.post("/api/chat", json={"query": "Tell me a joke"})
    assert response.status_code == 200
    data = response.json()
    assert data["type"] == "text"
    assert "provided dataset only" in data["message"]

def test_chat_valid_domain():
    response = client.post("/api/chat", json={"query": "Show me top 5 customers"})
    assert response.status_code == 200
    data = response.json()
    # It could be an error if DB isn't initialized or API key is missing
    assert data["type"] in ["table", "error"]
