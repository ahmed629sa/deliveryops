import os, tempfile
os.environ["DATABASE_URL"]="sqlite:///"+tempfile.mktemp(suffix=".db")
from fastapi.testclient import TestClient
from app.main import app
c=TestClient(app)
def auth():
    r=c.post("/api/auth/register",json={"username":"ahmed","password":"secret123"})
    assert r.status_code==200, r.text
    return {"Authorization":"Bearer "+r.json()["token"]}
def test_health():
    assert c.get("/api/health").json()["status"]=="ok"
def test_flow():
    h=auth()
    e=c.post("/api/employees",json={"name":"Qasim","role":"driver","salary":2000},headers=h); assert e.status_code==200
    v=c.post("/api/vehicles",json={"plate":"STA-5741","model":"Hyundai i20","employee_id":e.json()["id"]},headers=h); assert v.status_code==200
    o=c.post("/api/orders",json={"customer":"Test","amount":100,"status":"delivered"},headers=h); assert o.status_code==200
    c.post("/api/fuel",json={"vehicle_id":v.json()["id"],"litres":10,"cost":30},headers=h)
    d=c.get("/api/dashboard",headers=h).json()
    assert d["employees"]==1 and d["income"]==100 and d["profit"]==70
    r=c.get("/api/reports/monthly",headers=h).json(); assert r["profit"]==70
    csv=c.get("/api/export/orders.csv",headers=h); assert csv.status_code==200 and "customer" in csv.text
    assert c.get("/api/employees").status_code==401
