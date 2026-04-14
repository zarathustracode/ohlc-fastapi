from pydantic import BaseModel

class OHLCV5M(BaseModel):
    ticker: str
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float
