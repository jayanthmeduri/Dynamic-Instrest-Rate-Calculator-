import os
import json
import redis
from fastapi import FastAPI, Request, Depends, HTTPException, status, Form, Body
from fastapi.responses import HTMLResponse, JSONResponse,FileResponse
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from fastapi.security import OAuth2PasswordBearer
from jose import JWTError, jwt
from sqlalchemy import create_engine, Column, Integer, String
from sqlalchemy.orm import sessionmaker, declarative_base, Session
from datetime import datetime, timedelta
from passlib.context import CryptContext
from max import BPSTree  # Custom BPS logic
from market_trends import run_trend_analysis
from transaction_history import advanced_customer_rating
from fastapi.middleware.cors import CORSMiddleware
from dynamic_rag.jachurao.backend.fd import fd_main #calculates fd
from dynamic_rag.jachurao.backend.home_loan import calculate_hl_interest_rate #calculates home loan interest rate
# from dynamic_rag.jachurao.backend.chatbot import model, initial_context, fd_context, loan_context 
from dynamic_rag.jachurao.backend.rag import calculate_weights #calculates weights
from dynamic_rag.jachurao.backend.pdf_generator import generate_summary #generates pdf
from dynamic_rag.jachurao.backend.chatbot import exit_chatbot,store_context_to_cache
# ===================== Redis Setup =====================
redis_client = redis.Redis(host='127.0.0.1', port=6379, db=0, decode_responses=True)


# app.add_middleware(
#     CORSMiddleware,
#     allow_origins=["*"],  # Or specify ["http://localhost:5173"] for Vite dev
#     allow_credentials=True,
#     allow_methods=["*"],
#     allow_headers=["*"],
# )
# ===================== JWT Config =====================
SECRET_KEY = "hisbdvisnoidnvsbodinvjdfoi"
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 180
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="token")

# ===================== Password Hashing =====================
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

# ===================== Database Setup =====================
DB_FILE = "sqlite:///./database.db"
engine = create_engine(DB_FILE, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

# ===================== Jinja Template Setup =====================
templates = Jinja2Templates(directory="templates")


# run_trend_analysis()
# def advanced_customer_rating(
#     overdrafts, avg_balance, transactions, deposits, missed_emis, late_charges,
#     stats = {
#         'avg_balance_mean': 30000, 'avg_balance_std': 15000,
#         'transactions_mean': 30, 'transactions_std': 10,
#         'deposits_mean': 25000, 'deposits_std': 8000
#     }
# ):

# ===================== FastAPI App =====================
app = FastAPI()

app.add_middleware(
     CORSMiddleware,
     allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
     allow_credentials=True,
     allow_methods=["*"],
     allow_headers=["*"],
)

# ===================== Models =====================
class cus_details(Base):
     __tablename__ = "cus_details"
     acc_no = Column(Integer, primary_key=True, index=True)
     credit_score = Column(Integer, nullable=False)
     age = Column(Integer, nullable=False)
     cus_ass = Column(Integer, nullable=False)
     risk_rating = Column(Integer, nullable=False)

     def to_dict(self):
          return {
               "acc_no": self.acc_no,
               "credit_score": self.credit_score,
               "age": self.age,
               "cus_ass": self.cus_ass,
               "risk_rating": self.risk_rating,
          }

class Users(Base):
     __tablename__ = "users"
     acc_no = Column(Integer, primary_key=True, index=True)
     password = Column(String(128), nullable=False)
     name = Column(String(50), nullable=False)
     age = Column(Integer, nullable=False)

     def to_dict(self):
          return {
               "acc_no": self.acc_no,
               "password":self.password,
               "name": self.name,
               "age": self.age,
          }

class TransHistory(Base):
     __tablename__ = "trans_history"
     
     acc_no = Column(Integer, primary_key=True, index=True)
     overdrafts = Column(Integer)
     avg_balance = Column(Integer)
     transactions = Column(Integer)
     deposits = Column(Integer)
     missed_emis = Column(Integer)
     late_charges = Column(Integer)

     def to_dict(self):
          return {
               "acc_no": self.acc_no,
               "overdrafts": self.overdrafts,
               "avg_balance": self.avg_balance,
               "transactions": self.transactions,
               "deposits": self.deposits,
               "missed_emis": self.missed_emis,
               "late_charges": self.late_charges,
          }


Base.metadata.create_all(bind=engine)

# ===================== Helper Functions =====================
def get_db():
     db = SessionLocal()
     try:
          yield db
     finally:
          db.close()

def store_cache(acc_no: int, db: Session):
     cus_detail = db.query(cus_details).filter(cus_details.acc_no == acc_no).first()
     trans_hist= db.query(TransHistory).filter(TransHistory.acc_no == acc_no).first()
     if cus_detail and trans_hist:
          cus_detail = cus_detail.to_dict()
          trans_hist =trans_hist.to_dict()
          # user_details=get_cache(acc_no)
          trend_score=run_trend_analysis()
          cuss_score = advanced_customer_rating(trans_hist['overdrafts'], trans_hist['avg_balance'], trans_hist['transactions'], trans_hist['deposits'], trans_hist['missed_emis'], trans_hist['late_charges'])
          store={
               
               "credit_score": cus_detail['credit_score'],
               "age": cus_detail['age'],
               "past_trans":trans_hist["transactions"],
               "trend_score": trend_score,
               "cuss_score": cuss_score,
               "risk_rating": cus_detail['risk_rating'],
          }
          
          # redis_client.setex("trend_score", 3600, json.dumps(trend_score))
          # redis_client.setex(f'cuss_score_{acc_no}', 3600, json.dumps(cuss_score))
          redis_client.setex(f'cus_details_{acc_no}', 3600, json.dumps(store))

def get_cache(acc_no: int):
     value = redis_client.get(f'cus_details_{acc_no}')
     return json.loads(value) if value else None

def create_access_token(data: dict, expires_delta: timedelta | None = None):
     to_encode = data.copy()
     expire = datetime.utcnow() + (expires_delta or timedelta(minutes=15))
     to_encode.update({"exp": expire})
     return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)

def verify_password(plain_password, hashed_password):
     return pwd_context.verify(plain_password, hashed_password)

def get_password_hash(password):
     return pwd_context.hash(password)

def get_current_user(token: str = Depends(oauth2_scheme), db: Session = Depends(get_db)):
     credentials_exception = HTTPException(
          status_code=status.HTTP_401_UNAUTHORIZED,
          detail="Could not validate credentials",
     )
     try:
          payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
          acc_no = payload.get("sub")
          if acc_no is None:
               raise credentials_exception
     except JWTError:
          raise credentials_exception
     user = db.query(cus_details).filter(cus_details.acc_no == int(acc_no)).first()
     if user is None:
          raise credentials_exception
     return user

# ===================== BPS Tree =====================
bps = BPSTree()

# ===================== API Routes =====================
@app.get("/", response_class=HTMLResponse)
async def login_page(request: Request):
     return templates.TemplateResponse("login.html", {"request": request})

@app.post("/")
async def login(acc_no: int = Form(...), password: str = Form(...), db: Session = Depends(get_db)):
     user = db.query(Users).filter(Users.acc_no == acc_no).first()
     print(user.to_dict(),password)
     if user and user.password == password:
          token = create_access_token(
               data={"sub": str(user.acc_no)},
               expires_delta=timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
          )
          store_cache(user.acc_no, db)
          
          calculate_weights()
          return JSONResponse(content={"jwt": token})
     # on login call fd.py home loan.py

     raise HTTPException(status_code=400, detail="Invalid credentials")

@app.get("/api/user_details")
async def get_user_details(user: cus_details = Depends(get_current_user),db: Session = Depends(lambda: SessionLocal())):
     acc_no = user.acc_no
     cached = get_cache(acc_no)
     if cached:
          return cached
     user = db.query(cus_details).filter(cus_details.acc_no == acc_no).first()
     if user:
          store_cache(user.acc_no, db)
          return user.to_dict()
     raise HTTPException(status_code=404, detail="User not found")

@app.post("/api/analysis")
async def analyse(loan_amount: int,tenure: int,user: cus_details = Depends(get_current_user)):
     print("from analyse")
     user_detials = get_cache(user.acc_no)
     loan_input = {"tenure": tenure,
        "principal": loan_amount}
     fd=fd_main(user_detials,loan_input)
     print(type(user_detials))
     user_detials = get_cache(user.acc_no)
     print(user_detials)
     hmir=calculate_hl_interest_rate(user_detials,loan_input)
     return {"fd": fd, "hmir": hmir}



     # score = bps.calculate_bps(user.to_dict(), loan_amount=loan_amount, tenure=tenure)
     # trend_score=run_trend_analysis()
     # user_details=get_cache(user.acc_no)
     # redis_client.setex("trend_score", 3600, json.dumps(trend_score))
     # cuss_score = advanced_customer_rating(user_details['overdrafts'], user_details['avg_balance'], user_details['transactions'], user_details['deposits'], user_details['missed_emis'], user_details['late_charges'])
     # redis_client.setex(f'cuss_score_{user.acc_no}', 3600, json.dumps(cuss_score))
     # # need to add slm to calculate the score
     # return {"trend_score": trend_score, "cus_score": cuss_score, "user_detials":user_details}
# fd_call ,fd_summary updated
CACHE_FILE = "R:/download/Aku/Aku/dynamic_rag/cache.txt" 
@app.get("/api/download")
async def download(user: cus_details = Depends(get_current_user),db: Session = Depends(lambda: SessionLocal())):
     with open(CACHE_FILE, "w", encoding="utf-8") as file:
          with open("R:/download/Aku/Aku/dynamic_rag/predefined_cache.txt", "r", encoding="utf-8") as f:
               file_content = f.read()
               file.write(file_content)
     generate_summary()
     file_path = "summary.txt"
     return FileResponse(
          path=file_path,
          media_type="application/octet-stream",
          filename="summary.txt"  # or "loan_summary.pdf"
     )

@app.patch("/api/generate_user_pdf")
async def clear_cache(context: dict = Body(...),user: cus_details = Depends(get_current_user)):
     ''' 
     context
     {
          "convo:[{
                    User: what is my loan intrest rate,
                    Gemini: Your loan interest rate is 7.72%.
                    }]
     }
     '''
     store_context_to_cache(context)
     # exit_chatbot()
     file_path = "summary.txt" 
     return FileResponse(
          path=file_path,
          media_type="application/octet-stream",
          filename="summary.txt"  # or "loan_summary.pdf"
     )