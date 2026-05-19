from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from modules.data_fetcher import resolve_ticker, search_stock_candidates, search_market_universe, get_market_universe, fetch_stock_data, fetch_stock_news, fetch_stock_details, get_currency_to_inr_rate
from modules.feature_engineering import add_technical_indicators
from modules.dataset_builder import save_or_append_data, load_data
from modules.sentiment_analyzer import analyze_sentiment
from modules.prediction_model import train_and_predict
import pandas as pd

app = FastAPI(title="AI Stock Analyzer API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/market-universe")
def market_universe(query: str = "", limit: int = 100):
    safe_limit = max(1, min(limit, 250))
    items = search_market_universe(query, limit=safe_limit) if query else get_market_universe(limit=safe_limit)
    return {
        "query": query,
        "count": len(items),
        "stocks": items,
    }

@app.get("/api/analyze")
def analyze_stock(ticker: str):
    raw_query = (ticker or "").strip()
    normalized_query = raw_query.lower().strip()

    broad_family_queries = {"tata", "hdfc"}

    candidates = search_stock_candidates(raw_query, max_results=20)

    if normalized_query in broad_family_queries and len(candidates) > 1:
        return {
            "needs_selection": True,
            "query": raw_query,
            "message": "Multiple stock matches found. Pick the exact one you want.",
            "candidates": candidates,
        }

    # If the user typed a ticker-like uppercase symbol, prefer resolving it directly.
    if raw_query and raw_query.upper() == raw_query and raw_query.replace('.', '').replace('-', '').isalnum():
        direct_ticker = resolve_ticker(raw_query)
        if direct_ticker:
            raw_query = direct_ticker

    if raw_query and candidates:
        exact_symbol = any(candidate["symbol"].upper() == raw_query.upper() for candidate in candidates)
        exact_name = any(candidate["name"].strip().lower() == raw_query.lower().strip() for candidate in candidates)
        if not exact_symbol and not exact_name and len(candidates) > 1 and raw_query.upper() == raw_query:
            return {
                "needs_selection": True,
                "query": raw_query,
                "message": "Multiple stock matches found. Pick the exact one you want.",
                "candidates": candidates,
            }

    resolved_ticker = resolve_ticker(raw_query)

    ticker = resolved_ticker
    
    # 1. Fetch data
    new_data = fetch_stock_data(ticker, period="1y")
    
    if new_data.empty:
        return {"error": f"Could not fetch data for ticker {ticker}"}
        
    # 2. Fetch news and sentiment
    news_headlines = fetch_stock_news(ticker)
    sentiment_result = analyze_sentiment(news_headlines)
    stock_info = fetch_stock_details(ticker)
    stock_currency = stock_info.get("stock_details", {}).get("currency", "INR")
    inr_rate = get_currency_to_inr_rate(stock_currency)

    def to_inr(value):
        try:
            return round(float(value) * inr_rate, 2)
        except Exception:
            return value

    def convert_row_to_inr(row):
        converted = dict(row)
        for field in ["Open", "High", "Low", "Close", "MA_10", "MA_50", "PredictedClose"]:
            if field in converted and converted[field] is not None:
                converted[field] = to_inr(converted[field])
        return converted

    # 3. Feature Engineering + sentiment features
    engineered_data = add_technical_indicators(new_data)
    engineered_data["Sentiment_Score"] = sentiment_result["score"]
    engineered_data["Sentiment_Label"] = sentiment_result["label"]

    # 4. Dataset Creation / Appending
    save_or_append_data(engineered_data, ticker)
    
    # 5. Prediction
    # We use the full dataset available for this ticker to train
    full_dataset = load_data(ticker)
    prediction_result = train_and_predict(full_dataset)
    
    if "error" in prediction_result:
        # Fallback if prediction fails
        prediction_result = {
            "current_price": to_inr(engineered_data.iloc[-1]['Close']) if not engineered_data.empty else 0,
            "predicted_price": 0,
            "expected_return_pct": 0,
            "current_price_inr": to_inr(engineered_data.iloc[-1]['Close']) if not engineered_data.empty else 0,
            "predicted_price_inr": 0,
            "tomorrow_direction": "Unknown",
            "tomorrow_change_inr": 0,
            "tomorrow_change_pct": 0,
            "tomorrow_summary": "Tomorrow outlook is not available because there is not enough data.",
            "trend": "Unknown",
            "confidence": 0,
            "risk_level": "Unknown",
            "suggestion": "Hold",
            "strong_suggestion": "Hold",
            "recommendation_reason": "Prediction unavailable due to limited data.",
            "market_phase": "Unknown",
            "short_term": {
                "bias": "Neutral",
                "outlook": "Short-term outlook is unavailable due to limited data.",
                "timing": "Wait for more data.",
            },
            "long_term": {
                "bias": "Neutral",
                "outlook": "Long-term outlook is unavailable due to limited data.",
            },
            "timing": {
                "now_action": "Hold",
                "now_timing": "Wait for more data.",
                "buy_zone": {"low": 0, "high": 0},
                "sell_zone": {"low": 0, "high": 0},
            },
            "original_currency": stock_currency,
            "inr_rate": round(inr_rate, 4),
            "error": prediction_result["error"]
        }

    # Adjust strong suggestion using sentiment signal.
    sentiment_label = sentiment_result.get("label", "neutral")
    base_strong = prediction_result.get("strong_suggestion", prediction_result.get("suggestion", "Hold"))
    if sentiment_label == "positive" and base_strong == "Buy":
        prediction_result["strong_suggestion"] = "Strong Buy"
    elif sentiment_label == "negative" and base_strong == "Sell":
        prediction_result["strong_suggestion"] = "Strong Sell"
    else:
        prediction_result["strong_suggestion"] = base_strong

    prediction_result["recommendation_reason"] = (
        f"{prediction_result.get('recommendation_reason', '')} News sentiment is {sentiment_label}."
    ).strip()

    # Normalize the response to INR so the UI can display a single currency.
    original_current_price = prediction_result.get("current_price", 0)
    original_predicted_price = prediction_result.get("predicted_price", 0)

    prediction_result["original_currency"] = stock_currency
    prediction_result["inr_rate"] = round(inr_rate, 4)
    prediction_result["original_current_price"] = original_current_price
    prediction_result["original_predicted_price"] = original_predicted_price
    prediction_result["current_price_inr"] = to_inr(original_current_price)
    prediction_result["predicted_price_inr"] = to_inr(original_predicted_price)
    prediction_result["current_price"] = prediction_result["current_price_inr"]
    prediction_result["predicted_price"] = prediction_result["predicted_price_inr"]
    prediction_result["tomorrow_direction"] = "Increase" if original_predicted_price >= original_current_price else "Decrease"
    prediction_result["tomorrow_change_inr"] = round(prediction_result.get("predicted_price_inr", 0) - prediction_result.get("current_price_inr", 0), 2)
    if prediction_result.get("current_price_inr", 0):
        prediction_result["tomorrow_change_pct"] = round((prediction_result["tomorrow_change_inr"] / prediction_result["current_price_inr"]) * 100, 2)
    else:
        prediction_result["tomorrow_change_pct"] = 0

    prediction_result["tomorrow_summary"] = (
        f"Tomorrow price may {prediction_result['tomorrow_direction'].lower()} by INR {abs(prediction_result['tomorrow_change_inr']):.2f} ({abs(prediction_result['tomorrow_change_pct']):.2f}%)."
    )

    # Convert nested timing zones to INR for display.
    prediction_result["timing"]["buy_zone"] = {
        "low": to_inr(prediction_result["timing"]["buy_zone"]["low"]),
        "high": to_inr(prediction_result["timing"]["buy_zone"]["high"]),
    }
    prediction_result["timing"]["sell_zone"] = {
        "low": to_inr(prediction_result["timing"]["sell_zone"]["low"]),
        "high": to_inr(prediction_result["timing"]["sell_zone"]["high"]),
    }
    prediction_result["timing"]["now_timing"] = (
        prediction_result["tomorrow_summary"] + " " + prediction_result["timing"]["now_timing"]
    )
    
    # Return last 30 days for charting
    chart_data = [convert_row_to_inr(row) for row in full_dataset.tail(30).to_dict('records')]

    # Build 2-point line (today -> next day prediction) for chart overlay
    predicted_trend = []
    if not full_dataset.empty:
        last_date = pd.to_datetime(full_dataset.iloc[-1]["Date"])
        next_date = (last_date + pd.Timedelta(days=1)).strftime("%Y-%m-%d")
        predicted_trend = [
            {
                "Date": last_date.strftime("%Y-%m-%d"),
                "PredictedClose": prediction_result.get("current_price_inr", 0),
            },
            {
                "Date": next_date,
                "PredictedClose": prediction_result.get("predicted_price_inr", 0),
            },
        ]

    stock_info["stock_details"]["market_cap_in_inr"] = to_inr(stock_info.get("stock_details", {}).get("market_cap", 0))
    stock_info["price_snapshot"] = {
        **stock_info.get("price_snapshot", {}),
        "current_price": to_inr(stock_info.get("price_snapshot", {}).get("current_price", 0)),
        "previous_close": to_inr(stock_info.get("price_snapshot", {}).get("previous_close", 0)),
        "day_change": to_inr(stock_info.get("price_snapshot", {}).get("day_change", 0)),
        "open": to_inr(stock_info.get("price_snapshot", {}).get("open", 0)),
        "day_high": to_inr(stock_info.get("price_snapshot", {}).get("day_high", 0)),
        "day_low": to_inr(stock_info.get("price_snapshot", {}).get("day_low", 0)),
        "fifty_two_week_high": to_inr(stock_info.get("price_snapshot", {}).get("fifty_two_week_high", 0)),
        "fifty_two_week_low": to_inr(stock_info.get("price_snapshot", {}).get("fifty_two_week_low", 0)),
    }
    
    return {
        "ticker": ticker,
        "historical_data": chart_data,
        "predicted_trend": predicted_trend,
        "prediction": prediction_result,
        "stock_details": stock_info.get("stock_details", {}),
        "price_snapshot": stock_info.get("price_snapshot", {}),
        "sentiment": sentiment_result,
        "news": news_headlines[:5] # Return top 5 news
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
