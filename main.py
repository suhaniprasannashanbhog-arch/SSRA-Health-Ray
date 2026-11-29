import os, hashlib, secrets, hmac
from datetime import datetime,timedelta,date
from typing import Optional
from fastapi import FastAPI,Depends,HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.security import OAuth2PasswordBearer
from jose import jwt,JWTError
from pydantic import BaseModel,EmailStr,Field
from sqlalchemy import create_engine,String,Integer,Boolean,Date,DateTime,ForeignKey,Text
from sqlalchemy.orm import DeclarativeBase,Mapped,mapped_column,sessionmaker,Session,relationship
URL=os.getenv("DATABASE_URL","sqlite:///./ssra.db")
if URL.startswith("postgres://"): URL=URL.replace("postgres://","postgresql+psycopg://",1)
if URL.startswith("postgresql://"): URL=URL.replace("postgresql://","postgresql+psycopg://",1)
engine=create_engine(URL,connect_args={"check_same_thread":False} if URL.startswith("sqlite") else {},pool_pre_ping=True)
DB=sessionmaker(bind=engine,autoflush=False)
SECRET=os.getenv("SECRET_KEY","local-dev-secret-change-before-deploy")
oauth=OAuth2PasswordBearer(tokenUrl="/api/auth/login")
class Base(DeclarativeBase): pass
class User(Base):
 __tablename__="users"
 id:Mapped[int]=mapped_column(primary_key=True)
 first_name:Mapped[str]=mapped_column(String(80)); last_name:Mapped[str]=mapped_column(String(80))
 email:Mapped[str]=mapped_column(String(255),unique=True,index=True); phone:Mapped[str]=mapped_column(String(20))
 password_hash:Mapped[str]=mapped_column(String(255)); role:Mapped[str]=mapped_column(String(20))
 dob:Mapped[Optional[date]]=mapped_column(Date,nullable=True); address:Mapped[Optional[str]]=mapped_column(String(255),nullable=True)
 city:Mapped[Optional[str]]=mapped_column(String(100),nullable=True); blood_group:Mapped[Optional[str]]=mapped_column(String(3),nullable=True)
 available:Mapped[bool]=mapped_column(Boolean,default=True); last_donation:Mapped[Optional[date]]=mapped_column(Date,nullable=True)
 specialization:Mapped[Optional[str]]=mapped_column(String(120),nullable=True); hospital:Mapped[Optional[str]]=mapped_column(String(160),nullable=True)
 medical_reg_no:Mapped[Optional[str]]=mapped_column(String(100),nullable=True); verified:Mapped[bool]=mapped_column(Boolean,default=False)
 created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
class Request(Base):
 __tablename__="blood_requests"
 id:Mapped[int]=mapped_column(primary_key=True); patient_id:Mapped[int]=mapped_column(ForeignKey("users.id"))
 blood_group:Mapped[str]=mapped_column(String(3)); component:Mapped[str]=mapped_column(String(40)); units:Mapped[int]=mapped_column(Integer)
 urgency:Mapped[str]=mapped_column(String(20)); city:Mapped[str]=mapped_column(String(100)); hospital:Mapped[str]=mapped_column(String(160))
 needed_on:Mapped[Optional[date]]=mapped_column(Date,nullable=True); notes:Mapped[Optional[str]]=mapped_column(Text,nullable=True)
 status:Mapped[str]=mapped_column(String(30),default="open"); created_at:Mapped[datetime]=mapped_column(DateTime,default=datetime.utcnow)
 patient=relationship("User")
class Response(Base):
 __tablename__="donor_responses"
 id:Mapped[int]=mapped_column(primary_key=True); request_id:Mapped[int]=mapped_column(ForeignKey("blood_requests.id"))
 donor_id:Mapped[int]=mapped_column(ForeignKey("users.id")); response:Mapped[str]=mapped_column(String(20))
 donor=relationship("User")
class Recommendation(Base):
 __tablename__="recommendations"
 id:Mapped[int]=mapped_column(primary_key=True); request_id:Mapped[int]=mapped_column(ForeignKey("blood_requests.id"))
 doctor_id:Mapped[int]=mapped_column(ForeignKey("users.id")); recommendation:Mapped[str]=mapped_column(Text); notes:Mapped[Optional[str]]=mapped_column(Text,nullable=True)
 doctor=relationship("User")
Base.metadata.create_all(engine)
def dbdep():
 d=DB()
 try: yield d
 finally:d.close()
def hp(p):
 s=secrets.token_hex(16);return "pbkdf2$"+s+"$"+hashlib.pbkdf2_hmac("sha256",p.encode(),s.encode(),310000).hex()
def check(p,v):
 try:
  _,s,h=v.split("$");return hmac.compare_digest(h,hashlib.pbkdf2_hmac("sha256",p.encode(),s.encode(),310000).hex())
 except:return False
def me(token=Depends(oauth),d=Depends(dbdep)):
 try:u=d.get(User,int(jwt.decode(token,SECRET,algorithms=["HS256"])["sub"]))
 except Exception:raise HTTPException(401,"Invalid or expired login")
 if not u:raise HTTPException(401,"Account not found")
 return u
def role(*rs):
 def dep(u=Depends(me)):
  if u.role not in rs:raise HTTPException(403,"Permission denied")
  return u
 return dep
def pub(u):return {"id":u.id,"first_name":u.first_name,"last_name":u.last_name,"email":u.email,"phone":u.phone,"role":u.role,"city":u.city,"blood_group":u.blood_group,"available":u.available,"verified":u.verified,"specialization":u.specialization}
class Register(BaseModel):
 first_name:str;last_name:str;email:EmailStr;phone:str;password:str=Field(min_length=8);role:str
 dob:Optional[date]=None;address:Optional[str]=None;city:Optional[str]=None;blood_group:Optional[str]=None
 available:bool=True;last_donation:Optional[date]=None;specialization:Optional[str]=None;hospital:Optional[str]=None;medical_reg_no:Optional[str]=None
class Login(BaseModel):email:EmailStr;password:str
class BloodRequest(BaseModel):
 blood_group:str;component:str;units:int=Field(ge=1,le=20);urgency:str;city:str;hospital:str;needed_on:Optional[date]=None;notes:Optional[str]=None
class Availability(BaseModel):available:bool
class DonorReply(BaseModel):response:str
class DoctorNote(BaseModel):recommendation:str=Field(min_length=5);notes:Optional[str]=None
app=FastAPI(title="SSRA Health Ray API",version="1.0")
app.mount("/static",StaticFiles(directory="static"),name="static")
@app.get("/")
def home():return FileResponse("static/index.html")
@app.get("/health")
def health():return {"status":"ok"}
@app.post("/api/auth/register")
def register(x:Register,d=Depends(dbdep)):
 if x.role not in ["donor","patient","doctor"]:raise HTTPException(400,"Invalid role")
 if len("".join(c for c in x.phone if c.isdigit()))!=10:raise HTTPException(400,"Phone must contain 10 digits")
 if x.role=="donor" and x.blood_group not in ["O+","O-","A+","A-","B+","B-","AB+","AB-"]:raise HTTPException(400,"Select blood group")
 if d.query(User).filter_by(email=x.email.lower()).first():raise HTTPException(409,"Email already registered")
 data=x.model_dump(exclude={"password"});data["email"]=x.email.lower();data["password_hash"]=hp(x.password);data["verified"]=x.role!="doctor"
 u=User(**data);d.add(u);d.commit();return {"message":"Registered. Doctor accounts require admin verification."}
@app.post("/api/auth/login")
def login(x:Login,d=Depends(dbdep)):
 u=d.query(User).filter_by(email=x.email.lower()).first()
 if not u or not check(x.password,u.password_hash):raise HTTPException(401,"Incorrect email or password")
 if u.role=="doctor" and not u.verified:raise HTTPException(403,"Doctor account awaits admin verification")
 t=jwt.encode({"sub":str(u.id),"exp":datetime.utcnow()+timedelta(hours=12)},SECRET,algorithm="HS256")
 return {"access_token":t,"user":pub(u)}
@app.get("/api/me")
def profile(u=Depends(me)):return pub(u)
@app.patch("/api/donors/availability")
def set_availability(x:Availability,u=Depends(role("donor")),d=Depends(dbdep)):
 u.available=x.available;d.commit();return {"available":u.available}
@app.get("/api/donors")
def donors(blood_group:str,city:str,u=Depends(me),d=Depends(dbdep)):
 # Preliminary red-cell group filter only; blood bank testing remains mandatory.
 compat={"O-":["O-"],"O+":["O-","O+"],"A-":["A-","O-"],"A+":["A+","A-","O+","O-"],"B-":["B-","O-"],"B+":["B+","B-","O+","O-"],"AB-":["AB-","A-","B-","O-"],"AB+":["AB+","AB-","A+","A-","B+","B-","O+","O-"]}
 rows=d.query(User).filter(User.role=="donor",User.available==True,User.verified==True,User.blood_group.in_(compat.get(blood_group,[])),User.city.ilike("%"+city+"%")).limit(100).all()
 return [{"id":z.id,"first_name":z.first_name,"last_name":z.last_name,"blood_group":z.blood_group,"city":z.city} for z in rows]
@app.post("/api/requests")
def create_request(x:BloodRequest,u=Depends(role("patient")),d=Depends(dbdep)):
 if x.blood_group not in ["O+","O-","A+","A-","B+","B-","AB+","AB-"] or x.urgency not in ["normal","urgent","emergency"] or x.component not in ["red_blood_cells","platelets","plasma","whole_blood"]:raise HTTPException(400,"Invalid request fields")
 r=Request(patient_id=u.id,**x.model_dump());d.add(r);d.commit();d.refresh(r);return {"id":r.id,"status":r.status}
def view(r,with_patient=False):
 z={"id":r.id,"blood_group":r.blood_group,"component":r.component,"units":r.units,"urgency":r.urgency,"city":r.city,"hospital":r.hospital,"needed_on":str(r.needed_on) if r.needed_on else None,"status":r.status}
 if with_patient:z["patient"]={"first_name":r.patient.first_name,"last_name":r.patient.last_name}
 return z
@app.get("/api/requests")
def requests(u=Depends(me),d=Depends(dbdep)):
 q=d.query(Request)
 if u.role=="patient":q=q.filter_by(patient_id=u.id)
 if u.role=="donor":q=q.filter(Request.status.in_(["open","matched"]))
 return [view(r,u.role in ["donor","doctor","admin"]) for r in q.order_by(Request.created_at.desc()).limit(100).all()]
@app.post("/api/requests/{rid}/respond")
def respond(rid:int,x:DonorReply,u=Depends(role("donor")),d=Depends(dbdep)):
 if x.response not in ["accepted","declined"]:raise HTTPException(400,"Invalid response")
 r=d.get(Request,rid)
 if not r or r.status not in ["open","matched"]:raise HTTPException(404,"Request unavailable")
 old=d.query(Response).filter_by(request_id=rid,donor_id=u.id).first()
 if old:old.response=x.response
 else:d.add(Response(request_id=rid,donor_id=u.id,response=x.response))
 if x.response=="accepted":r.status="matched"
 d.commit();return {"message":"Response saved"}
@app.post("/api/requests/{rid}/recommendations")
def add_note(rid:int,x:DoctorNote,u=Depends(role("doctor")),d=Depends(dbdep)):
 if not d.get(Request,rid):raise HTTPException(404,"Request not found")
 d.add(Recommendation(request_id=rid,doctor_id=u.id,recommendation=x.recommendation,notes=x.notes));d.commit();return {"message":"Review saved"}
@app.get("/api/admin/doctors")
def pending(u=Depends(role("admin")),d=Depends(dbdep)):
 return [{"id":x.id,"name":x.first_name+" "+x.last_name,"email":x.email,"reg":x.medical_reg_no,"specialization":x.specialization,"hospital":x.hospital} for x in d.query(User).filter_by(role="doctor",verified=False).all()]
@app.post("/api/admin/doctors/{did}/verify")
def verify(did:int,u=Depends(role("admin")),d=Depends(dbdep)):
 x=d.get(User,did)
 if not x or x.role!="doctor":raise HTTPException(404,"Doctor not found")
 x.verified=True;d.commit();return {"message":"Verified"}
@app.get("/api/admin/users")
def users(u=Depends(role("admin")),d=Depends(dbdep)):
 return [{"id":x.id,"name":x.first_name+" "+x.last_name,"email":x.email,"role":x.role,"city":x.city} for x in d.query(User).limit(300).all()]
@app.on_event("startup")
def bootstrap_admin():
 email=os.getenv("ADMIN_EMAIL");password=os.getenv("ADMIN_PASSWORD")
 if email and password:
  d=DB()
  try:
   if not d.query(User).filter_by(email=email.lower()).first():
    d.add(User(first_name="System",last_name="Admin",email=email.lower(),phone="0000000000",password_hash=hp(password),role="admin",verified=True));d.commit()
  finally:d.close()
