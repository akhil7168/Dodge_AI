import os
import json
import logging
from typing import List, Optional, Any
from fastapi import FastAPI, HTTPException, Body
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
import kuzu
from google import genai
from dotenv import load_dotenv

load_dotenv()
logging.basicConfig(level=logging.INFO)

app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

DB_DIR = "kuzu_db" # One level above if backend is running from root, or maybe we just run backend from root
try:
    db = kuzu.Database(DB_DIR)
    conn = kuzu.Connection(db)
except Exception as e:
    logging.error(f"Failed to load Kuzu DB: {e}")
    db, conn = None, None

gemini_api_key = os.getenv("GEMINI_API_KEY")
if gemini_api_key:
    genai_client = genai.Client(api_key=gemini_api_key)
else:
    try:
        genai_client = genai.Client() # Requires GOOGLE_API_KEY env var
    except:
        genai_client = None


SCHEMA_PROMPT = """You are a Cypher query generator for a Kuzu embedded Graph Database.
The database has the following schema:
NODES:
- Customer (customer STRING, customerName STRING)
- Product (product STRING, productType STRING, productGroup STRING, baseUnit STRING)
- SalesOrder (salesOrder STRING, salesOrderType STRING, salesOrganization STRING, totalNetAmount DOUBLE, transactionCurrency STRING, creationDate STRING, overallDeliveryStatus STRING)
- SalesOrderItem (id STRING, salesOrder STRING, salesOrderItem STRING, material STRING, requestedQuantity DOUBLE, netAmount DOUBLE)
- Delivery (deliveryDocument STRING, deliveryDocumentType STRING, creationDate STRING, overallGoodsMovementStatus STRING, overallBillingStatus STRING)
- DeliveryItem (id STRING, deliveryDocument STRING, deliveryDocumentItem STRING, material STRING, actualDeliveryQuantity DOUBLE, referenceSdDocument STRING, referenceSdDocumentItem STRING)
- BillingDocument (billingDocument STRING, billingDocumentType STRING, creationDate STRING, totalNetAmount DOUBLE, transactionCurrency STRING, overallBillingStatus STRING)
- BillingDocumentItem (id STRING, billingDocument STRING, billingDocumentItem STRING, material STRING, billingQuantity DOUBLE, netAmount DOUBLE, referenceSdDocument STRING, referenceSdDocumentItem STRING)

EDGES:
- SOLD_TO (FROM SalesOrder TO Customer)
- HAS_ITEM_SO (FROM SalesOrder TO SalesOrderItem)
- ORDERS_PRODUCT (FROM SalesOrderItem TO Product)
- DELIVERY_FOR (FROM Delivery TO Customer)
- HAS_ITEM_DEL (FROM Delivery TO DeliveryItem)
- DELIVERS_PRODUCT (FROM DeliveryItem TO Product)
- FULFILLS_SO_ITEM (FROM DeliveryItem TO SalesOrderItem)
- BILLED_TO (FROM BillingDocument TO Customer)
- HAS_ITEM_BILL (FROM BillingDocument TO BillingDocumentItem)
- BILLS_PRODUCT (FROM BillingDocumentItem TO Product)
- BILLS_DELIVERY_ITEM (FROM BillingDocumentItem TO DeliveryItem)
- BILLS_SO_ITEM (FROM BillingDocumentItem TO SalesOrderItem)

User Query: {user_query}

Instructions:
1. If the user query is NOT about the dataset or general information, reply ONLY with exactly: "INVALID: This system is designed to answer questions related to the provided dataset only."
2. Otherwise, generate a Cypher query that answers the question. Return ONLY the Cypher query text, with NO markdown formatting, NO backticks, and NO explanations.
3. Use Kuzu's MATCH ... RETURN ... 
4. If asked "Which products are associated with the highest number of billing documents?", you can query: MATCH (p:Product)<-[:BILLS_PRODUCT]-(i:BillingDocumentItem) RETURN p.product, count(i) as c ORDER BY c DESC LIMIT 10
5. To identify sales orders with broken flows (e.g. delivered but not billed): MATCH (so:SalesOrder)-[:HAS_ITEM_SO]->(soi:SalesOrderItem)<-[:FULFILLS_SO_ITEM]-(di:DeliveryItem) WHERE NOT (di)<-[:BILLS_DELIVERY_ITEM]-() RETURN so.salesOrder LIMIT 10
"""

class ChatRequest(BaseModel):
    query: str

class ChatResponse(BaseModel):
    type: str # 'error', 'table', 'text'
    data: Optional[List[dict]] = None
    message: Optional[str] = None
    cypher: Optional[str] = None

@app.post("/api/chat", response_model=ChatResponse)
def handle_chat(req: ChatRequest):
    if not conn:
        return ChatResponse(type="error", message="Database not initialized.")
    if not genai_client:
        return ChatResponse(type="error", message="Gemini API Key missing.")
        
    prompt = SCHEMA_PROMPT.format(user_query=req.query)
    
    try:
        response = genai_client.models.generate_content(
            model='gemini-2.5-flash',
            contents=prompt,
        )
        llm_output = response.text.strip()
    except Exception as e:
        return ChatResponse(type="error", message=f"LLM Error: {str(e)}")

    if llm_output.startswith("INVALID:"):
        return ChatResponse(type="text", message="This system is designed to answer questions related to the provided dataset only.")
    
    cypher_query = llm_output.replace('```cypher', '').replace('```', '').strip()
    
    try:
        result = conn.execute(cypher_query)
        cols = result.get_column_names()
        data = []
        while result.has_next():
            row = result.get_next()
            row_dict = {}
            for i, col in enumerate(cols):
                val = row[i]
                if hasattr(val, '__dict__'):
                    val = str(val)
                row_dict[col] = val
            data.append(row_dict)
        
        explanation = "Query executed successfully."
        if data:
            data_str = json.dumps(data[:10], default=str)
            analysis_prompt = f"Given this user query: '{req.query}' and this JSON result data: {data_str}, summarize the answer in 1-2 natural language sentences without mentioning JSON. Be concise."
            try:
                exp_res = genai_client.models.generate_content(model='gemini-2.5-flash', contents=analysis_prompt)
                explanation = exp_res.text.strip()
            except Exception:
                pass

        return ChatResponse(
            type="table",
            data=data,
            message=explanation,
            cypher=cypher_query
        )
        
    except Exception as e:
        return ChatResponse(type="error", message=f"Cypher Error: {e}", cypher=cypher_query)

def node_to_dict(n):
    if not n: return {}
    # Kuzu returns dicts for nodes in python if it's new versions, or we just stringify
    if isinstance(n, dict): return n
    return str(n)
