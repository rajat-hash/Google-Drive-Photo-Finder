from sqlalchemy import create_engine, Column, Integer, String, Float, ForeignKey, DateTime, Boolean, LargeBinary, JSON
from sqlalchemy.orm import declarative_base, sessionmaker, relationship
from datetime import datetime
from config import DATABASE_URL
import pickle

Base = declarative_base()

class IndexedFolder(Base):
    __tablename__ = 'indexed_folders'
    
    id = Column(String, primary_key=True) # MD5 Hash of folder_id
    folder_id = Column(String, nullable=False)
    drive_url = Column(String, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

class Person(Base):
    __tablename__ = 'persons'
    id = Column(String, primary_key=True) # e.g., "person_0"
    created_at = Column(DateTime, default=datetime.utcnow)
    
    faces = relationship("Face", back_populates="person")

class Photo(Base):
    __tablename__ = 'photos'
    id = Column(String, primary_key=True) # Google Drive File ID
    thumbnail_url = Column(String)
    folder_id = Column(String)
    created_at = Column(DateTime, default=datetime.utcnow)

    faces = relationship("Face", back_populates="photo")

class Face(Base):
    __tablename__ = 'faces'
    id = Column(Integer, primary_key=True, autoincrement=True)
    
    person_id = Column(String, ForeignKey('persons.id'))
    photo_id = Column(String, ForeignKey('photos.id'))
    
    index_pos = Column(Integer) # FAISS index position
    embedding = Column(LargeBinary, nullable=True) # Optional backup
    bbox = Column(JSON) # [x, y, w, h]
    is_high_yaw = Column(Boolean, default=False)
    
    person = relationship("Person", back_populates="faces")
    photo = relationship("Photo", back_populates="faces")

def init_db():
    engine = create_engine(DATABASE_URL)
    Base.metadata.create_all(engine)
    return engine

def get_session(engine):
    Session = sessionmaker(bind=engine)
    return Session()
