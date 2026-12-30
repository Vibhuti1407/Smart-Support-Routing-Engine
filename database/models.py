from sqlalchemy import Column, Integer, String, Text, DateTime, Float, ForeignKey
from sqlalchemy.sql import func
from datetime import datetime
from database.connection import Base, engine, get_db_session
import hashlib

class User(Base):
    __tablename__ = 'users'
    __table_args__ = {'extend_existing': True}
    
    user_id = Column(Integer, primary_key=True, autoincrement=True)
    username = Column(String(50), unique=True, nullable=False)
    password_hash = Column(String(64), nullable=False)
    role = Column(String(50), nullable=False)  

class Ticket(Base):
    __tablename__ = 'tickets'
    __table_args__ = {'extend_existing': True}
    
    ticket_id = Column(Integer, primary_key=True, autoincrement=True)
    sender = Column(String(100), nullable=False)
    subject = Column(String(200), nullable=True)
    body = Column(Text, nullable=False)
    assigned_department = Column(String(100), nullable=False)
    priority = Column(String(20), nullable=False)       
    status = Column(String(20), default='Assigned')     
    arrival_time = Column(DateTime, default=datetime.now)
    completion_time = Column(DateTime, nullable=True)
    resolution_notes = Column(Text, nullable=True)

class Feedback(Base):
    """ Acts as the RL Reward / Fine-tuning Matrix Log.
        Every time a human reassigns a department, a row is appended here.
    """
    __tablename__ = 'rl_feedback'
    __table_args__ = {'extend_existing': True}
    
    feedback_id = Column(Integer, primary_key=True, autoincrement=True)
    ticket_id = Column(Integer, ForeignKey('tickets.ticket_id'), nullable=False)
    ai_predicted_dept = Column(String(100), nullable=False)
    human_corrected_dept = Column(String(100), nullable=False)
    reward_score = Column(Float, nullable=False)        
    timestamp = Column(DateTime, default=datetime.now)


# ==========================================
# SEEDING & SETUP ROUTINES
# ==========================================

def init_db():
    """Generates empty SQLite file if it doesn't exist and maps layout schema."""
    Base.metadata.create_all(bind=engine)

def seed_users():
    """Generates initial mock structural roles for test authentication purposes."""
    session = get_db_session()
    
    # Check if data already exists to avoid duplicated key entry errors
    if session.query(User).first() is not None:
        session.close()
        return

    def hash_pwd(pwd):
        return hashlib.sha256(str.encode(pwd)).hexdigest()

    # Define template users matching layout views
    mock_users = [
        User(username="manager_admin", password_hash=hash_pwd("manager123"), role="Manager"),
        User(username="tech_agent", password_hash=hash_pwd("tech123"), role="Technical Support"),
        User(username="billing_agent", password_hash=hash_pwd("billing123"), role="Billing & Finance"),
        User(username="logistics_agent", password_hash=hash_pwd("logistics123"), role="Logistics"),
        User(username="sales_agent", password_hash=hash_pwd("sales123"), role="Sales"),
        User(username="returns&ware_agent", password_hash=hash_pwd("r&w123"), role="Returns & Warehouse")

    ]
    
    session.add_all(mock_users)
    session.commit()
    session.close()
    print("Database initiated and seeded successfully with baseline users!")

if __name__ == "__main__":
    init_db()
    seed_users()