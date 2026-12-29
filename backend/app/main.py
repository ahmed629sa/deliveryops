import os, csv, io, hmac, hashlib, base64, json, time
from datetime import date
from fastapi import FastAPI, Depends, HTTPException, Header
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from sqlalchemy import create_engine, Column, Integer, String, Float, Date, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from pydantic import BaseModel
from typing import Optional

DATABASE_URL=os.getenv("DATABASE_URL","sqlite:///./deliveryops.db")
SECRET=os.getenv("SECRET_KEY","dev-change-me-in-production")
engine=create_engine(DATABASE_URL,connect_args={"check_same_thread":False} if DATABASE_URL.startswith("sqlite") else {})
SessionLocal=sessionmaker(bind=engine,autoflush=False)
Base=declarative_base()

class User(Base):
    __tablename__="users"; id=Column(Integer,primary_key=True); username=Column(String,unique=True,index=True); password_hash=Column(String); role=Column(String,default="admin")
class Employee(Base):
    __tablename__="employees"; id=Column(Integer,primary_key=True); name=Column(String); phone=Column(String,default=""); role=Column(String,default="driver"); status=Column(String,default="active"); salary=Column(Float,default=0)
class Vehicle(Base):
    __tablename__="vehicles"; id=Column(Integer,primary_key=True); plate=Column(String); model=Column(String,default=""); type=Column(String,default="car"); status=Column(String,default="active"); employee_id=Column(Integer,ForeignKey("employees.id"),nullable=True)
class Order(Base):
    __tablename__="orders"; id=Column(Integer,primary_key=True); customer=Column(String,default=""); address=Column(String,default=""); amount=Column(Float,default=0); status=Column(String,default="pending"); order_date=Column(Date,default=date.today); employee_id=Column(Integer,nullable=True); vehicle_id=Column(Integer,nullable=True)
class Fuel(Base):
    __tablename__="fuel"; id=Column(Integer,primary_key=True); vehicle_id=Column(Integer,nullable=True); litres=Column(Float,default=0); cost=Column(Float,default=0); fuel_date=Column(Date,default=date.today)
class Maintenance(Base):
    __tablename__="maintenance"; id=Column(Integer,primary_key=True); vehicle_id=Column(Integer,nullable=True); description=Column(String,default=""); cost=Column(Float,default=0); service_date=Column(Date,default=date.today)
class Salary(Base):
    __tablename__="salaries"; id=Column(Integer,primary_key=True); employee_id=Column(Integer,nullable=True); amount=Column(Float,default=0); month=Column(String,default=""); status=Column(String,default="paid")
class Attendance(Base):
    __tablename__="attendance"; id=Column(Integer,primary_key=True); employee_id=Column(Integer,nullable=True); work_date=Column(Date,default=date.today); status=Column(String,default="present"); hours=Column(Float,default=8)

Base.metadata.create_all(engine)
app=FastAPI(title="DeliveryOps API",version="0.1.0")
app.add_middleware(CORSMiddleware,allow_origins=["http://localhost:5173","http://127.0.0.1:5173"],allow_methods=["*"],allow_headers=["*"])

def db():
    s=SessionLocal()
    try: yield s
    finally: s.close()
def hash_pw(p): return hashlib.pbkdf2_hmac("sha256",p.encode(),b"deliveryops-salt",100000).hex()
def b64(x): return base64.urlsafe_b64encode(x).rstrip(b"=").decode()
def make_token(u):
    h=b64(json.dumps({"alg":"HS256"}).encode()); p=b64(json.dumps({"sub":u.username,"role":u.role,"exp":int(time.time())+86400}).encode())
    sig=b64(hmac.new(SECRET.encode(),f"{h}.{p}".encode(),hashlib.sha256).digest()); return f"{h}.{p}.{sig}"
def current_user(authorization:Optional[str]=Header(None),s:Session=Depends(db)):
    if not authorization or not authorization.startswith("Bearer "): raise HTTPException(401,"Login required")
    try:
        h,p,sig=authorization[7:].split(".")
        expected=b64(hmac.new(SECRET.encode(),f"{h}.{p}".encode(),hashlib.sha256).digest())
        if not hmac.compare_digest(sig,expected): raise ValueError()
        data=json.loads(base64.urlsafe_b64decode(p+"=="))
        if data["exp"]<time.time(): raise ValueError()
    except Exception: raise HTTPException(401,"Invalid or expired token")
    u=s.query(User).filter_by(username=data["sub"]).first()
    if not u: raise HTTPException(401,"User not found")
    return u

class AuthIn(BaseModel): username:str; password:str; role:str="admin"
@app.get("/api/health")
def health(): return {"status":"ok","app":"DeliveryOps"}
@app.post("/api/auth/register")
def register(data:AuthIn,s:Session=Depends(db)):
    if len(data.password)<6: raise HTTPException(400,"Password must be at least 6 characters")
    if s.query(User).filter_by(username=data.username).first(): raise HTTPException(400,"Username already exists")
    u=User(username=data.username,password_hash=hash_pw(data.password),role=data.role if data.role in ("admin","user") else "user"); s.add(u); s.commit()
    return {"token":make_token(u),"username":u.username,"role":u.role}
@app.post("/api/auth/login")
def login(data:AuthIn,s:Session=Depends(db)):
    u=s.query(User).filter_by(username=data.username).first()
    if not u or u.password_hash!=hash_pw(data.password): raise HTTPException(401,"Wrong username or password")
    return {"token":make_token(u),"username":u.username,"role":u.role}

RESOURCES={"employees":Employee,"vehicles":Vehicle,"orders":Order,"fuel":Fuel,"maintenance":Maintenance,"salaries":Salary,"attendance":Attendance}
def serialize(obj): return {c.name:(str(getattr(obj,c.name)) if isinstance(getattr(obj,c.name),date) else getattr(obj,c.name)) for c in obj.__table__.columns}
def clean(model,data):
    allowed={c.name for c in model.__table__.columns}-{"id"}; out={}
    for k,v in data.items():
        if k not in allowed: continue
        col=model.__table__.columns[k]
        if str(col.type)=="DATE" and isinstance(v,str) and v: v=date.fromisoformat(v)
        if v=="" : v=None
        out[k]=v
    return out

@app.get("/api/{resource}")
def list_items(resource:str,s:Session=Depends(db),u=Depends(current_user)):
    if resource=="dashboard": return dashboard(s,u)
    if resource not in RESOURCES: raise HTTPException(404,"Unknown resource")
    return [serialize(x) for x in s.query(RESOURCES[resource]).order_by(RESOURCES[resource].id.desc()).all()]
@app.post("/api/{resource}")
def create_item(resource:str,data:dict,s:Session=Depends(db),u=Depends(current_user)):
    if resource not in RESOURCES: raise HTTPException(404,"Unknown resource")
    obj=RESOURCES[resource](**clean(RESOURCES[resource],data)); s.add(obj); s.commit(); s.refresh(obj); return serialize(obj)
@app.put("/api/{resource}/{item_id}")
def update_item(resource:str,item_id:int,data:dict,s:Session=Depends(db),u=Depends(current_user)):
    if resource not in RESOURCES: raise HTTPException(404,"Unknown resource")
    obj=s.get(RESOURCES[resource],item_id)
    if not obj: raise HTTPException(404,"Not found")
    for k,v in clean(RESOURCES[resource],data).items(): setattr(obj,k,v)
    s.commit(); return serialize(obj)
@app.delete("/api/{resource}/{item_id}")
def delete_item(resource:str,item_id:int,s:Session=Depends(db),u=Depends(current_user)):
    if u.role!="admin": raise HTTPException(403,"Admin only")
    if resource not in RESOURCES: raise HTTPException(404,"Unknown resource")
    obj=s.get(RESOURCES[resource],item_id)
    if not obj: raise HTTPException(404,"Not found")
    s.delete(obj); s.commit(); return {"deleted":item_id}

@app.get("/api/dashboard")
def dashboard(s:Session=Depends(db),u=Depends(current_user)):
    orders=s.query(Order).all(); delivered=[o for o in orders if o.status in ("delivered","completed")]
    income=sum(o.amount or 0 for o in delivered); fuel=sum(x.cost or 0 for x in s.query(Fuel).all())
    maint=sum(x.cost or 0 for x in s.query(Maintenance).all()); salary=sum(x.amount or 0 for x in s.query(Salary).all())
    expenses=fuel+maint+salary
    return {"employees":s.query(Employee).count(),"vehicles":s.query(Vehicle).count(),"orders":len(orders),"delivered":len(delivered),
            "income":round(income,2),"fuel_cost":round(fuel,2),"maintenance_cost":round(maint,2),"salary_cost":round(salary,2),
            "expenses":round(expenses,2),"profit":round(income-expenses,2)}
@app.get("/api/reports/monthly")
def monthly(month:str="",s:Session=Depends(db),u=Depends(current_user)):
    # month format YYYY-MM; empty = all time
    def in_month(d): return (not month) or (d and str(d)[:7]==month)
    income=sum(o.amount or 0 for o in s.query(Order).all() if o.status in ("delivered","completed") and in_month(o.order_date))
    fuel=sum(x.cost or 0 for x in s.query(Fuel).all() if in_month(x.fuel_date))
    maint=sum(x.cost or 0 for x in s.query(Maintenance).all() if in_month(x.service_date))
    salary=sum(x.amount or 0 for x in s.query(Salary).all() if not month or x.month==month)
    expenses=fuel+maint+salary
    return {"month":month or "all","income":round(income,2),"fuel":round(fuel,2),"maintenance":round(maint,2),"salaries":round(salary,2),"expenses":round(expenses,2),"profit":round(income-expenses,2)}
@app.get("/api/export/{resource}.csv")
def export_csv(resource:str,s:Session=Depends(db),u=Depends(current_user)):
    if resource not in RESOURCES: raise HTTPException(404,"Unknown resource")
    rows=[serialize(x) for x in s.query(RESOURCES[resource]).all()]; out=io.StringIO()
    fields=[c.name for c in RESOURCES[resource].__table__.columns]
    w=csv.DictWriter(out,fieldnames=fields); w.writeheader(); w.writerows(rows)
    return StreamingResponse(io.BytesIO(out.getvalue().encode()),media_type="text/csv",headers={"Content-Disposition":f"attachment; filename={resource}.csv"})
