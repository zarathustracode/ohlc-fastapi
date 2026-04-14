from pydantic import BaseModel

class BidAsk(BaseModel):
    ticker: str
    timestamp: str
    bid_price: float
    bid_size: float
    ask_price: float
    ask_size: float
