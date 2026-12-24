from pathlib import Path

from sqlalchemy import create_engine
from sqlalchemy.engine import URL
from sqlalchemy.orm import DeclarativeBase,sessionmaker

#locate the main project folder
project_root=Path(__file__).resolve().parent.parent

#database file location
db_path=project_root/"twiggy_genie.db"

#create database connection 
database_url=URL.create(drivername='sqlite',database=str(db_path))

engine=create_engine(database_url,connect_args={"check_same_thread":False})

#create database sessions
SessionLocal=sessionmaker(bind=engine,autoflush=False,autocommit=False)

#base class for all database models
class Base(DeclarativeBase):
    pass

#funtion to provide database sessions
def get_db():
    db=SessionLocal()
    
    try:
        yield db
    finally:
        db.close()
    
#test database connection
if __name__=="__main__":
    with engine.connect():
        print("DATABASE CONNECTION SUCCESSFUL")
    
    print("database location:",db_path)
