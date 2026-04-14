from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker

from database import Base

# Replace 'your_database_url' with the actual database URL
DATABASE_URL = 'mysql://nebojsa:XZbVRYj3@localhost:3306/analysis'
engine = create_engine(DATABASE_URL)

# Create a Session class for database interactions
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

if __name__ == "__main__":
    # Call create_all() to create the database tables based on your models
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine, checkfirst=True)
    # You can also use this script to perform other database-related operations if needed

    print("Database tables have been created.")
