import requests


def get_market_price():
    url = "https://api.coingecko.com/api/v3/simple/price?ids=bitcoin,ethereum&vs_currencies=usd"
    
    try:
        
        response = requests.get(url, timeout=5)
        
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"[Warning] Network/API error occurred: {e}")
        return None 
        
    
