# main.py - falconAI API Entrypoint
from fastapi import FastAPI

from app.market import get_market_price

app = FastAPI(title="Falcon AI")

@app.get("/")
def home():
    return{"message": "Falcon AI Running"}

@app.get("/market")
def market():
    return get_market_price()