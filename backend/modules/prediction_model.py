import pandas as pd
import numpy as np
from sklearn.linear_model import LinearRegression
from sklearn.model_selection import train_test_split
from sklearn.metrics import r2_score

def train_and_predict(df: pd.DataFrame) -> dict:
    """
    Trains a Linear Regression model on historical data.
    Predicts next day's price, trend, confidence, and risk level.
    """
    if df.empty or len(df) < 50:
        return {"error": "Not enough data for prediction (needs 50+ rows)"}
        
    df = df.copy()
    
    # Shift the target variable 'Close' by -1 to predict NEXT day's close
    df['Target'] = df['Close'].shift(-1)
    
    # The last row has NaN target, we keep it to predict the future
    future_row = df.iloc[[-1]]
    
    # Drop rows with NaN (including the last row for training)
    train_df = df.dropna()
    
    features = ['Open', 'High', 'Low', 'Volume', 'MA_10', 'MA_50', 'RSI']
    
    # Validate features exist
    for f in features:
        if f not in train_df.columns:
            return {"error": f"Missing feature {f}"}
            
    X = train_df[features]
    y = train_df['Target']
    
    # Train-test split
    X_train, X_test, y_train, y_test = train_test_split(X, y, test_size=0.2, random_state=42)
    
    model = LinearRegression()
    model.fit(X_train, y_train)
    
    # Evaluate model to get a 'confidence' score (using R^2)
    y_pred_test = model.predict(X_test)
    r2 = r2_score(y_test, y_pred_test)
    confidence = max(0, min(100, int(r2 * 100))) # scale to 0-100%
    
    # Predict next day
    X_future = future_row[features]
    predicted_price = model.predict(X_future)[0]
    
    # Current price is the close of the last available row
    current_price = future_row['Close'].values[0]

    # Market structure from the most recent price action.
    recent_window = df.tail(20).copy()
    recent_low = float(recent_window['Low'].min()) if 'Low' in recent_window.columns else current_price
    recent_high = float(recent_window['High'].max()) if 'High' in recent_window.columns else current_price
    recent_close_5 = float(df['Close'].iloc[-5]) if len(df) >= 5 else current_price
    recent_close_20 = float(df['Close'].iloc[-20]) if len(df) >= 20 else current_price
    ma10_now = float(future_row['MA_10'].values[0]) if 'MA_10' in future_row.columns else current_price
    ma50_now = float(future_row['MA_50'].values[0]) if 'MA_50' in future_row.columns else current_price
    rsi_now = float(future_row['RSI'].values[0]) if 'RSI' in future_row.columns else 50.0
    
    # Trend
    trend = "Up" if predicted_price > current_price else "Down"
    
    # Risk Level based on historical volatility (Standard Deviation of daily returns)
    df['Returns'] = df['Close'].pct_change()
    volatility = df['Returns'].std() * np.sqrt(252) # Annualized volatility
    
    if volatility < 0.2:
        risk_level = "Low"
    elif volatility < 0.4:
        risk_level = "Medium"
    else:
        risk_level = "High"
        
    # Suggestion
    expected_return = (predicted_price - current_price) / current_price
    if expected_return > 0.02: # > 2% expected growth
        suggestion = "Buy"
    elif expected_return < -0.02:
        suggestion = "Sell"
    else:
        suggestion = "Hold"

    # Stronger recommendation signal from expected return + model confidence.
    if expected_return >= 0.04 and confidence >= 70 and market_score >= 3:
        strong_suggestion = "Strong Buy"
    elif expected_return >= 0.015 and confidence >= 55 and market_score >= 1:
        strong_suggestion = "Buy"
    elif expected_return <= -0.04 and confidence >= 70 and market_score <= -3:
        strong_suggestion = "Strong Sell"
    elif expected_return <= -0.015 and confidence >= 55 and market_score <= -1:
        strong_suggestion = "Sell"
    else:
        strong_suggestion = "Hold"

    # Present-market timing and outlook.
    short_term_bias = "Bullish" if (predicted_price > current_price and rsi_now < 70 and current_price >= ma10_now) else "Bearish" if (predicted_price < current_price and rsi_now > 30) else "Neutral"
    long_term_bias = "Bullish" if current_price >= ma50_now and ma10_now >= ma50_now else "Bearish" if current_price < ma50_now and ma10_now < ma50_now else "Neutral"

    if short_term_bias == "Bullish":
        short_term_outlook = "Short-term momentum is positive and price is trading near or above the fast trend line."
    elif short_term_bias == "Bearish":
        short_term_outlook = "Short-term momentum is weak and downside pressure is visible."
    else:
        short_term_outlook = "Short-term setup is mixed, so confirmation is better than chasing the move."

    if long_term_bias == "Bullish":
        long_term_outlook = "Long-term structure remains constructive above the 50-day trend."
    elif long_term_bias == "Bearish":
        long_term_outlook = "Long-term structure is weak below the 50-day trend."
    else:
        long_term_outlook = "Long-term structure is neutral and needs a clearer breakout or pullback."

    market_score = 0
    if predicted_price > current_price:
        market_score += 1
    else:
        market_score -= 1

    if expected_return >= 0.01:
        market_score += 1
    elif expected_return <= -0.01:
        market_score -= 1

    if current_price >= ma10_now:
        market_score += 1
    else:
        market_score -= 1

    if ma10_now >= ma50_now:
        market_score += 1
    else:
        market_score -= 1

    if 35 <= rsi_now <= 65:
        market_score += 1
    elif rsi_now >= 75:
        market_score -= 2
    elif rsi_now <= 25:
        market_score += 1

    buy_zone_low = round(min(recent_low, current_price) * 0.995, 2)
    buy_zone_high = round(min(recent_low, current_price) * 1.015, 2)
    sell_zone_low = round(max(recent_high, current_price) * 0.985, 2)
    sell_zone_high = round(max(recent_high, current_price) * 1.005, 2)

    if market_score >= 3 and strong_suggestion in ["Strong Buy", "Buy"] and current_price <= buy_zone_high:
        timing_advice = "This is a reasonable buy zone if you are scaling in gradually."
        now_action = "Buy"
        now_timing = "Yes, buy now with staged entries."
    elif market_score <= -3 and strong_suggestion in ["Strong Sell", "Sell"] and current_price >= sell_zone_low:
        timing_advice = "This is a reasonable sell or profit-booking zone."
        now_action = "Sell"
        now_timing = "Yes, this is a good time to sell or trim positions."
    else:
        timing_advice = "Wait for either a deeper pullback into support or a stronger breakout confirmation."
        now_action = "Hold"
        now_timing = "Not the best moment to chase; wait for confirmation."

    market_phase = "Bullish" if current_price > ma50_now and ma10_now > ma50_now else "Bearish" if current_price < ma50_now and ma10_now < ma50_now else "Sideways"

    if market_score >= 4:
        market_recommendation = "Strong Buy"
    elif market_score >= 2:
        market_recommendation = "Buy"
    elif market_score <= -4:
        market_recommendation = "Strong Sell"
    elif market_score <= -2:
        market_recommendation = "Sell"
    else:
        market_recommendation = "Wait"

    recommendation_reason = (
        f"Model expects {expected_return * 100:.2f}% move with {confidence}% confidence and {risk_level.lower()} risk."
    )
        
    return {
        "current_price": round(current_price, 2),
        "predicted_price": round(predicted_price, 2),
        "expected_return_pct": round(expected_return * 100, 2),
        "trend": trend,
        "confidence": confidence,
        "risk_level": risk_level,
        "market_score": market_score,
        "market_recommendation": market_recommendation,
        "suggestion": suggestion,
        "strong_suggestion": strong_suggestion,
        "recommendation_reason": recommendation_reason
        ,"market_phase": market_phase,
        "short_term": {
            "bias": short_term_bias,
            "outlook": short_term_outlook,
            "timing": timing_advice,
        },
        "long_term": {
            "bias": long_term_bias,
            "outlook": long_term_outlook,
        },
        "timing": {
            "now_action": now_action,
            "now_timing": now_timing,
            "buy_zone": {
                "low": buy_zone_low,
                "high": buy_zone_high,
            },
            "sell_zone": {
                "low": sell_zone_low,
                "high": sell_zone_high,
            },
        }
    }
