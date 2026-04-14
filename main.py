import asyncio
#asyncio.get_event_loop().run_forever()
from fastapi import FastAPI
from ohlc_1d_router import ohlc_1d_router
from ohlc_1h_router import ohlc_1h_router
from ohlc_5min_router import ohlc_5min_router
from time_and_sales_router import time_and_sales_router
from dashboard import dashboard_router
from contract_router import contract_router
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

origins = ["*"]

app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(ohlc_1d_router, prefix="/ohlc-1D", tags=["OHLCV data 1 Day"])
app.include_router(ohlc_1h_router, prefix="/ohlc-1h", tags=["OHLCV data 1 hour"])
app.include_router(ohlc_5min_router, prefix="/ohlc-5min", tags=["OHLCV data 5 min"])
app.include_router(time_and_sales_router, prefix="/time_and_sales", tags=["Time and sales data"])
app.include_router(dashboard_router, prefix="/dashboard", tags=["Dashbord"])
app.include_router(contract_router, prefix="/contract", tags=["Contracts"])