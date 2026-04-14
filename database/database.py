from sqlalchemy import UniqueConstraint, create_engine, Column, Float, String, Integer, DateTime, Index, ForeignKey
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()

class OHLCV1DModel(Base):
    __tablename__ = 'ohlc_1d_data'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(255))
    timestamp = Column(DateTime)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Float)

    # Add a UniqueConstraint to the timestamp column
    __table_args__ = (
        UniqueConstraint('timestamp', 'ticker', name='unique_timestamp'), 
        Index('idx_timestamp', 'timestamp'),  # Add an index for query optimization
        Index('idx_ticker', 'ticker'),
    )

class OHLCV1HModel(Base):
    __tablename__ = 'ohlc_1h_data'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(255))
    timestamp = Column(DateTime)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Float)

    # Add a UniqueConstraint to the timestamp column
    __table_args__ = (
        UniqueConstraint('timestamp', 'ticker', name='unique_timestamp'),
        Index('idx_timestamp', 'timestamp'),  # Add an index for query optimization
        Index('idx_ticker', 'ticker'),
    )

class OHLCV5MModel(Base):
    __tablename__ = 'ohlc_5m_data'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(255))
    timestamp = Column(DateTime)
    open = Column(Float)
    high = Column(Float)
    low = Column(Float)
    close = Column(Float)
    volume = Column(Float)

    # Add a UniqueConstraint to the timestamp column
    __table_args__ = (
        UniqueConstraint('timestamp', 'ticker', name='unique_timestamp'),
        Index('idx_timestamp', 'timestamp'),  # Add an index for query optimization
        Index('idx_ticker', 'ticker'),
    )

class TimeAndSalesModel(Base):
    __tablename__ = 'time_and_sales_data'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(255))
    timestamp = Column(DateTime)
    price = Column(Float)
    size = Column(Float)
    direction = Column(String(255))

    # Add a UniqueConstraint to the timestamp column
    __table_args__ = (
        Index('idx_timestamp', 'timestamp'),  # Add an index for query optimization
        Index('idx_ticker', 'ticker'),
    )

class BidAskModel(Base):
    __tablename__ = 'bid_ask_data'

    id = Column(Integer, primary_key=True, autoincrement=True)
    ticker = Column(String(255))
    timestamp = Column(DateTime)
    bid_price = Column(Float)
    bid_size = Column(Float)
    ask_price = Column(Float)
    ask_size = Column(Float)

    # Add a UniqueConstraint to the timestamp column
    __table_args__ = (
        UniqueConstraint('timestamp', 'ticker', name='unique_timestamp'),
        Index('idx_timestamp', 'timestamp'),  # Add an index for query optimization
        Index('idx_ticker', 'ticker'),
    )

class ContractModel(Base):
    __tablename__='contracts'

    id = Column(Integer, primary_key=True)
    ticker = Column(String(255))
    type = Column(String(255))
    currency = Column(String(255))

    fundamental_data = relationship('FundamentalData', uselist=False, back_populates='contract', cascade='all, delete-orphan')


class FundamentalData(Base):
    __tablename__='fundamental_data'

    id = Column(Integer, primary_key=True, autoincrement=True)

    contract_id = Column(Integer, ForeignKey('contracts.id', ondelete='CASCADE'))
    contract = relationship('ContractModel', back_populates='fundamental_data')

    total_current_asset = Column(Float)
    cash_flow_per_share = Column(Float) #mry
    dividend_per_share = Column(Float) #5-years
    ebit = Column(Float)
    earnings_before_taxes_normalized = Column(Float)
    eps_normalized = Column(Float)
    eps_excluding_extraordinary_items = Column(Float)
    eps_analyst_forecast = Column(Float)
    net_debt_issuance = Column(Float)
    net_stock_issuance = Column(Float)
    notes_short_term_debt = Column(Float)
    total_current_liabilities = Column(Float)
    net_income_common = Column(Float)
    cash_operating = Column(Float)
    pe_normalized = Column(Float)
    margin_pretax = Column(Float)
    revenue_per_share = Column(Float)
    return_on_assets = Column(Float)
    return_on_investment = Column(Float)
    capital_expenditures = Column(Float)
    financing_cash_flow_items = Column(Float)
    investing_cash_flow_items = Column(Float)
    interest_expense = Column(Float)
    operating_income = Column(Float)
    beta = Column(Float)
    currency = Column(String(255))
    dividend_growth_rate = Column(Float)
    eps_change = Column(Float) #Y/Y %
    eps_growth_rate = Column(Float) #5 years
    enterprise_value_current = Column(Float)
    enterprise_value_to_ebitda = Column(Float) #TTM
    week_fraction_52 = Column(Float)
    latest_available_date = Column(String(255))
    market_cap = Column(Float)
    net_debt = Column(Float)
    high_price = Column(Float) #12 months
    low_price = Column(Float) #12 months
    closing_price = Column(Float)
    pe_excluding_extraordinary_items = Column(Float)
    price_13week_change = Column(Float)
    price_1week_change = Column(Float)
    price_to_tangible_book = Column(Float)
    price_4week_change = Column(Float)
    price_52week_change = Column(Float)
    price_to_book = Column(Float)
    price_relative_sp500 = Column(Float)
    total_current_asset_quartal= Column(Float)
    book_value_per_share = Column(Float)
    cash_quartal = Column(Float)
    cash_per_share = Column(Float)
    current_ratio = Column(Float)
    ebit_quartal = Column(Float)
    ebitda_quartal = Column(Float)
    net_debt_issuance_quartal = Column(Float)
    net_stock_issuance_quartal = Column(Float)
    notes_short_term_debt_quartal = Column(Float)
    total_current_liabilities_quartal = Column(Float)
    debt_to_equity_long_term = Column(Float)
    interest_expense_quartal = Column(Float)
    cash_operating_quartal = Column(Float)
    price_to_revenue = Column(Float)
    price_to_cash_flow = Column(Float)
    quick_ratio = Column(Float)
    capital_expenditures_quartal = Column(Float)
    financing_cash_flow_items_quartal= Column(Float)
    investing_cash_flow_items_quartal= Column(Float)
    operating_income_quartal= Column(Float)
    total_assets_quartal= Column(Float)
    book_value_per_share_quartal= Column(Float)
    total_liability_quartal = Column(Float)
    total_equity_quartal= Column(Float)
    total_debt_to_equity = Column(Float)
    total_long_term_debt_quartal= Column(Float)
    revenue_change= Column(Float)
    revenue_growth_rate= Column(Float)
    cash_flow_per_share_ttm= Column(Float)
    dividends_per_share= Column(Float)
    ebitd= Column(Float)
    earnings_before_taxes= Column(Float)
    eps_change_ttm= Column(Float)
    eps_excluding_extraordinary_items_ttm= Column(Float)
    free_cash_flow_ttm= Column(Float)
    free_cash_flow_per_share= Column(Float)
    gross_margin = Column(Float)
    net_interest_coverage_ttm= Column(Float)
    inventory_turnover= Column(Float)
    net_income_common_gaap= Column(Float)
    net_income_per_employee_ttm= Column(Float)
    net_profit_margin= Column(Float)
    operating_margin= Column(Float)
    payout_ratio = Column(Float)
    price_to_sales= Column(Float)
    price_to_cash_flow_per_share= Column(Float)
    price_to_free_cash_flow_per_share= Column(Float)
    pretax_margin = Column(Float)
    receivables_turnover = Column(Float)
    revenue  = Column(Float)
    revenue_change_ttm = Column(Float)
    revenue_per_employee_ttm = Column(Float)
    revenue_per_share_ttm = Column(Float)
    return_on_assets_percent = Column(Float)
    return_on_equity = Column(Float)
    return_on_investment_percent = Column(Float)
    dividend_yield = Column(Float)
    dividend_yield_average = Column(Float)
