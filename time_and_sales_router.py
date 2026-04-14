import asyncio

from fastapi import Depends, APIRouter, HTTPException, Query, Path, Body

from sqlalchemy.orm import Session
from sqlalchemy import exc

from database.connect import SessionLocal
from database.database import TimeAndSalesModel

from models.time_and_sales import TimeAndSales  # Import your database session
from models.contract import Contract, ContractType, TimeAndSalesRequest

from ib_insync import IB, Forex, Stock, Crypto, Option, util

from datetime import datetime, timedelta

#util.patchAsyncio()
#asyncio.get_event_loop().run_forever()

# Dependency to get the database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

time_and_sales_router = APIRouter()

# Create OHLC 1-day data
@time_and_sales_router.post("/")
def create_ohlc_1day(data: TimeAndSales, db: Session = Depends(get_db)):
    db_data = TimeAndSalesModel(**data.dict())
    db.add(db_data)
    db.commit()
    db.refresh(db_data)
    return db_data

# Get OHLC 1-day data by ID
@time_and_sales_router.get("/")
def read_ohlc_1day(db: Session = Depends(get_db)):
    data = db.query(TimeAndSalesModel).all()
    if data is None:
        raise HTTPException(status_code=404, detail="OHLC 1-day data not found")
    return data

# Get OHLC 1-day data by ID
@time_and_sales_router.get("/{data_id}")
def read_ohlc_1day(data_id: int, db: Session = Depends(get_db)):
    data = db.query(TimeAndSalesModel).filter(TimeAndSalesModel.id == data_id).first()
    if data is None:
        raise HTTPException(status_code=404, detail="OHLC 1-day data not found")
    return data

# Update OHLC 1-day data
@time_and_sales_router.put("/{data_id}")
def update_ohlc_1day(data_id: int, data: TimeAndSales, db: Session = Depends(get_db)):
    db_data = db.query(TimeAndSalesModel).filter(TimeAndSalesModel.id == data_id).first()
    if db_data is None:
        raise HTTPException(status_code=404, detail="OHLC 1-day data not found")
    for key, value in data.dict().items():
        setattr(db_data, key, value)
    db.commit()
    db.refresh(db_data)
    return db_data

# Delete OHLC 1-day data by ID
@time_and_sales_router.delete("/{data_id}")
def delete_ohlc_1day(data_id: int, db: Session = Depends(get_db)):
    data = db.query(TimeAndSalesModel).filter(TimeAndSalesModel.id == data_id).first()
    if data is None:
        raise HTTPException(status_code=404, detail="OHLC 1-day data not found")
    db.delete(data)
    db.commit()
    return {"message": "OHLC 1-day data deleted"}

# Function to retrieve 1-day OHLC data for a given ticker
async def retrieve_ohlc_data(request: TimeAndSalesRequest):
    symbol = request.contract[0].symbol
    duration = request.duration
    currency = request.contract[0].currency
    contract_type = request.contract[0].contractType
    tick_number = request.tick_number

    ib = IB()
    #await ib.connectAsync('127.0.0.1', 4002, 21)
    await ib.connectAsync('127.0.0.1', 7496, 21)

    endDateTime = datetime.now()
    startDateTime = endDateTime -timedelta(seconds=duration)

    if (contract_type == ContractType.stock):
        contract = Stock(symbol, "SMART", currency)
        bars = await ib.reqHistoricalTicksAsync(
            contract=contract, 
            startDateTime=startDateTime,
            endDateTime=endDateTime,
            whatToShow='TRADES',
            useRth=False,
            numberOfTicks=tick_number,
        )

    elif (contract_type == ContractType.forex):
        contract = Forex(symbol)
    elif(contract_type == ContractType.option):
        contract = Option(symbol, '20231110', 240, 'C', 'SMART')
    elif(contract_type == ContractType.crypto):
        contract = Crypto(symbol, 'PAXOS', currency)
        bars = await ib.reqHistoricalDataAsync(
            contract=contract, 
            durationStr=duration,
            endDateTime='',
            barSizeSetting='1 day',
            whatToShow='AGGTRADES',
            useRTH=True,
            formatDate=1
        )

    ib.disconnect()

    return bars

# Function to store OHLC data in the database
def store_time_and_sales_data(data, request: TimeAndSalesRequest, db: Session):

    for time_and_sales_data in data:
        time_and_sales_data = TimeAndSalesModel(
            ticker=request.contract[0].symbol,
            timestamp=time_and_sales_data.time,
            price=time_and_sales_data.price,
            size=time_and_sales_data.size
        )
        try:
            db.add(time_and_sales_data)
            db.commit()
        except exc.IntegrityError as e:
            db.rollback()


# FastAPI route to retrieve and store OHLC data
@time_and_sales_router.post("/time_and_sales_data/")
async def get_and_store_ohlc_data(request: TimeAndSalesRequest, db: Session = Depends(get_db)):
    data = await retrieve_ohlc_data(request)
    store_time_and_sales_data(data, request, db)
    return {"message": "OHLC data retrieved and stored"}


@time_and_sales_router.get("/update/")
async def update_all_data(db: Session = Depends(get_db)):
    data = db.query(TimeAndSalesModel.ticker).distinct().all()
    data_list = list(map(lambda x: x[0], data))
    return data_list