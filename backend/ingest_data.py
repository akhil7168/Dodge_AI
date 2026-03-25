import kuzu
import os
import json

DB_DIR = "kuzu_db"
DATA_DIR = "data/sap-o2c-data"

def init_db():
    print("Initializing Database...")
    db = kuzu.Database(DB_DIR)
    conn = kuzu.Connection(db)
    
    # Define Nodes
    try: conn.execute("CREATE NODE TABLE Customer (customer STRING, customerName STRING, PRIMARY KEY (customer))")
    except: pass
    try: conn.execute("CREATE NODE TABLE Product (product STRING, productType STRING, productGroup STRING, baseUnit STRING, PRIMARY KEY (product))")
    except: pass
    try: conn.execute("CREATE NODE TABLE SalesOrder (salesOrder STRING, salesOrderType STRING, salesOrganization STRING, totalNetAmount DOUBLE, transactionCurrency STRING, creationDate STRING, overallDeliveryStatus STRING, PRIMARY KEY (salesOrder))")
    except: pass
    try: conn.execute("CREATE NODE TABLE SalesOrderItem (id STRING, salesOrder STRING, salesOrderItem STRING, material STRING, requestedQuantity DOUBLE, netAmount DOUBLE, PRIMARY KEY (id))")
    except: pass
    try: conn.execute("CREATE NODE TABLE Delivery (deliveryDocument STRING, deliveryDocumentType STRING, creationDate STRING, overallGoodsMovementStatus STRING, overallBillingStatus STRING, PRIMARY KEY (deliveryDocument))")
    except: pass
    try: conn.execute("CREATE NODE TABLE DeliveryItem (id STRING, deliveryDocument STRING, deliveryDocumentItem STRING, material STRING, actualDeliveryQuantity DOUBLE, referenceSdDocument STRING, referenceSdDocumentItem STRING, PRIMARY KEY (id))")
    except: pass
    try: conn.execute("CREATE NODE TABLE BillingDocument (billingDocument STRING, billingDocumentType STRING, creationDate STRING, totalNetAmount DOUBLE, transactionCurrency STRING, overallBillingStatus STRING, PRIMARY KEY (billingDocument))")
    except: pass
    try: conn.execute("CREATE NODE TABLE BillingDocumentItem (id STRING, billingDocument STRING, billingDocumentItem STRING, material STRING, billingQuantity DOUBLE, netAmount DOUBLE, referenceSdDocument STRING, referenceSdDocumentItem STRING, PRIMARY KEY (id))")
    except: pass

    # Define Edges
    try: conn.execute("CREATE REL TABLE SOLD_TO (FROM SalesOrder TO Customer)")
    except: pass
    try: conn.execute("CREATE REL TABLE HAS_ITEM_SO (FROM SalesOrder TO SalesOrderItem)")
    except: pass
    try: conn.execute("CREATE REL TABLE ORDERS_PRODUCT (FROM SalesOrderItem TO Product)")
    except: pass
    
    try: conn.execute("CREATE REL TABLE DELIVERY_FOR (FROM Delivery TO Customer)")
    except: pass
    try: conn.execute("CREATE REL TABLE HAS_ITEM_DEL (FROM Delivery TO DeliveryItem)")
    except: pass
    try: conn.execute("CREATE REL TABLE DELIVERS_PRODUCT (FROM DeliveryItem TO Product)")
    except: pass
    try: conn.execute("CREATE REL TABLE FULFILLS_SO_ITEM (FROM DeliveryItem TO SalesOrderItem)")
    except: pass

    try: conn.execute("CREATE REL TABLE BILLED_TO (FROM BillingDocument TO Customer)")
    except: pass
    try: conn.execute("CREATE REL TABLE HAS_ITEM_BILL (FROM BillingDocument TO BillingDocumentItem)")
    except: pass
    try: conn.execute("CREATE REL TABLE BILLS_PRODUCT (FROM BillingDocumentItem TO Product)")
    except: pass
    try: conn.execute("CREATE REL TABLE BILLS_DELIVERY_ITEM (FROM BillingDocumentItem TO DeliveryItem)")
    except: pass
    try: conn.execute("CREATE REL TABLE BILLS_SO_ITEM (FROM BillingDocumentItem TO SalesOrderItem)")
    except: pass

    return conn

def safe_float(v):
    if v is None or v == "": return 0.0
    try: return float(v)
    except: return 0.0

def ingest_data(conn):
    print("Ingesting data...")
    # Load Customers
    customer_dir = os.path.join(DATA_DIR, "business_partners")
    for f in os.listdir(customer_dir):
        with open(os.path.join(customer_dir, f), 'r', encoding='utf-8') as file:
            for line in file:
                d = json.loads(line)
                name = d.get("businessPartnerName", "") or d.get("organizationBpName1", "")
                conn.execute("MERGE (c:Customer {customer: $cust}) ON MATCH SET c.customerName = $name ON CREATE SET c.customerName = $name", 
                             {"cust": d.get("customer", ""), "name": name})

    # Load Products
    prod_dir = os.path.join(DATA_DIR, "products")
    for f in os.listdir(prod_dir):
        with open(os.path.join(prod_dir, f), 'r', encoding='utf-8') as file:
            for line in file:
                d = json.loads(line)
                conn.execute("MERGE (p:Product {product: $prod}) ON MATCH SET p.productType=$pt, p.productGroup=$pg, p.baseUnit=$bu ON CREATE SET p.productType=$pt, p.productGroup=$pg, p.baseUnit=$bu", 
                             {"prod": d.get("product", ""), "pt": d.get("productType", ""), "pg": d.get("productGroup", ""), "bu": d.get("baseUnit", "")})

    # Load Sales Orders
    so_dir = os.path.join(DATA_DIR, "sales_order_headers")
    for f in os.listdir(so_dir):
        with open(os.path.join(so_dir, f), 'r', encoding='utf-8') as file:
            for line in file:
                d = json.loads(line)
                so = d.get("salesOrder")
                if not so: continue
                conn.execute("""
                    CREATE (s:SalesOrder {salesOrder: $so, salesOrderType: $st, salesOrganization: $sorg, totalNetAmount: $amt, transactionCurrency: $curr, creationDate: $cd, overallDeliveryStatus: $ds})
                """, {"so": so, "st": d.get("salesOrderType", ""), "sorg": d.get("salesOrganization", ""), "amt": safe_float(d.get("totalNetAmount")), "curr": d.get("transactionCurrency", ""), "cd": d.get("creationDate", ""), "ds": d.get("overallDeliveryStatus", "")})
                
                cust = d.get("soldToParty")
                if cust:
                    conn.execute("MATCH (s:SalesOrder {salesOrder: $so}), (c:Customer {customer: $cust}) CREATE (s)-[:SOLD_TO]->(c)", {"so": so, "cust": cust})

    # Load Sales Order Items
    soi_dir = os.path.join(DATA_DIR, "sales_order_items")
    for f in os.listdir(soi_dir):
        with open(os.path.join(soi_dir, f), 'r', encoding='utf-8') as file:
            for line in file:
                d = json.loads(line)
                so = d.get("salesOrder")
                item = d.get("salesOrderItem")
                if not so or not item: continue
                id = f"{so}_{item}"
                conn.execute("""
                    CREATE (i:SalesOrderItem {id: $id, salesOrder: $so, salesOrderItem: $item, material: $mat, requestedQuantity: $qty, netAmount: $amt})
                """, {"id": id, "so": so, "item": item, "mat": d.get("material", ""), "qty": safe_float(d.get("requestedQuantity")), "amt": safe_float(d.get("netAmount"))})
                
                conn.execute("MATCH (s:SalesOrder {salesOrder: $so}), (i:SalesOrderItem {id: $id}) CREATE (s)-[:HAS_ITEM_SO]->(i)", {"so": so, "id": id})
                mat = d.get("material")
                if mat:
                    conn.execute("MATCH (i:SalesOrderItem {id: $id}), (p:Product {product: $mat}) CREATE (i)-[:ORDERS_PRODUCT]->(p)", {"id": id, "mat": mat})

    # Load Deliveries
    del_dir = os.path.join(DATA_DIR, "outbound_delivery_headers")
    for f in os.listdir(del_dir):
        with open(os.path.join(del_dir, f), 'r', encoding='utf-8') as file:
            for line in file:
                d = json.loads(line)
                deliv = d.get("deliveryDocument")
                if not deliv: continue
                conn.execute("""
                    CREATE (del:Delivery {deliveryDocument: $deliv, deliveryDocumentType: $dtype, creationDate: $cd, overallGoodsMovementStatus: $gms, overallBillingStatus: $obs})
                """, {"deliv": deliv, "dtype": d.get("deliveryDocumentType", ""), "cd": d.get("creationDate", ""), "gms": d.get("overallGoodsMovementStatus", ""), "obs": d.get("overallBillingStatus", "")})
                
                cust = d.get("soldToParty")
                if cust:
                    conn.execute("MATCH (del:Delivery {deliveryDocument: $deliv}), (c:Customer {customer: $cust}) CREATE (del)-[:DELIVERY_FOR]->(c)", {"deliv": deliv, "cust": cust})

    # Load Delivery Items
    deli_dir = os.path.join(DATA_DIR, "outbound_delivery_items")
    for f in os.listdir(deli_dir):
        with open(os.path.join(deli_dir, f), 'r', encoding='utf-8') as file:
            for line in file:
                d = json.loads(line)
                deliv = d.get("deliveryDocument")
                item = d.get("deliveryDocumentItem")
                if not deliv or not item: continue
                id = f"{deliv}_{item}"
                refDoc = d.get("referenceSdDocument", "")
                refItem = d.get("referenceSdDocumentItem", "")
                
                conn.execute("""
                    CREATE (i:DeliveryItem {id: $id, deliveryDocument: $deliv, deliveryDocumentItem: $item, material: $mat, actualDeliveryQuantity: $qty, referenceSdDocument: $refDoc, referenceSdDocumentItem: $refItem})
                """, {"id": id, "deliv": deliv, "item": item, "mat": d.get("material", ""), "qty": safe_float(d.get("actualDeliveryQuantity")), "refDoc": refDoc, "refItem": refItem})
                
                conn.execute("MATCH (del:Delivery {deliveryDocument: $deliv}), (i:DeliveryItem {id: $id}) CREATE (del)-[:HAS_ITEM_DEL]->(i)", {"deliv": deliv, "id": id})
                mat = d.get("material")
                if mat:
                    conn.execute("MATCH (i:DeliveryItem {id: $id}), (p:Product {product: $mat}) CREATE (i)-[:DELIVERS_PRODUCT]->(p)", {"id": id, "mat": mat})
                if refDoc and refItem:
                    refId = f"{refDoc}_{refItem}"
                    conn.execute("MATCH (i:DeliveryItem {id: $id}), (si:SalesOrderItem {id: $refId}) CREATE (i)-[:FULFILLS_SO_ITEM]->(si)", {"id": id, "refId": refId})

    # Load Billing Documents
    bill_dir = os.path.join(DATA_DIR, "billing_document_headers")
    for f in os.listdir(bill_dir):
        with open(os.path.join(bill_dir, f), 'r', encoding='utf-8') as file:
            for line in file:
                d = json.loads(line)
                bill = d.get("billingDocument")
                if not bill: continue
                conn.execute("""
                    CREATE (b:BillingDocument {billingDocument: $bill, billingDocumentType: $btype, creationDate: $cd, totalNetAmount: $amt, transactionCurrency: $curr, overallBillingStatus: $obs})
                """, {"bill": bill, "btype": d.get("billingDocumentType", ""), "cd": d.get("creationDate", ""), "amt": safe_float(d.get("totalNetAmount")), "curr": d.get("transactionCurrency", ""), "obs": d.get("overallBillingStatus", "")})
                
                cust = d.get("soldToParty")
                if cust:
                    conn.execute("MATCH (b:BillingDocument {billingDocument: $bill}), (c:Customer {customer: $cust}) CREATE (b)-[:BILLED_TO]->(c)", {"bill": bill, "cust": cust})

    # Load Billing Document Items
    billi_dir = os.path.join(DATA_DIR, "billing_document_items")
    for f in os.listdir(billi_dir):
        with open(os.path.join(billi_dir, f), 'r', encoding='utf-8') as file:
            for line in file:
                d = json.loads(line)
                bill = d.get("billingDocument")
                item = d.get("billingDocumentItem")
                if not bill or not item: continue
                id = f"{bill}_{item}"
                refDoc = d.get("referenceSdDocument", "")
                refItem = d.get("referenceSdDocumentItem", "")
                
                conn.execute("""
                    CREATE (i:BillingDocumentItem {id: $id, billingDocument: $bill, billingDocumentItem: $item, material: $mat, billingQuantity: $qty, netAmount: $amt, referenceSdDocument: $refDoc, referenceSdDocumentItem: $refItem})
                """, {"id": id, "bill": bill, "item": item, "mat": d.get("material", ""), "qty": safe_float(d.get("billingQuantity")), "amt": safe_float(d.get("netAmount")), "refDoc": refDoc, "refItem": refItem})
                
                conn.execute("MATCH (b:BillingDocument {billingDocument: $bill}), (i:BillingDocumentItem {id: $id}) CREATE (b)-[:HAS_ITEM_BILL]->(i)", {"bill": bill, "id": id})
                mat = d.get("material")
                if mat:
                    conn.execute("MATCH (i:BillingDocumentItem {id: $id}), (p:Product {product: $mat}) CREATE (i)-[:BILLS_PRODUCT]->(p)", {"id": id, "mat": mat})
                if refDoc and refItem:
                    refId = f"{refDoc}_{refItem}"
                    # It could be referencing a DeliveryItem or SalesOrderItem
                    # We will attempt to link to DeliveryItem first, if not, SalesOrderItem
                    conn.execute("MATCH (i:BillingDocumentItem {id: $id}), (di:DeliveryItem {id: $refId}) CREATE (i)-[:BILLS_DELIVERY_ITEM]->(di)", {"id": id, "refId": refId})
                    conn.execute("MATCH (i:BillingDocumentItem {id: $id}), (si:SalesOrderItem {id: $refId}) CREATE (i)-[:BILLS_SO_ITEM]->(si)", {"id": id, "refId": refId})

    print("Data ingestion complete!")

if __name__ == "__main__":
    conn = init_db()
    ingest_data(conn)
