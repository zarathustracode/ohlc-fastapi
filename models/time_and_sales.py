from pydantic import BaseModel

class TimeAndSales(BaseModel):
    ticker: str
    timestamp: str
    price: float
    size: float
    direction: str  # Buy or Sell
