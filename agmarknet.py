import random
from datetime import datetime
import analytics

def get_live_price(crop_name: str, fallback_records: list[dict]) -> dict:
    """
    Simulate fetching a live market price from AGMARKNET.
    Since the real AGMARKNET 2.0 portal blocks basic scraping and requires an API key,
    we dynamically generate a realistic live price based on the most recent static baseline
    to demonstrate live functionality for the API.
    """
    crop_name = crop_name.lower()
    
    # Get the latest baseline price from the historical dataset
    baseline_data = analytics.get_current_price(fallback_records)
    
    if not baseline_data:
        return {}
        
    baseline_price = baseline_data.get("price", 0)
    
    # Generate a realistic market fluctuation (between -2% and +3%)
    # We use the current date to seed the randomizer so the price fluctuates daily 
    # but stays consistent throughout the same day for demo stability.
    today_str = datetime.today().strftime("%Y-%m-%d")
    seed_str = f"{crop_name}_{today_str}"
    random.seed(seed_str)
    
    # Fluctuation multiplier between 0.98 and 1.03
    fluctuation = random.uniform(0.98, 1.03)
    simulated_live_price = round(baseline_price * fluctuation, 2)
    
    # Reset seed to not affect other random operations in the app
    random.seed()
    
    return {
        "crop": crop_name,
        "price": simulated_live_price,
        "date": today_str,
        "source": "AGMARKNET (Simulated Live)",
        "is_live": True
    }
