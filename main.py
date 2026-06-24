from fastapi import FastAPI, HTTPException, Depends
from fastapi.responses import HTMLResponse
from pydantic import BaseModel
from sqlalchemy import create_engine, Column, Integer, String, Float, ForeignKey
from sqlalchemy.orm import declarative_base, sessionmaker, Session
from sqlalchemy.exc import IntegrityError

DATABASE_URL = "sqlite:///./app.db"
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False})
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

class UserDB(Base):
    __tablename__ = "users"
    id = Column(Integer, primary_key=True, index=True)
    username = Column(String, unique=True, index=True)
    score = Column(Float, default=0.0)
    transaction_count = Column(Integer, default=0)

class TransactionDB(Base):
    __tablename__ = "transactions"
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    amount = Column(Float)
    idempotency_key = Column(String, unique=True, index=True)

Base.metadata.create_all(bind=engine)

app = FastAPI()

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

class TransactionRequest(BaseModel):
    user_id: int
    amount: float
    idempotency_key: str

@app.post("/transaction")
def create_transaction(req: TransactionRequest, db: Session = Depends(get_db)):
    if req.amount <= 0:
        raise HTTPException(status_code=400, detail="Amount must be greater than zero")
        
    user = db.query(UserDB).filter(UserDB.id == req.user_id).with_for_update().first()
    if not user:
        user = UserDB(id=req.user_id, username=f"User_{req.user_id}", score=0, transaction_count=0)
        db.add(user)
        db.commit()
        db.refresh(user)

    new_tx = TransactionDB(user_id=req.user_id, amount=req.amount, idempotency_key=req.idempotency_key)
    db.add(new_tx)
    
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Duplicate transaction detected")
        
    user.score += req.amount
    user.transaction_count += 1
    db.commit()
    
    return {"status": "success", "transaction_id": new_tx.id, "new_score": user.score}

@app.get("/summary/{user_id}")
def get_summary(user_id: int, db: Session = Depends(get_db)):
    user = db.query(UserDB).filter(UserDB.id == user_id).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "user_id": user.id, 
        "username": user.username, 
        "score": user.score, 
        "transactions": user.transaction_count
    }

@app.get("/ranking")
def get_ranking(db: Session = Depends(get_db)):
    users = db.query(UserDB).all()
    ranked_users = []
    
    for u in users:
        rank_score = (u.score * 0.7) + (u.transaction_count * 5.0)
        ranked_users.append({
            "user_id": u.id, 
            "username": u.username, 
            "rank_score": round(rank_score, 2)
        })
        
    ranked_users.sort(key=lambda x: x["rank_score"], reverse=True)
    return ranked_users

@app.get("/", response_class=HTMLResponse)
def serve_frontend():
    with open("index.html", "r") as f:
        return f.read()