"""Pure analytics functions for crop price data."""

import statistics
from datetime import datetime, timedelta
from collections import defaultdict
import config

def get_current_price(records: list[dict]) -> dict:
    """Return the record with the most recent date."""
    if not records:
        return {}
    return max(records, key=lambda r: datetime.strptime(r["date"], "%Y-%m-%d"))

def get_7day_average(records: list[dict]) -> dict:
    """Compute the 7-day rolling average based on the most recent date."""
    if not records:
        return {}
    latest_record = get_current_price(records)
    ref_date = datetime.strptime(latest_record["date"], "%Y-%m-%d")
    cutoff_date = ref_date - timedelta(days=config.ROLLING_WINDOW_DAYS)
    
    window_records = [
        r for r in records
        if cutoff_date < datetime.strptime(r["date"], "%Y-%m-%d") <= ref_date
    ]
    
    if not window_records:
        return {}
        
    avg_price = round(statistics.mean([r["price"] for r in window_records]), 2)
    current = get_current_price(records).get("price", avg_price)
    trend_pct = round(((current - avg_price) / avg_price) * 100, 2) if avg_price else 0
    trend_str = f"+{trend_pct}%" if trend_pct > 0 else f"{trend_pct}%"

    return {
        "average_price_7d": avg_price,
        "data_points": len(window_records),
        "from": cutoff_date.strftime("%Y-%m-%d"),
        "to": ref_date.strftime("%Y-%m-%d"),
        "trend_vs_average": trend_str
    }

def compute_monthly_averages(records: list[dict]) -> list[dict]:
    """Group records by month and compute mean price."""
    groups = defaultdict(list)
    for r in records:
        dt = datetime.strptime(r["date"], "%Y-%m-%d")
        period = dt.strftime("%Y-%b")
        groups[period].append(r["price"])
        
    def parse_period(p):
        return datetime.strptime(p, "%Y-%b")
        
    sorted_periods = sorted(groups.keys(), key=parse_period)
    
    return [
        {
            "period": period,
            "average_price": round(statistics.mean(groups[period]), 2),
            "data_points": len(groups[period])
        }
        for period in sorted_periods
    ]

def detect_trend(monthly_averages: list[dict]) -> str:
    """Detect trend using linear regression slope against a threshold."""
    if len(monthly_averages) < 2:
        return "stable"
        
    n = len(monthly_averages)
    x = list(range(n))
    y = [ma["average_price"] for ma in monthly_averages]
    
    sum_x = sum(x)
    sum_y = sum(y)
    sum_xy = sum(xi * yi for xi, yi in zip(x, y))
    sum_x2 = sum(xi * xi for xi in x)
    
    denominator = (n * sum_x2) - (sum_x ** 2)
    if denominator == 0:
        return "stable"
        
    slope = ((n * sum_xy) - (sum_x * sum_y)) / denominator
    overall_mean = statistics.mean(y)
    threshold = overall_mean * config.TREND_THRESHOLD_PCT
    
    if slope > threshold:
        return "increasing"
    elif slope < -threshold:
        return "decreasing"
    return "stable"

def month_over_month_changes(monthly_averages: list[dict]) -> list[dict]:
    """Compute percentage changes between consecutive months."""
    changes = []
    for i in range(1, len(monthly_averages)):
        prev = monthly_averages[i - 1]
        curr = monthly_averages[i]
        
        prev_price = prev["average_price"]
        curr_price = curr["average_price"]
        
        pct_change = ((curr_price - prev_price) / prev_price) * 100
        
        if abs(pct_change) < 0.5:
            direction = "flat"
        elif pct_change > 0:
            direction = "up"
        else:
            direction = "down"
            
        changes.append({
            "from": prev["period"],
            "to": curr["period"],
            "change_pct": round(pct_change, 2),
            "direction": "up" if pct_change > 0 and abs(pct_change) >= 0.5 else ("down" if pct_change < 0 and abs(pct_change) >= 0.5 else "flat")
        })
    return changes

def find_best_selling_months(monthly_averages: list[dict], top_n: int = 3) -> list[str]:
    """Return periods sorted by highest average price."""
    sorted_avg = sorted(monthly_averages, key=lambda x: x["average_price"], reverse=True)
    return [ma["period"] for ma in sorted_avg[:top_n]]

def get_seasonal_trends(monthly_averages: list[dict], top_n: int = 3) -> dict:
    """Identify peak and low months based on average price."""
    if not monthly_averages:
        return {"peak_months": [], "low_months": []}
        
    sorted_avg = sorted(monthly_averages, key=lambda x: x["average_price"], reverse=True)
    
    peak = [{"month": ma["period"], "average_price": ma["average_price"], "rank": i+1} for i, ma in enumerate(sorted_avg[:top_n])]
    
    if len(sorted_avg) >= top_n:
        low_list = sorted_avg[-top_n:]
    else:
        low_list = sorted_avg
    low = [{"month": ma["period"], "average_price": ma["average_price"], "rank": i+1} for i, ma in enumerate(sorted(low_list, key=lambda x: x["average_price"]))]
    
    return {
        "peak_months": peak,
        "low_months": low,
        "seasonal_pattern": "Peak prices typically in pre-harvest. Lowest prices in peak harvest season.",
        "current_position": "Seasonal trends actively influencing market rates."
    }

def get_monthly_trend(monthly_averages: list[dict]) -> dict:
    if len(monthly_averages) < 2:
        return {}
    current = monthly_averages[-1]
    prev = monthly_averages[-2]
    pct_change = round(((current["average_price"] - prev["average_price"]) / prev["average_price"]) * 100, 2)
    direction = "increasing" if pct_change > 0 else "decreasing" if pct_change < 0 else "stable"
    return {
        "current_month": current["period"],
        "month_over_month_change": f"+{pct_change}%" if pct_change > 0 else f"{pct_change}%",
        "previous_month_price": prev["average_price"],
        "price_direction": direction
    }

def get_yearly_comparison(monthly_averages: list[dict]) -> dict:
    years = defaultdict(list)
    for ma in monthly_averages:
        year = ma["period"].split("-")[0]
        years[year].append(ma["average_price"])
    
    sorted_years = sorted(years.keys())
    if len(sorted_years) < 2:
        return {}
        
    y1 = sorted_years[-1]
    y2 = sorted_years[-2]
    avg1 = statistics.mean(years[y1])
    avg2 = statistics.mean(years[y2])
    yoy = round(((avg1 - avg2) / avg2) * 100, 2)
    
    res = {
        f"price_{y1}_average": round(avg1, 2),
        f"price_{y2}_average": round(avg2, 2),
        f"yoy_{y1}_vs_{y2}": f"+{yoy}%" if yoy > 0 else f"{yoy}%",
        "interpretation": "Favors sellers - consistent upward trend" if yoy > 0 else "Favors buyers"
    }
    
    if len(sorted_years) >= 3:
        y3 = sorted_years[-3]
        avg3 = statistics.mean(years[y3])
        yoy2 = round(((avg2 - avg3) / avg3) * 100, 2)
        res[f"yoy_{y2}_vs_{y3}"] = f"+{yoy2}%" if yoy2 > 0 else f"{yoy2}%"
        
    return res

def get_trend_momentum(monthly_averages: list[dict], records: list[dict]) -> dict:
    trend_data = get_monthly_trend(monthly_averages)
    weekly = get_7day_average(records)
    mom = trend_data.get("month_over_month_change", "0%")
    wow = weekly.get("trend_vs_average", "0%")
    
    # Just a basic estimation for daily based on week
    val_wow = float(wow.replace("%", "").replace("+", "")) if wow != "0%" else 0
    dow = round(val_wow / 7, 2)
    daily = f"+{dow}%" if dow > 0 else f"{dow}%"
    
    return {
        "daily_change": daily,
        "weekly_change": wow,
        "monthly_change": mom,
        "sentiment": "bullish" if val_wow > 0 else "bearish"
    }

def get_price_volatility(monthly_averages: list[dict]) -> dict:
    if not monthly_averages:
        return {}
    prices = [ma["average_price"] for ma in monthly_averages]
    if len(prices) < 2:
        return {}
        
    mean_val = statistics.mean(prices)
    stdev = statistics.stdev(prices)
    cv = round((stdev / mean_val) * 100, 1)
    
    low = min(prices)
    high = max(prices)
    span = high - low
    
    return {
        "coefficient_of_variation": cv,
        "volatility_level": "high" if cv > config.HIGH_VOLATILITY_CV else "low" if cv < config.LOW_VOLATILITY_CV else "moderate",
        "interpretation": f"{'High' if cv > config.HIGH_VOLATILITY_CV else 'Moderate' if cv >= config.LOW_VOLATILITY_CV else 'Low'} price volatility - reasonable market risk. Consider forward contracts for price security." if cv > 15 else "Stable market.",
        "price_range_12m_low": round(low, 2),
        "price_range_12m_high": round(high, 2),
        "price_range_span": f"₹{round(span, 2)}"
    }

def get_price_forecast(current_price: float, trend: str) -> dict:
    # A simple forecasting heuristic for the dual-mode schema
    if trend == "increasing":
        d_short = "stable to slight increase"
        d_med = "increasing"
        d_long = "peaking then stabilizing"
        mult = 1.05
    elif trend == "decreasing":
        d_short = "stable to slight decline"
        d_med = "declining"
        d_long = "declining into harvest low"
        mult = 0.90
    else:
        d_short = "stable"
        d_med = "stable"
        d_long = "stable"
        mult = 1.0
        
    return {
        "short_term_7d": {
            "expected_range": f"₹{round(current_price * 0.98, 0):.0f}-{round(current_price * 1.02, 0):.0f}",
            "expected_direction": d_short,
            "confidence": "high"
        },
        "medium_term_30d": {
            "expected_range": f"₹{round(current_price * 0.95 * mult, 0):.0f}-{round(current_price * 1.05 * mult, 0):.0f}",
            "expected_direction": d_med,
            "confidence": "medium",
            "note": "Seasonal changes affecting market supply"
        },
        "long_term_90d": {
            "expected_range": f"₹{round(current_price * 0.8 * mult, 0):.0f}-{round(current_price * 1.1 * mult, 0):.0f}",
            "expected_direction": d_long,
            "confidence": "medium",
            "note": "Long term prediction subject to macroeconomic factors"
        }
    }
