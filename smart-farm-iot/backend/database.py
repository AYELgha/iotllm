from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker
from datetime import datetime
import os

# Database configuration
DATABASE_URL = os.getenv("DATABASE_URL", "sqlite:///./smart_farm.db")

engine = create_engine(
    DATABASE_URL,
    connect_args={"check_same_thread": False} if "sqlite" in DATABASE_URL else {}
)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base = declarative_base()

def get_db():
    """Database dependency"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

def init_db():
    """Initialize database and create tables"""
    Base.metadata.create_all(bind=engine)
    
    # Create default farm zones if they don't exist
    db = SessionLocal()
    try:
        from models import FarmZone
        
        existing_zones = db.query(FarmZone).count()
        if existing_zones == 0:
            default_zones = [
                FarmZone(
                    id="zone_1",
                    name="Greenhouse A",
                    description="Main greenhouse for tomatoes",
                    crop_type="tomatoes"
                ),
                FarmZone(
                    id="zone_2", 
                    name="Field B",
                    description="Outdoor field for corn",
                    crop_type="corn"
                ),
                FarmZone(
                    id="zone_3",
                    name="Greenhouse C",
                    description="Controlled environment for lettuce",
                    crop_type="lettuce"
                ),
                FarmZone(
                    id="zone_4",
                    name="Orchard D",
                    description="Apple orchard section",
                    crop_type="apples"
                )
            ]
            
            for zone in default_zones:
                db.add(zone)
            
            db.commit()
            print("Created default farm zones")
        
    except Exception as e:
        print(f"Error initializing database: {e}")
        db.rollback()
    finally:
        db.close()