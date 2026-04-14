from pydantic import BaseModel

class OHLCV1H(BaseModel):
    ticker: str
    timestamp: str
    open: float
    high: float
    low: float
    close: float
    volume: float
