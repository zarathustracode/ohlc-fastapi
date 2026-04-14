from datetime import datetime
import json
from fastapi import APIRouter, Depends, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse
from io import BytesIO
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from pypfopt import CovarianceShrinkage, EfficientFrontier
from pypfopt import risk_models
from sklearn.linear_model import Lasso

from sqlalchemy.orm import Session
from sqlalchemy import exc
from database.connect import SessionLocal
from database.database import OHLCV1DModel, OHLCV5MModel

from pypfopt.expected_returns import mean_historical_return, ema_historical_return#, james_stein_shrinkage
from pypfopt import DiscreteAllocation, get_latest_prices

import numpy as np
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans


# Dependency to get the database session
def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


dashboard_router = APIRouter()

@dashboard_router.get("/", response_class=HTMLResponse)
async def return_html():
    html_content = """
    <!DOCTYPE html>
    <html>
        <head>
            <title>Chat</title>
        </head>
        <body>
            <h1>WebSocket Chat</h1>
            <h2>Your ID: <span id="ws-id"></span></h2>
            <form action="" onsubmit="sendMessage(event)">
                <input type="text" id="messageText" autocomplete="off"/>
                <button>Send</button>
            </form>
            <ul id='messages'>
            </ul>
            <script>
                var client_id = Date.now()
                document.querySelector("#ws-id").textContent = client_id;
                var ws = new WebSocket(`ws://localhost:8000/dashboard/ws/${client_id}`);
                ws.onmessage = function(event) {
                    var messages = document.getElementById('messages')
                    var message = document.createElement('li')
                    var content = document.createTextNode(event.data)
                    message.appendChild(content)
                    messages.appendChild(message)
                };
                function sendMessage(event) {
                    var input = document.getElementById("messageText")
                    ws.send(input.value)
                    input.value = ''
                    event.preventDefault()
                }
            </script>
        </body>
    </html>
    """

    return html_content


class ConnectionManager:
    def __init__(self):
        self.active_connections: list[WebSocket] = []

    async def connect(self, websocket: WebSocket):
        await websocket.accept()
        self.active_connections.append(websocket)

    def disconnect(self, websocket: WebSocket):
        self.active_connections.remove(websocket)

    async def send_personal_message(self, message: str, websocket: WebSocket):
        await websocket.send_text(message)

    async def broadcast(self, message: str):
        for connection in self.active_connections:
            await connection.send_text(message)


manager = ConnectionManager()

@dashboard_router.websocket("/ws/{client_id}")
async def websocket_endpoint(websocket: WebSocket, client_id: int):
    await manager.connect(websocket)
    try:
        while True:
            data = await websocket.receive_text()
            #data = json.loads(data)['message']
            await manager.send_personal_message(f"You wrote: {data}", websocket)
            await manager.broadcast(f"Client #{client_id} says: {data}")
    except WebSocketDisconnect:
        manager.disconnect(websocket)
        await manager.broadcast(f"Client #{client_id} left the chat")

@dashboard_router.get("/plot/")
async def generate_plot():
    # Create a Matplotlib figure and plot your data
    plt.figure()
    plt.plot([1, 2, 3, 4, 5], [2, 4, 6, 8, 10])
    plt.xlabel("X-axis")
    plt.ylabel("Y-axis")

    # Save the plot as an in-memory binary stream
    img_stream = BytesIO()
    plt.savefig(img_stream, format="png")
    img_stream.seek(0)
    
    # Return the image as a response
    return StreamingResponse(img_stream, media_type="image/png")

# Create OHLC 1-day data
@dashboard_router.get("/get-returns/")
def create_ohlc_1day(start_date: datetime = datetime(datetime.now().year-1, datetime.now().month, datetime.now().day), end_date: datetime = datetime.now(), db: Session = Depends(get_db)):
    data = db.query(OHLCV1DModel).filter(OHLCV1DModel.timestamp >= start_date, OHLCV1DModel.timestamp<= end_date).all()
    if data is None:
        raise HTTPException(status_code=404, detail="Not found")
    
    data_list = [
        {
        "ticker": row.ticker,
        "timestamp": row.timestamp,
        "open": row.open,
        "high": row.high,
        "low": row.low,
        "close": row.close,
        "volume": row.volume
        }
        for row in data
    ]

    df = pd.DataFrame(data_list)

    # Calculate returns from the OHLC data and add them to the DataFrame
    #df["returns"] = (df.groupby("ticker")["close"].pct_change()).fillna(0)

    pivot_df = df.pivot(index='timestamp', columns='ticker', values='close')
    #pivot_df.dropna(axis=0, how='any', inplace=True)
    #pivot_df.dropna(axis=1, how='any', inplace=True)

    # Calculate expected returns from the 'pivot_df' DataFrame
    expected_returns = mean_historical_return(pivot_df)
    #expected_returns = ema_historical_return(pivot_df)

    # Calculate covariance between your security returns and market returns
    #cov_matrix_market = CovarianceShrinkage(pivot_df).ledoit_wolf()
    cov_matrix_market = risk_models.risk_matrix(pivot_df, method='exp_cov')

    # Calculate betas for each security
    betas = cov_matrix_market  / np.diag(cov_matrix_market)
    betas = betas['SPY']

    max_weight = 0.20
    target_volatility = 0.8
    target_return = 0.2

    ef1 = EfficientFrontier(expected_returns, cov_matrix_market)
    ef1.add_constraint(lambda x: x <= max_weight)  # Maximum weight for any single asset (10%)
    ef1.add_constraint(lambda x: x.sum() == 1)  # Full investment (weights sum up to 1)
    weights1 = ef1.efficient_risk(target_volatility)
    portfolio_return1 = ef1.portfolio_performance()[0]
    volatility1 = ef1.portfolio_performance()[1] 
    sharpe1 = ef1.portfolio_performance()[2]

    def deviation_risk_parity(w, cov_matrix):
        diff = w * np.dot(cov_matrix, w) - (w * np.dot(cov_matrix, w)).reshape(-1, 1)
        return (diff ** 2).sum().sum()
     

    ef2 = EfficientFrontier(expected_returns, cov_matrix_market, weight_bounds=(0,max_weight))

    ef2.nonconvex_objective(
            deviation_risk_parity,
            objective_args=cov_matrix_market,
            weights_sum_to_one=True,
           # constraints=[
           #     {"type": "eq", "fun": lambda w: w[0] - 0.10},  
            #],
    )
    weights2 = ef2.clean_weights()
    portfolio_return2 = ef2.portfolio_performance()[0]
    volatility2 = ef2.portfolio_performance()[1] 
    sharpe2 = ef2.portfolio_performance()[2]

    ef3 = EfficientFrontier(expected_returns, cov_matrix_market)
    ef3.add_constraint(lambda x: x <= max_weight)  
    ef3.add_constraint(lambda x: x.sum() == 1)  
    weights3 = ef3.efficient_return(target_return)
    portfolio_return3 = ef3.portfolio_performance()[0]
    volatility3 = ef3.portfolio_performance()[1] 
    sharpe3 = ef3.portfolio_performance()[2]

    ef4 = EfficientFrontier(expected_returns, cov_matrix_market)
    ef4.add_constraint(lambda x: x <= max_weight)  
    ef4.add_constraint(lambda x: x.sum() == 1)  
    weights4 = ef4.max_sharpe()
    portfolio_return4 = ef4.portfolio_performance()[0]
    volatility4 = ef4.portfolio_performance()[1] 
    sharpe4 = ef4.portfolio_performance()[2]

    # descrete allocation
    latest_prices = get_latest_prices(pivot_df)
    da = DiscreteAllocation(weights1, latest_prices, total_portfolio_value=3000)
    alloc, leftover = da.greedy_portfolio()

    # Step 1: Calculate the square root of the diagonal elements
    std_dev = np.sqrt(np.diag(cov_matrix_market))
    correlation_matrix = cov_matrix_market / np.outer(std_dev, std_dev)

    pca = PCA(n_components=3)
    pca_result = pca.fit_transform(cov_matrix_market)
    # Add PCA components to DataFrame
    cov_matrix_market['PC1'] = pca_result[:, 0].astype(float)
    cov_matrix_market['PC2'] = pca_result[:, 1].astype(float)
    cov_matrix_market['PC3'] = pca_result[:, 2].astype(float)

    # Apply k-means clustering to the PCs
    kmeans = KMeans(n_clusters=6)  # You can adjust the number of clusters
    cov_matrix_market['Cluster'] = kmeans.fit_predict(pca_result).astype(float)


    


    return {
        "alloc": alloc, 
        "leftover": leftover,
        "optimization":{
            "risk": {
                "return": portfolio_return1,
                "vollatility": volatility1,
                "sharpe": sharpe1,
                "weights": weights1,
            },
            "norisk": {
                "return": portfolio_return2,
                "vollatility": volatility2,
                "sharpe": sharpe2,
                "weights": weights2,
            },
            "target": {
                "return": portfolio_return3,
                "vollatility": volatility3,
                "sharpe": sharpe3,
                "weights": weights3,
            },
            "sharpe": {
                "return": portfolio_return4,
                "vollatility": volatility4,
                "sharpe": sharpe4,
                "weights": weights4,
            }
        },
        "expected_return": expected_returns,
        "covariance": cov_matrix_market,
        "correlation": correlation_matrix,
        "betas": betas
            }


# Create OHLC 1-day data
@dashboard_router.get("/get-returns-fast/")
def get_return_fast(start_date: datetime = datetime(datetime.now().year, datetime.now().month-1, datetime.now().day), end_date: datetime = datetime.now(), db: Session = Depends(get_db)):
    data = db.query(OHLCV5MModel).filter(OHLCV5MModel.timestamp >= start_date, OHLCV5MModel.timestamp<= end_date).all()
    if data is None:
        raise HTTPException(status_code=404, detail="Not found")
    
    data_list = [
        {
        "ticker": row.ticker,
        "timestamp": row.timestamp,
        "open": row.open,
        "high": row.high,
        "low": row.low,
        "close": row.close,
        "volume": row.volume
        }
        for row in data
    ]

    df = pd.DataFrame(data_list)

    # Calculate returns from the OHLC data and add them to the DataFrame
    #df["returns"] = (df.groupby("ticker")["close"].pct_change()).fillna(0)

    pivot_df = df.pivot(index='timestamp', columns='ticker', values='close')
    #pivot_df.dropna(axis=0, how='any', inplace=True)
    #pivot_df.dropna(axis=1, how='any', inplace=True)

    # Calculate expected returns from the 'pivot_df' DataFrame
    expected_returns = mean_historical_return(pivot_df)
    #expected_returns = ema_historical_return(pivot_df)

    # Calculate covariance between your security returns and market returns
    #cov_matrix_market = CovarianceShrinkage(pivot_df).ledoit_wolf()
    cov_matrix_market = risk_models.risk_matrix(pivot_df, method='exp_cov')

    # Calculate betas for each security
    betas = cov_matrix_market  / np.diag(cov_matrix_market)
    betas = betas['SPY']

    max_weight = 0.20
    target_volatility = 0.8/12.
    target_return = 0.2/12.

    ef1 = EfficientFrontier(expected_returns, cov_matrix_market)
    ef1.add_constraint(lambda x: x <= max_weight)  # Maximum weight for any single asset (10%)
    ef1.add_constraint(lambda x: x.sum() == 1)  # Full investment (weights sum up to 1)
    weights1 = ef1.efficient_risk(target_volatility)
    portfolio_return1 = ef1.portfolio_performance()[0]
    volatility1 = ef1.portfolio_performance()[1] 
    sharpe1 = ef1.portfolio_performance()[2]

    def deviation_risk_parity(w, cov_matrix):
        diff = w * np.dot(cov_matrix, w) - (w * np.dot(cov_matrix, w)).reshape(-1, 1)
        return (diff ** 2).sum().sum()
     

    ef2 = EfficientFrontier(expected_returns, cov_matrix_market, weight_bounds=(0,max_weight))

    ef2.nonconvex_objective(
            deviation_risk_parity,
            objective_args=cov_matrix_market,
            weights_sum_to_one=True,
           # constraints=[
           #     {"type": "eq", "fun": lambda w: w[0] - 0.10},  
            #],
    )
    weights2 = ef2.clean_weights()
    portfolio_return2 = ef2.portfolio_performance()[0]
    volatility2 = ef2.portfolio_performance()[1] 
    sharpe2 = ef2.portfolio_performance()[2]

    ef3 = EfficientFrontier(expected_returns, cov_matrix_market)
    ef3.add_constraint(lambda x: x <= max_weight)  
    ef3.add_constraint(lambda x: x.sum() == 1)  
    weights3 = ef3.efficient_return(target_return)
    portfolio_return3 = ef3.portfolio_performance()[0]
    volatility3 = ef3.portfolio_performance()[1] 
    sharpe3 = ef3.portfolio_performance()[2]

    ef4 = EfficientFrontier(expected_returns, cov_matrix_market)
    ef4.add_constraint(lambda x: x <= max_weight)  
    ef4.add_constraint(lambda x: x.sum() == 1)  
    weights4 = ef4.max_sharpe()
    portfolio_return4 = ef4.portfolio_performance()[0]
    volatility4 = ef4.portfolio_performance()[1] 
    sharpe4 = ef4.portfolio_performance()[2]

    # descrete allocation
    latest_prices = get_latest_prices(pivot_df)
    da = DiscreteAllocation(weights1, latest_prices, total_portfolio_value=3000)
    alloc, leftover = da.greedy_portfolio()

    # Step 1: Calculate the square root of the diagonal elements
    std_dev = np.sqrt(np.diag(cov_matrix_market))
    correlation_matrix = cov_matrix_market / np.outer(std_dev, std_dev)

    pca = PCA(n_components=3)
    pca_result = pca.fit_transform(cov_matrix_market)
    # Add PCA components to DataFrame
    cov_matrix_market['PC1'] = pca_result[:, 0].astype(float)
    cov_matrix_market['PC2'] = pca_result[:, 1].astype(float)
    cov_matrix_market['PC3'] = pca_result[:, 2].astype(float)

    # Apply k-means clustering to the PCs
    kmeans = KMeans(n_clusters=6)  # You can adjust the number of clusters
    cov_matrix_market['Cluster'] = kmeans.fit_predict(pca_result).astype(float)


    


    return {
        "alloc": alloc, 
        "leftover": leftover,
        "optimization":{
            "risk": {
                "return": portfolio_return1*12.,
                "vollatility": volatility1,
                "sharpe": sharpe1,
                "weights": weights1,
            },
            "norisk": {
                "return": portfolio_return2*12.,
                "vollatility": volatility2,
                "sharpe": sharpe2,
                "weights": weights2,
            },
            "target": {
                "return": portfolio_return3*12.,
                "vollatility": volatility3,
                "sharpe": sharpe3,
                "weights": weights3,
            },
            "sharpe": {
                "return": portfolio_return4*12.,
                "vollatility": volatility4,
                "sharpe": sharpe4,
                "weights": weights4,
            }
        },
        "expected_return": expected_returns*12.,
        "covariance": cov_matrix_market,
        "correlation": correlation_matrix,
        "betas": betas
            }


