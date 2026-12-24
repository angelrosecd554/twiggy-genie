
from .database import Base, engine

# Import models so SQLAlchemy registers all table definitions
from . import models


def initialize_database():
    Base.metadata.create_all(bind=engine)

    print("DATABASE TABLES CREATED SUCCESSFULLY!")

    print("\nAvailable tables:")

    for table_name in Base.metadata.tables:
        print("-", table_name)


if __name__ == "__main__":
    initialize_database()
