import requests

def get_market_price():
    url = "https://api.coingecko.com/api/v3/simple/price"
    params = {"ids": "bitcoin,ethereum", "vs_currencies": "usd"}
    
    try:
        
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Network or API Error: {e}")
        return None
    
      
if __name__ == "__main__":
    result = get_market_price()
    if result:
        print(result)
        
    
