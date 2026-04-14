# Create a request model for retrieving OHLC data
from typing import List
from pydantic import BaseModel
from enum import Enum

class ContractType(Enum):
    stock = 0
    forex = 1
    option = 2
    crypto = 3
    index = 4



class Contract(BaseModel):
    symbol: str = "TSLA"
    currency: str = 'USD'
    contractType: ContractType = ContractType.stock


class OhlcvRequest(BaseModel):
    duration: str = '10 D'
    contract: List[Contract] = [Contract(),]

class TimeAndSalesRequest(BaseModel):
    duration: int = 60
    tick_number: int = 1000
    contract: List[Contract] = [Contract(),]


class ContractRequest(BaseModel):
    contract: List[Contract] = [Contract(),]