from fastapi import FastAPI, HTTPException, status, Request
from pydantic import BaseModel, Field, validator
from sqlalchemy import create_engine, Column, Integer, String, Boolean
from sqlalchemy.orm import declarative_base, sessionmaker
from sqlalchemy.exc import IntegrityError
from datetime import datetime

DATABASE_URL = "mysql+pymysql://root:password@localhost:3306/ecommerce_db"

engine = create_engine(DATABASE_URL)
SessionLocal = sessionmaker(bind=engine, autocommit=False, autoflush=False)
Base = declarative_base()

class ParkingSlotModel(Base):
    __tablename__ = "parking_slots"

    id = Column(Integer, primary_key=True, index=True)
    slot_code = Column(String(50), unique=True, nullable=False)
    zone_name = Column(String(255), nullable=False)
    max_weight = Column(Integer, nullable=False)
    is_available = Column(Boolean, default=True)

class ParkingSlotCreate(BaseModel):
    slot_code: str
    zone_name: str = Field(..., min_length=3)
    max_weight: int

    @validator("max_weight")
    def validate_weight(cls, v):
        if v <= 0:
            raise ValueError("max_weight must be greater than 0")
        return v

app = FastAPI()

def response_template(status_code, message, error, data, path):
    return {
        "statusCode": status_code,
        "message": message,
        "error": error,
        "data": data,
        "path": path,
        "timestamp": datetime.utcnow().isoformat()
    }

@app.post("/parking-slots", status_code=201)
def create_parking_slot(slot: ParkingSlotCreate, request: Request):
    db = SessionLocal()
    try:
        new_slot = ParkingSlotModel(
            slot_code=slot.slot_code,
            zone_name=slot.zone_name,
            max_weight=slot.max_weight
        )

        db.add(new_slot)
        db.commit()
        db.refresh(new_slot)

        return response_template(
            201,
            "Thêm vị trí đỗ xe thành công",
            None,
            {
                "id": new_slot.id,
                "slot_code": new_slot.slot_code,
                "zone_name": new_slot.zone_name,
                "max_weight": new_slot.max_weight,
                "is_available": new_slot.is_available
            },
            str(request.url.path)
        )

    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=400,
            detail="slot_code already exists"
        )

    except Exception as e:
        db.rollback()
        raise HTTPException(
            status_code=500,
            detail=str(e)
        )

    finally:
        db.close()

@app.get("/parking-slots")
def get_all_slots(request: Request):
    db = SessionLocal()
    try:
        slots = db.query(ParkingSlotModel).all()

        data = [
            {
                "id": s.id,
                "slot_code": s.slot_code,
                "zone_name": s.zone_name,
                "max_weight": s.max_weight,
                "is_available": s.is_available
            }
            for s in slots
        ]

        return response_template(
            200,
            "Lấy danh sách thành công",
            None,
            data,
            str(request.url.path)
        )

    finally:
        db.close()

@app.get("/parking-slots/{slot_id}")
def get_slot_detail(slot_id: int, request: Request):
    db = SessionLocal()
    try:
        slot = db.query(ParkingSlotModel).filter(
            ParkingSlotModel.id == slot_id
        ).first()

        if not slot:
            raise HTTPException(
                status_code=404,
                detail="Parking slot not found"
            )

        return response_template(
            200,
            "Lấy chi tiết thành công",
            None,
            {
                "id": slot.id,
                "slot_code": slot.slot_code,
                "zone_name": slot.zone_name,
                "max_weight": slot.max_weight,
                "is_available": slot.is_available
            },
            str(request.url.path)
        )

    finally:
        db.close()