"""Rule-based engine to generate human-readable insights."""

import statistics
import analytics
import config

def generate_insights(crop: str, records: list[dict], live_price_data: dict = None) -> list[str]:
    """Generate a list of actionable insights based on crop data and live prices."""
    insights = []
    crop_name = crop.capitalize()
    
    # Pre-compute required analytics
    monthly_averages = analytics.compute_monthly_averages(records)
    current_data = live_price_data if live_price_data else analytics.get_current_price(records)
    avg_7d_data = analytics.get_7day_average(records)
    
    if not monthly_averages or not current_data or not avg_7d_data:
        return insights
        
    # RULE 1 - Trend direction
    trend = analytics.detect_trend(monthly_averages)
    if trend == "increasing":
        insights.append(f"{crop_name} prices are rising — consider selling soon for better returns.")
    elif trend == "decreasing":
        insights.append(f"{crop_name} prices have been falling — offloading stock sooner may reduce further losses.")
    else:
        insights.append(f"{crop_name} prices have been stable — predictable income expected.")
        
    # RULE 2 - Current vs 7-day average
    current_price = current_data["price"]
    avg7 = avg_7d_data["average_price_7d"]
    
    if current_price > avg7 * config.SELL_SIGNAL_THRESHOLD:
        insights.append(f"Current price (₹{current_price}/q) is above the 7-day average (₹{avg7}/q) — a good window to sell.")
    elif current_price < avg7 * config.BUY_SIGNAL_THRESHOLD:
        insights.append(f"Current price (₹{current_price}/q) is below the 7-day average (₹{avg7}/q) — a short wait may help.")
    else:
        insights.append(f"Current price (₹{current_price}/q) is in line with the 7-day average (₹{avg7}/q).")
        
    # RULE 3 - Best selling period
    best_months = analytics.find_best_selling_months(monthly_averages, config.BEST_MONTHS_TOP_N)
    if best_months:
        months_str = ", ".join(best_months)
        insights.append(f"Historically best selling period: {months_str} — plan your harvest timing accordingly.")
        
    # RULE 4 - Last month-over-month change
    mom_changes = analytics.month_over_month_changes(monthly_averages)
    if mom_changes:
        last_mom = mom_changes[-1]
        period = last_mom["to"]
        pct = abs(last_mom["change_pct"])
        if last_mom["direction"] == "up":
            insights.append(f"Last recorded month-over-month: prices rose by {pct}% ({period}).")
        elif last_mom["direction"] == "down":
            insights.append(f"Last recorded month-over-month: prices fell by {pct}% ({period}).")
        else:
            insights.append(f"Last recorded month-over-month: prices remained flat at {pct}% change ({period}).")
            
    # RULE 5 - Year-on-year comparison
    avgs_2024 = [ma["average_price"] for ma in monthly_averages if ma["period"].startswith("2024")]
    avgs_2025 = [ma["average_price"] for ma in monthly_averages if ma["period"].startswith("2025")]
    
    if avgs_2024 and avgs_2025:
        mean_2024 = statistics.mean(avgs_2024)
        mean_2025 = statistics.mean(avgs_2025)
        diff_pct = ((mean_2025 - mean_2024) / mean_2024) * 100
        abs_diff = round(abs(diff_pct), 1)
        
        if diff_pct > 0:
            insights.append(f"2025 prices are {abs_diff}% higher than the 2024 average — favours sellers.")
        elif diff_pct < 0:
            insights.append(f"2025 prices are {abs_diff}% lower than the 2024 average — favours buyers.")
            
    # RULE 6 - Volatility
    if len(monthly_averages) >= 3:
        prices = [ma["average_price"] for ma in monthly_averages]
        mean_price = statistics.mean(prices)
        stdev_price = statistics.stdev(prices)
        cv = round((stdev_price / mean_price) * 100, 1)
        
        if cv > config.HIGH_VOLATILITY_CV:
            insights.append(f"High price volatility (CV={cv}%) — consider price-risk strategies like forward contracts.")
        elif cv < config.LOW_VOLATILITY_CV:
            insights.append(f"Very stable prices (CV={cv}%) — low market risk.")
            
    # RULE 7 - Seasonal Trends
    seasonal = analytics.get_seasonal_trends(monthly_averages)
    if seasonal["peak_months"]:
        peaks = ", ".join([p["month"] for p in seasonal["peak_months"]])
        insights.append(f"Seasonal analysis shows highest average prices typically occur in: {peaks}.")
    if seasonal["low_months"]:
        lows = ", ".join([p["month"] for p in seasonal["low_months"]])
        insights.append(f"Historical data indicates lower prices during: {lows} — avoid selling in these months if possible.")
            
    return insights

def generate_recommendation(current_price: float, avg7: float, trend: str) -> dict:
    """Generate a recommendation (SELL/HOLD/WAIT) based on current price and trend."""
    if current_price > avg7 * config.SELL_SIGNAL_THRESHOLD:
        if trend == "decreasing":
            return {
                "action": "SELL",
                "reason": f"Price is high (₹{current_price}) but trending downwards. Sell now to avoid further drops.",
                "confidence": "high",
                "confidence_score": 8.5,
                "timing_window": "1-2 weeks",
                "risk_factors": ["Price might drop further", "Seasonal lows approaching"],
                "upside_scenario": "Price stabilizes briefly",
                "downside_scenario": "Immediate drop in market value"
            }
        else:
            return {
                "action": "SELL",
                "reason": f"Price (₹{current_price}) is above the recent average. Good opportunity to sell.",
                "confidence": "medium",
                "confidence_score": 7.2,
                "timing_window": "2-3 weeks",
                "risk_factors": ["Market volatility", "Weather impacts"],
                "upside_scenario": "Trend continues to grow",
                "downside_scenario": "Trend reverses soon"
            }
    elif current_price < avg7 * config.BUY_SIGNAL_THRESHOLD:
        if trend == "increasing":
            return {
                "action": "HOLD",
                "reason": f"Price is currently low (₹{current_price}) but starting to recover. Hold for better rates.",
                "confidence": "medium",
                "confidence_score": 6.8,
                "timing_window": "4-6 weeks",
                "risk_factors": ["Trend might be a false positive", "Storage costs eating profits"],
                "upside_scenario": "Strong market recovery",
                "downside_scenario": "Return to downward trend"
            }
        else:
            return {
                "action": "WAIT",
                "reason": f"Price is low (₹{current_price}) and trend is weak. Wait for market recovery.",
                "confidence": "high",
                "confidence_score": 8.0,
                "timing_window": "Wait and watch",
                "risk_factors": ["Prolonged market depression"],
                "upside_scenario": "Unexpected market spike",
                "downside_scenario": "Prices fall to baseline"
            }
    else:
        if trend == "increasing":
            return {
                "action": "HOLD",
                "reason": "Price is stable and trending up. Hold for potential peak.",
                "confidence": "medium",
                "confidence_score": 7.5,
                "timing_window": "3-4 weeks",
                "risk_factors": ["Trend reversal"],
                "upside_scenario": "Reaches seasonal peak early",
                "downside_scenario": "Stagnates at current level"
            }
        else:
            return {
                "action": "HOLD",
                "reason": "Market is currently stable. Hold unless immediate cash is needed.",
                "confidence": "low",
                "confidence_score": 5.5,
                "timing_window": "Flexible",
                "risk_factors": ["Unpredictable market movements"],
                "upside_scenario": "Sudden demand surge",
                "downside_scenario": "Slow depreciation"
            }

def get_market_analysis(trend: str) -> dict:
    return {
        "demand_level": "high" if trend == "increasing" else "moderate",
        "supply_status": "moderate" if trend == "increasing" else "high",
        "market_condition": "buyers' market transitioning to seasonal low" if trend == "decreasing" else "sellers' market",
        "export_demand": "strong" if trend == "increasing" else "stable",
        "domestic_consumption": "stable"
    }

def get_storage_economics(current_price: float) -> dict:
    cost = 150
    gain = 200
    return {
        "has_cold_storage": "recommended",
        "storage_cost_per_quintal_per_month": cost,
        "expected_price_gain_holding_30d": gain,
        "net_gain_after_storage": gain - cost,
        "roi_30d_storage": f"{round(((gain - cost) / current_price) * 100, 1)}%",
        "break_even_price_for_storage": f"₹{current_price + cost}/q",
        "storage_recommendation": "Marginal. If you have existing cold storage capacity, holding 30% of stock makes sense. Otherwise, sell now."
    }

def get_quality_factors(current_price: float) -> dict:
    return {
        "average_grade": "A (60% of market)",
        "grade_price_premium": {
            "grade_a": f"₹{current_price} (base)",
            "grade_b": f"₹{round(current_price * 0.9, 2)} (-10%)",
            "grade_c": f"₹{round(current_price * 0.75, 2)} (-25%)"
        },
        "quality_recommendation": "Sort and grade your produce. Grade A commands significant premium. Processing grade still good margins."
    }

def get_market_locations(current_price: float) -> list[dict]:
    return [
        {
            "market": "Bengaluru Wholesale Market",
            "price": current_price,
            "volume": "high",
            "commission": "2.5%"
        },
        {
            "market": "Pune Wholesale Market",
            "price": round(current_price * 0.98, 2),
            "volume": "medium",
            "commission": "2.2%"
        },
        {
            "market": "Nashik Agricultural Market",
            "price": round(current_price * 1.02, 2),
            "volume": "very high",
            "commission": "2.0%"
        },
        {
            "market": "Delhi IAMF (ITC ePads)",
            "price": round(current_price * 1.04, 2),
            "volume": "very high",
            "commission": "1.5%"
        }
    ]

def get_trading_tools(current_price: float) -> dict:
    return {
        "forward_contract_price_6weeks": f"₹{round(current_price * 0.99, 2)}",
        "futures_contract_available": True,
        "futures_price_3month": f"₹{round(current_price * 0.95, 2)}",
        "minimum_hedge_quantity": "10 quintals",
        "recommendation": f"Consider 40% forward contract at ₹{round(current_price * 0.99, 2)} for price security; keep 60% for spot market to capture any upside."
    }

def get_risk_mitigation(current_price: float) -> list[dict]:
    return [
        {
            "strategy": "Forward Contracts",
            "coverage": "40% of expected harvest",
            "price": f"₹{round(current_price * 0.99, 2)}/q",
            "benefit": f"Eliminates downside risk below ₹{round(current_price * 0.99, 2)}; costs ~1-2% premium"
        },
        {
            "strategy": "Cold Storage Holding",
            "coverage": "30% of harvest",
            "expected_cost": "₹150/q/month",
            "benefit": "Dodge harvest season lows; capture 3-5% monthly gains"
        },
        {
            "strategy": "Staggered Selling",
            "coverage": "100% sold over 6-8 weeks",
            "benefit": "Reduce timing risk; average multiple prices; capture volatility"
        },
        {
            "strategy": "Direct B2B Sales",
            "coverage": "up to 20% volume",
            "benefit": "Avoid 2-2.5% commission; negotiate better rates with processors/exporters"
        }
    ]
