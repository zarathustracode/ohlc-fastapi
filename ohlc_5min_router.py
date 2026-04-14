import asyncio

from fastapi import Depends, APIRouter, HTTPException, Query, Path, Body

from sqlalchemy.orm import Session
from sqlalchemy import exc

from database.connect import SessionLocal
from database.database import OHLCV5MModel

from models.ohlcv_5m import OHLCV5M  # Import your database session
from models.contract import Contract, ContractType, OhlcvRequest

from ib_insync import IB, Forex, Stock, Crypto, Option, util

#util.patchAsyncio()
#asyncio.get_event_loop().run_forever()

# Dependency to get the database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

ohlc_5min_router = APIRouter()

# Create OHLC 1-day data
@ohlc_5min_router.post("/")
def create_ohlc_1day(data: OHLCV5M, db: Session = Depends(get_db)):
    db_data = OHLCV5MModel(**data.dict())
    db.add(db_data)
    db.commit()
    db.refresh(db_data)
    return db_data

# Get OHLC 1-day data by ID
@ohlc_5min_router.get("/")
def read_ohlc_1day(db: Session = Depends(get_db)):
    data = db.query(OHLCV5MModel).all()
    if data is None:
        raise HTTPException(status_code=404, detail="OHLC 5-min data not found")
    return data

# Get OHLC 1-day data by ID
@ohlc_5min_router.get("/{data_id}")
def read_ohlc_1day(data_id: int, db: Session = Depends(get_db)):
    data = db.query(OHLCV5MModel).filter(OHLCV5MModel.id == data_id).first()
    if data is None:
        raise HTTPException(status_code=404, detail="OHLC 5-min data not found")
    return data

# Update OHLC 1-day data
@ohlc_5min_router.put("/{data_id}")
def update_ohlc_1day(data_id: int, data: OHLCV5M, db: Session = Depends(get_db)):
    db_data = db.query(OHLCV5MModel).filter(OHLCV5MModel.id == data_id).first()
    if db_data is None:
        raise HTTPException(status_code=404, detail="OHLC 5-min data not found")
    for key, value in data.dict().items():
        setattr(db_data, key, value)
    db.commit()
    db.refresh(db_data)
    return db_data

# Delete OHLC 1-day data by ID
@ohlc_5min_router.delete("/{data_id}")
def delete_ohlc_1day(data_id: int, db: Session = Depends(get_db)):
    data = db.query(OHLCV5MModel).filter(OHLCV5MModel.id == data_id).first()
    if data is None:
        raise HTTPException(status_code=404, detail="OHLC 5-min data not found")
    db.delete(data)
    db.commit()
    return {"message": "OHLC 5-min data deleted"}

# Function to retrieve 1-day OHLC data for a given ticker
async def retrieve_ohlc_data(request: OhlcvRequest):
    symbol = request.contract[0].symbol
    duration = request.duration
    currency = request.contract[0].currency
    contract_type = request.contract[0].contractType

    ib = IB()
    #await ib.connectAsync('127.0.0.1', 4002, 21)
    await ib.connectAsync('127.0.0.1', 7496, 21)



    if (contract_type == ContractType.stock):
        contract = Stock(symbol, "SMART", currency)
        bars = await ib.reqHistoricalDataAsync(
            contract=contract, 
            durationStr=duration,
            endDateTime='',
            barSizeSetting='5 mins',
            whatToShow='TRADES',
            useRTH=True,
            formatDate=1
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
            barSizeSetting='5 mins',
            whatToShow='AGGTRADES',
            useRTH=True,
            formatDate=1
        )

    ib.disconnect()

    return bars

# Function to store OHLC data in the database
def store_ohlc_data(data, db: Session):

    for bar in data:
        ohlc_data = OHLCV5MModel(
            ticker=data.contract.symbol,
            timestamp=bar.date,
            open=bar.open,
            high=bar.high,
            low=bar.low,
            close=bar.close,
            volume=bar.volume
        )
        try:
            db.add(ohlc_data)
            db.commit()
        except exc.IntegrityError as e:
            db.rollback()


# FastAPI route to retrieve and store OHLC data
@ohlc_5min_router.post("/ohlc_data/")
async def get_and_store_ohlc_data(request: OhlcvRequest, db: Session = Depends(get_db)):
    data = await retrieve_ohlc_data(request)
    store_ohlc_data(data, db)
    return {"message": "OHLC data retrieved and stored"}


@ohlc_5min_router.get("/update/")
async def update_all_data(db: Session = Depends(get_db)):
    data = db.query(OHLCV5MModel.ticker).distinct().all()
    data_list = list(map(lambda x: x[0], data))
    return data_list