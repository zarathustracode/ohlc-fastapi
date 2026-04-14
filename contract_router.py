import asyncio
#asyncio.get_event_loop().run_forever()

from fastapi import Depends, APIRouter, HTTPException, Query, Path, Body

from sqlalchemy.orm import Session
from sqlalchemy import exc

from database.connect import SessionLocal
from database.database import ContractModel, FundamentalData

from ib_insync import IB, Forex, Stock, Crypto, Option, util

util.patchAsyncio()

from models.contract import ContractRequest, ContractType

def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()

contract_router = APIRouter()


# Store contract details
def store_contract_data(data, db: Session, request: ContractRequest):

    for ticker in data:

        contract_data = ContractModel( 
            id = ticker.conId,
            ticker = ticker.contract.symbol,
            type = ticker.contract.secType,
            currency = ticker.contract.currency)
        

        if (request.contract[0].contractType == ContractType.stock):
        
            fundamental_data = FundamentalData()

            if hasattr(ticker, 'fundamentalRatios'):
                fundamental_data.net_profit_margin= getattr(ticker.fundamentalRatios, 'TTMNPMGN', None) if hasattr(ticker.fundamentalRatios, 'TTMNPMGN') else None,

            contract_data.fundamental_data = fundamental_data

        try:
            db.add(contract_data)
            db.commit()
        except exc.IntegrityError as e:
            db.rollback()


# Store contract details
def store_contract(contract, db: Session, request: ContractRequest):

        contract_model = ContractModel( 
            id = contract.conId,
            ticker = contract.symbol,
            type = contract.secType,
            currency = contract.currency)
        try:
            db.add(contract_model)
            db.commit()
        except exc.IntegrityError as e:
            db.rollback()


async def retrieve_contract(request: ContractRequest):
    symbol = request.contract[0].symbol
    currency = request.contract[0].currency
    contract_type = request.contract[0].contractType

    ib = IB()
    await ib.connectAsync('127.0.0.1', 7496, 21)

    if (contract_type == ContractType.stock):
        contract = Stock(symbol, "SMART", currency)
    elif (contract_type == ContractType.forex):
        contract = Forex(symbol)
    elif(contract_type == ContractType.option):
        contract = Option(symbol, '20231110', 240, 'C', 'SMART')
    elif(contract_type == ContractType.crypto):
        contract = Crypto(symbol, 'PAXOS', currency)

    contracts = await ib.qualifyContractsAsync(contract)

    ib.disconnect()

    return contracts[0]


# Function to retrieve 1-day OHLC data for a given ticker
async def retrieve_contract_data(contract):

    ib = IB()
    await ib.connectAsync('127.0.0.1', 7496, 21)

    ticker = ib.reqMktData(contract, "258")
    ib.sleep(5)

    ib.disconnect()

    return ticker



# FastAPI route to retrieve and store OHLC data
@contract_router.post("/contract_data/")
async def get_and_store_contract_data(request: ContractRequest, db: Session = Depends(get_db)):
    #data = await retrieve_contract_data(request)
    #store_contract_data([data], db, request)
    contract = await retrieve_contract(request)
    store_contract(contract, db, request)
    return {"message": "Contract data retrieved and stored"}




# total_current_asset = ticker.fundamentalRatios.AATCA,
# cash_flow_per_share = ticker.fundamentalRatios.ACFSHR,
# dividend_per_share = ticker.fundamentalRatios.ADIV5YAVG,
# ebit = ticker.fundamentalRatios.AEBIT,
# earnings_before_taxes_normalized = ticker.fundamentalRatios.AEBTNORM,
# eps_normalized = ticker.fundamentalRatios.AEPSNORM,
# eps_excluding_extraordinary_items = ticker.fundamentalRatios.AEPSXCLXOR,
# eps_analyst_forecast = ticker.fundamentalRatios.AFEEPSNTM,
# net_debt_issuance = ticker.fundamentalRatios.AFPRD,
# net_stock_issuance = ticker.fundamentalRatios.AFPSS,
# notes_short_term_debt = ticker.fundamentalRatios.ALSTD,
# total_current_liabilities = ticker.fundamentalRatios.ALTCL,
# net_income_common = ticker.fundamentalRatios.ANIACNORM,
# cash_operating = ticker.fundamentalRatios.AOTLO,
# pe_normalized = ticker.fundamentalRatios.APENORM,
# margin_pretax = ticker.fundamentalRatios.APTMGNPCT,
# revenue_per_share = ticker.fundamentalRatios.AREVPS,
# return_on_assets = ticker.fundamentalRatios.AROAPCT,
# return_on_investment = ticker.fundamentalRatios.AROIPCT,
# capital_expenditures = ticker.fundamentalRatios.ASCEX,
# financing_cash_flow_items = ticker.fundamentalRatios.ASFCF,
# investing_cash_flow_items = ticker.fundamentalRatios.ASICF,
# interest_expense = ticker.fundamentalRatios.ASINN,
# operating_income = ticker.fundamentalRatios.ASOPI,
# beta = ticker.fundamentalRatios.BETA,
# currency = ticker.fundamentalRatios.CURRENCY,
# dividend_growth_rate = ticker.fundamentalRatios.DIVGRPCT,
# eps_change = ticker.fundamentalRatios.EPSCHNGYR,
# eps_growth_rate = ticker.fundamentalRatios.EPSTRENDGR,
# enterprise_value_current = ticker.fundamentalRatios.EV_Cur,
# enterprise_value_to_ebitda = ticker.fundamentalRatios.EV2EBITDA_Cur,
# week_fraction_52 = ticker.fundamentalRatios.Frac52Wk,
# latest_available_date = ticker.fundamentalRatios.LATESTADATE,
# market_cap = ticker.fundamentalRatios.MKTCAP,
# net_debt = ticker.fundamentalRatios.NetDebt_I,
# high_price = ticker.fundamentalRatios.NHIG,
# low_price = ticker.fundamentalRatios.NLOW,
# closing_price = ticker.fundamentalRatios.NPRICE,
# pe_excluding_extraordinary_items = ticker.fundamentalRatios.PEEXCLXOR,
# price_13week_change = ticker.fundamentalRatios.PR13WKPCT,
# price_1week_change = ticker.fundamentalRatios.PR1WKPCT,
# price_to_tangible_book = ticker.fundamentalRatios.PR2TANBK,
# price_4week_change = ticker.fundamentalRatios.PR4WKPCT,
# price_52week_change = ticker.fundamentalRatios.PR52WKPCT,
# price_to_book = ticker.fundamentalRatios.PRICE2BK,
# price_relative_sp500 = ticker.fundamentalRatios.PRYTDPCTR,
# total_current_asset_quartal= ticker.fundamentalRatios.QATCA,
# book_value_per_share = ticker.fundamentalRatios.QBVPS,
# cash_quartal = ticker.fundamentalRatios.QCASH,
# cash_per_share = ticker.fundamentalRatios.QCSHPS,
# current_ratio = ticker.fundamentalRatios.QCURRATIO,
# ebit_quartal = ticker.fundamentalRatios.QEBIT,
# ebitda_quartal = ticker.fundamentalRatios.QEBITDA,
# net_debt_issuance_quartal = ticker.fundamentalRatios.QFPRD,
# net_stock_issuance_quartal = ticker.fundamentalRatios.QFPSS,
# notes_short_term_debt_quartal = ticker.fundamentalRatios.QLSTD,
# total_current_liabilities_quartal = ticker.fundamentalRatios.QLTCL,
# debt_to_equity_long_term = ticker.fundamentalRatios.QLTD2EQ,
# cash_operating_quartal = ticker.fundamentalRatios.QOTLO,
# price_to_revenue = ticker.fundamentalRatios.QPR2REV,
# price_to_cash_flow = ticker.fundamentalRatios.QPRCFPS,
# quick_ratio = ticker.fundamentalRatios.QQUICKRATI,
# capital_expenditures_quartal = ticker.fundamentalRatios.QSCEX,
# financing_cash_flow_items_quartal= ticker.fundamentalRatios.QSFCF,
# investing_cash_flow_items_quartal= ticker.fundamentalRatios.QSICF,
# interest_expense_quartal = ticker.fundamentalRatios.QSINN,
# operating_income_quartal= ticker.fundamentalRatios.QSOPI,
# total_assets_quartal= ticker.fundamentalRatios.QTA,
# book_value_per_share_quartal= ticker.fundamentalRatios.QTANBVPS,
# total_liability_quartal = ticker.fundamentalRatios.QTL,
# total_equity_quartal= ticker.fundamentalRatios.QTOTCE,
# total_debt_to_equity = ticker.fundamentalRatios.QTOTD2EQ,
# total_long_term_debt_quartal= ticker.fundamentalRatios.QTOTLTD,
# revenue_change= ticker.fundamentalRatios.REVCHNGYR,
# revenue_growth_rate= ticker.fundamentalRatios.REVTRENDGR,
# cash_flow_per_share_ttm= ticker.fundamentalRatios.TTMCFSHR,
# dividends_per_share= ticker.fundamentalRatios.TTMDIVSHR,
# ebitd= ticker.fundamentalRatios.TTMEBITD,
# earnings_before_taxes= ticker.fundamentalRatios.TTMEBT,
# eps_change_ttm= ticker.fundamentalRatios.TTMEPSCHG,
# eps_excluding_extraordinary_items_ttm= ticker.fundamentalRatios.TTMEPSXCLX,
# free_cash_flow_ttm= ticker.fundamentalRatios.TTMFCF,
# free_cash_flow_per_share= ticker.fundamentalRatios.TTMFCFSHR,
# gross_margin = ticker.fundamentalRatios.TTMGROSMGN,
# net_interest_coverage_ttm= ticker.fundamentalRatios.TTMINTCOV,
# inventory_turnover= ticker.fundamentalRatios.TTMINVTURN,
# net_income_common_gaap= ticker.fundamentalRatios.TTMNIAC,
# net_income_per_employee_ttm= ticker.fundamentalRatios.TTMNIPEREM,
# net_profit_margin= ticker.fundamentalRatios.TTMNPMGN,
# operating_margin= ticker.fundamentalRatios.TTMOPMGN,
# payout_ratio = ticker.fundamentalRatios.TTMPAYRAT,
# price_to_sales= ticker.fundamentalRatios.TTMPR2REV,
# price_to_cash_flow_per_share= ticker.fundamentalRatios.TTMPRCFPS,
# price_to_free_cash_flow_per_share= ticker.fundamentalRatios.TTMPRFCFPS,
# pretax_margin = ticker.fundamentalRatios.TTMPTMGN,
# receivables_turnover = ticker.fundamentalRatios.TTMRECTURN,
# revenue  = ticker.fundamentalRatios.TTMREV,
# revenue_change_ttm = ticker.fundamentalRatios.TTMREVCHG,
# revenue_per_employee_ttm = ticker.fundamentalRatios.TTMREVPERE,
# revenue_per_share_ttm = ticker.fundamentalRatios.TTMREVPS,
# return_on_assets_percent = ticker.fundamentalRatios.TTMROAPCT,
# return_on_equity = ticker.fundamentalRatios.TTMROEPCT,
# return_on_investment_percent = ticker.fundamentalRatios.TTMROIPCT,
# dividend_yield = ticker.fundamentalRatios.YIELD,
# dividend_yield_average = ticker.fundamentalRatios.YLD5YAVG,



        # earnings_before_taxes_normalized = getattr(ticker.fundamentalRatios, 'AEBTNORM', None) if hasattr(ticker.fundamentalRatios, 'AEBTNORM') else None,
        # eps_normalized = getattr(ticker.fundamentalRatios, 'AEPSNORM', None) if hasattr(ticker.fundamentalRatios, 'AEPSNORM') else None,
        # eps_analyst_forecast = getattr(ticker.fundamentalRatios, 'AFEEPSNTM', None) if hasattr(ticker.fundamentalRatios, 'AFEEPSNTM') else None,
        # net_income_common = getattr(ticker.fundamentalRatios, 'ANIACNORM', None) if hasattr(ticker.fundamentalRatios, 'ANIACNORM') else None,
        # pe_normalized = getattr(ticker.fundamentalRatios, 'APENORM', None) if hasattr(ticker.fundamentalRatios, 'APENORM') else None,
        # margin_pretax = getattr(ticker.fundamentalRatios,'APTMGNPCT', None) if hasattr(ticker.fundamentalRatios, 'APTMGNPCT') else None,
        # return_on_assets = getattr(ticker.fundamentalRatios, 'AROAPCT', None) if hasattr(ticker.fundamentalRatios, 'AROAPCT') else None,
        # beta = getattr(ticker.fundamentalRatios, 'BETA', None) if hasattr(ticker.fundamentalRatios, 'BETA') else None,
        # currency = getattr(ticker.fundamentalRatios, 'CURRENCY', None) if hasattr(ticker.fundamentalRatios, 'CURRENCY') else None,
        # eps_change = getattr(ticker.fundamentalRatios, 'EPSCHNGYR', None) if hasattr(ticker.fundamentalRatios, 'EPSCHNGYR') else None,
        # latest_available_date = getattr(ticker.fundamentalRatios, 'LATESTADATE', None) if hasattr(ticker.fundamentalRatios, 'LATESTADATE') else None,
        # market_cap = getattr(ticker.fundamentalRatios, 'MKTCAP', None) if hasattr(ticker.fundamentalRatios, 'MKTCAP') else None,
        # high_price = getattr(ticker.fundamentalRatios, 'NHIG', None) if hasattr(ticker.fundamentalRatios, 'NHIG') else None,
        # low_price = getattr(ticker.fundamentalRatios, 'NLOW', None) if hasattr(ticker.fundamentalRatios, 'NLOW') else None,
        # closing_price = getattr(ticker.fundamentalRatios, 'NPRICE', None) if hasattr(ticker.fundamentalRatios, 'NPRICE') else None,
        # book_value_per_share = getattr(ticker.fundamentalRatios, 'QBVPS', None) if hasattr(ticker.fundamentalRatios, 'QBVPS') else None,
        # cash_per_share = getattr(ticker.fundamentalRatios, 'QCSHPS', None) if hasattr(ticker.fundamentalRatios, 'QCSHPS') else None,
        # current_ratio = getattr(ticker.fundamentalRatios, 'QCURRATIO', None) if hasattr(ticker.fundamentalRatios, 'QCURRATIO') else None,
        # total_debt_to_equity = getattr(ticker.fundamentalRatios, 'QTOTD2EQ', None) if hasattr(ticker.fundamentalRatios, 'QTOTD2EQ') else None,
        # revenue_change= getattr(ticker.fundamentalRatios, 'REVCHNGYR', None) if hasattr(ticker.fundamentalRatios, 'REVCHNGYR') else None,
        # revenue_growth_rate= getattr(ticker.fundamentalRatios, 'REVTRENDGR', None) if hasattr(ticker.fundamentalRatios, 'REVTRENDGR') else None,
        # cash_flow_per_share_ttm= getattr(ticker.fundamentalRatios, 'TTMCFSHR', None) if hasattr(ticker.fundamentalRatios, 'TTMCFSHR') else None,
        # ebitd= getattr(ticker.fundamentalRatios, 'TTMEBITD', None) if hasattr(ticker.fundamentalRatios, 'TTMEBITD') else None,
        # earnings_before_taxes= getattr(ticker.fundamentalRatios, 'TTMEBT', None) if hasattr(ticker.fundamentalRatios, 'TTMEBT') else None,
        # eps_change_ttm= getattr(ticker.fundamentalRatios, 'TTMEPSCHG', None) if hasattr(ticker.fundamentalRatios, 'TTMEPSCHG') else None,
        # eps_excluding_extraordinary_items_ttm= getattr(ticker.fundamentalRatios, 'TTMEPSXCLX', None) if hasattr(ticker.fundamentalRatios, 'TTMEPSXCLX') else None,
        # free_cash_flow_ttm= getattr(ticker.fundamentalRatios, 'TTMFCF', None) if hasattr(ticker.fundamentalRatios, 'TTMFCF') else None,
        # free_cash_flow_per_share= getattr(ticker.fundamentalRatios, 'TTMFCFSHR', None) if hasattr(ticker.fundamentalRatios, 'TTMFCFSHR') else None,
        # gross_margin = getattr(ticker.fundamentalRatios, 'TTMGROSMGN', None) if hasattr(ticker.fundamentalRatios, 'TTMGROSMGN') else None,
        # inventory_turnover= getattr(ticker.fundamentalRatios, 'TTMINVTURN', None) if hasattr(ticker.fundamentalRatios, 'TTMINVTURN') else None,
        # net_income_common_gaap= getattr(ticker.fundamentalRatios, 'TTMNIAC', None) if hasattr(ticker.fundamentalRatios, 'TTMNIAC') else None,
        # net_income_per_employee_ttm= getattr(ticker.fundamentalRatios, 'TTMNIPEREM', None) if hasattr(ticker.fundamentalRatios, 'TTMNIPEREM') else None,
        # net_profit_margin= getattr(ticker.fundamentalRatios, 'TTMNPMGN', None) if hasattr(ticker.fundamentalRatios, 'TTMNPMGN') else None,
        # operating_margin= getattr(ticker.fundamentalRatios, 'TTMOPMGN', None) if hasattr(ticker.fundamentalRatios, 'TTMOPMGN') else None,
        # payout_ratio = getattr(ticker.fundamentalRatios, 'TTMPAYRAT', None) if hasattr(ticker.fundamentalRatios, 'TTMPAYRAT') else None,
        # price_to_sales= getattr(ticker.fundamentalRatios, 'TTMPR2REV', None) if hasattr(ticker.fundamentalRatios, 'TTMPR2REV') else None,
        # price_to_cash_flow_per_share= getattr(ticker.fundamentalRatios, 'TTMPRCFPS', None) if hasattr(ticker.fundamentalRatios, 'TTMPRCFPS') else None,
        # price_to_free_cash_flow_per_share= getattr(ticker.fundamentalRatios, 'TTMPRFCFPS', None) if hasattr(ticker.fundamentalRatios, 'TTMPRFCFPS') else None,
        # pretax_margin = getattr(ticker.fundamentalRatios, 'TTMPTMGN', None) if hasattr(ticker.fundamentalRatios, 'TTMPTMGN') else None,
        # receivables_turnover = getattr(ticker.fundamentalRatios, 'TTMRECTURN', None) if hasattr(ticker.fundamentalRatios, 'TTMRECTURN') else None,
        # revenue  = getattr(ticker.fundamentalRatios, 'TTMREV', None) if hasattr(ticker.fundamentalRatios, 'TTMREV') else None,
        # revenue_change_ttm = getattr(ticker.fundamentalRatios, 'TTMREVCHG', None) if hasattr(ticker.fundamentalRatios, 'TTMREVCHG') else None,
        # revenue_per_employee_ttm = getattr(ticker.fundamentalRatios, 'TTMREVPERE', None) if hasattr(ticker.fundamentalRatios, 'TTMREVPERE') else None,
        # revenue_per_share_ttm = getattr(ticker.fundamentalRatios, 'TTMREVPS', None) if hasattr(ticker.fundamentalRatios, 'TTMREVPS') else None,
        # return_on_assets_percent = getattr(ticker.fundamentalRatios, 'TTMROAPCT', None) if hasattr(ticker.fundamentalRatios, 'TTMROAPCT') else None,
        # return_on_equity = getattr(ticker.fundamentalRatios, 'TTMROEPCT', None) if hasattr(ticker.fundamentalRatios, 'TTMROEPCT') else None,
        # return_on_investment_percent = getattr(ticker.fundamentalRatios, 'TTMROIPCT', None) if hasattr(ticker.fundamentalRatios, 'TTMROIPCT') else None,