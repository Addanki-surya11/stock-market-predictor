import yfinance as yf
import pandas as pd
from functools import lru_cache
import string


def _normalize_text(value: str) -> str:
    return " ".join((value or "").strip().lower().split())


MARKET_UNIVERSE_SEEDS = [
    *list(string.ascii_uppercase),
    "bank", "finance", "pharma", "power", "steel", "auto", "infra", "it",
    "fmcg", "oil", "metal", "cement", "telecom", "realty", "insurance",
    "technology", "consumer", "energy", "media", "logistics", "hospital",
]

MARKET_UNIVERSE_FALLBACKS = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "SBIN.NS", "INFY.NS",
    "BHARTIARTL.NS", "ITC.NS", "LT.NS", "ASIANPAINT.NS", "HINDUNILVR.NS",
    "KOTAKBANK.NS", "AXISBANK.NS", "BAJFINANCE.NS", "MARUTI.NS", "SUNPHARMA.NS",
    "TITAN.NS", "ULTRACEMCO.NS", "NESTLEIND.NS", "WIPRO.NS", "HCLTECH.NS",
    "ONGC.NS", "NTPC.NS", "POWERGRID.NS", "TATAMOTORS.NS", "TATASTEEL.NS",
    "TATAPOWER.NS", "TATACONSUM.NS", "TRENT.NS", "VOLTAS.NS", "INDHOTEL.NS",
    "ADANIPORTS.NS", "ADANIENT.NS", "COALINDIA.NS", "BAJAJFINSV.NS", "M&M.NS",
    "GRASIM.NS", "JSWSTEEL.NS", "HINDALCO.NS", "TECHM.NS", "EICHERMOT.NS",
]


def _quote_to_market_item(quote: dict) -> dict:
    symbol = str(quote.get("symbol") or "").upper()
    name = quote.get("shortname") or quote.get("longname") or quote.get("name") or symbol
    return {
        "symbol": symbol,
        "name": name,
        "exchange": quote.get("exchange") or quote.get("exchDisp") or "N/A",
        "quote_type": quote.get("quoteType") or "N/A",
    }


def _is_indian_market_item(item: dict) -> bool:
    symbol = (item.get("symbol") or "").upper()
    exchange = (item.get("exchange") or "").upper()
    return symbol.endswith(".NS") or symbol.endswith(".BO") or exchange in {"NSE", "BSE", "NSI", "BSEI"}


@lru_cache(maxsize=1)
def _cached_market_universe() -> tuple:
    collected = {}

    for seed in MARKET_UNIVERSE_SEEDS:
        try:
            search = yf.Search(seed, max_results=20)
            quotes = getattr(search, "quotes", []) or []
        except Exception:
            quotes = []

        for quote in quotes:
            item = _quote_to_market_item(quote)
            symbol = item["symbol"]
            if not symbol or item["quote_type"] not in {"EQUITY", "ETF"}:
                continue
            collected[symbol] = item

    for symbol in MARKET_UNIVERSE_FALLBACKS:
        if symbol not in collected:
            collected[symbol] = {
                "symbol": symbol,
                "name": symbol,
                "exchange": "NSE",
                "quote_type": "EQUITY",
            }

    ordered = sorted(collected.values(), key=lambda item: (0 if _is_indian_market_item(item) else 1, item["symbol"]))
    return tuple(ordered)


def get_market_universe(limit: int = 250) -> list:
    universe = list(_cached_market_universe())
    indian_items = [item for item in universe if _is_indian_market_item(item)]
    other_items = [item for item in universe if not _is_indian_market_item(item)]
    universe = indian_items + other_items
    return universe[:max(1, limit)]


def search_market_universe(user_input: str, limit: int = 50) -> list:
    query = _normalize_text(user_input)
    universe = list(_cached_market_universe())
    indian_items = [item for item in universe if _is_indian_market_item(item)]
    other_items = [item for item in universe if not _is_indian_market_item(item)]
    universe = indian_items + other_items

    if not query:
        return universe[:max(1, limit)]

    matches = []
    for item in universe:
        symbol_norm = item["symbol"].lower()
        name_norm = _normalize_text(item.get("name", ""))
        if query in symbol_norm or query in name_norm:
            matches.append(item)

    return matches[:max(1, limit)]


def get_currency_to_inr_rate(currency: str) -> float:
    """
    Returns the conversion rate from the given currency to INR.
    If the currency is already INR or the rate cannot be fetched, falls back to 1.0.
    """
    currency = (currency or "INR").upper()
    if currency == "INR":
        return 1.0

    pair = f"{currency}INR=X"
    try:
        history = yf.Ticker(pair).history(period="5d")
        if not history.empty and "Close" in history.columns:
            return float(history["Close"].iloc[-1])
    except Exception:
        pass

    return 1.0


def resolve_ticker(user_input: str) -> str:
    """
    Best-effort conversion from a user-provided stock name or ticker to a ticker.
    Falls back to the original uppercase input when lookup fails.
    """
    query = (user_input or "").strip()
    if not query:
        return ""

    candidate = query.upper()

    ticker_aliases = {
        "TCS": "TCS.NS",
        "TATAMOTORS": "TATAMOTORS.NS",
        "TATAPOWER": "TATAPOWER.NS",
        "TATACONSUM": "TATACONSUM.NS",
        "TATASTEEL": "TATASTEEL.NS",
        "TATACHEM": "TATACHEM.NS",
        "TATACOMM": "TATACOMM.NS",
        "TATAELXSI": "TATAELXSI.NS",
        "TATATECH": "TATATECH.NS",
        "TRENT": "TRENT.NS",
        "VOLTAS": "VOLTAS.NS",
        "INDHOTEL": "INDHOTEL.NS",
        "TATAMTRDVR": "TATAMTRDVR.NS",
        "SBIN": "SBIN.NS",
        "RELIANCE": "RELIANCE.NS",
        "ICICIBANK": "ICICIBANK.NS",
        "HDFCBANK": "HDFCBANK.NS",
        "INFY": "INFY.NS",
        "INFOSYS": "INFY.NS",
    }
    if candidate in ticker_aliases:
        return ticker_aliases[candidate]

    # If the input looks like a ticker, prefer direct Indian equity suffix matches.
    if candidate.isalpha() and len(candidate) <= 8:
        for suffix in (".NS", ".BO"):
            equity_candidate = f"{candidate}{suffix}"
            try:
                quick_hist = yf.Ticker(equity_candidate).history(period="5d")
                if not quick_hist.empty:
                    return equity_candidate
            except Exception:
                pass

    try:
        # Validate candidate ticker first.
        quick_hist = yf.Ticker(candidate).history(period="5d")
        if not quick_hist.empty:
            return candidate
    except Exception:
        pass

    exact = search_stock_candidates(query, max_results=10)
    if len(exact) == 1:
        return exact[0]["symbol"]

    for item in exact:
        if item["symbol"].upper() == candidate:
            return item["symbol"]
        if _normalize_text(item.get("name", "")) == _normalize_text(query):
            return item["symbol"]
        if _normalize_text(item.get("short_name", "")) == _normalize_text(query):
            return item["symbol"]

    try:
        search = yf.Search(query, max_results=1)
        quotes = getattr(search, "quotes", []) or []
        if quotes and "symbol" in quotes[0]:
            return str(quotes[0]["symbol"]).upper()
    except Exception:
        pass

    return query.upper()


def search_stock_candidates(user_input: str, max_results: int = 8) -> list:
    """
    Returns a short list of possible matches for an ambiguous company name or ticker.
    Each candidate includes the symbol, name, exchange, and a simple confidence score.
    """
    query = (user_input or "").strip()
    if not query:
        return []

    try:
        search = yf.Search(query, max_results=max_results)
        quotes = getattr(search, "quotes", []) or []
    except Exception:
        quotes = []

    # Add a few hard matches for common partial-name searches.
    try:
        extra_search = yf.Search(query[:5], max_results=max_results)
        extra_quotes = getattr(extra_search, "quotes", []) or []
        quotes.extend(extra_quotes)
    except Exception:
        pass

    candidates = []
    seen = set()
    query_norm = _normalize_text(query)

    for quote in quotes:
        symbol = str(quote.get("symbol") or "").upper()
        if not symbol or symbol in seen:
            continue

        name = quote.get("shortname") or quote.get("longname") or quote.get("name") or symbol
        exchange = quote.get("exchange") or quote.get("exchDisp") or "N/A"
        quote_type = quote.get("quoteType") or "N/A"
        symbol_score = 0
        symbol_norm = symbol.lower()
        name_norm = _normalize_text(name)

        if symbol_norm == query.lower():
            symbol_score += 80
        if name_norm == query_norm:
            symbol_score += 70
        if query_norm in name_norm:
            symbol_score += 30
        if query.lower() in symbol_norm:
            symbol_score += 20

        candidates.append({
            "symbol": symbol,
            "name": name,
            "exchange": exchange,
            "quote_type": quote_type,
            "score": symbol_score,
        })
        seen.add(symbol)

    # Add name/symbol prefix fallbacks for broad company search terms.
    if len(candidates) < max_results:
        fallback_terms = {
            "tata": [
                "TATAMOTORS.NS",
                "TATAPOWER.NS",
                "TATACONSUM.NS",
                "TCS.NS",
                "TATASTEEL.NS",
                "TATACHEM.NS",
                "TATACOMM.NS",
                "TRENT.NS",
                "TATELCO.NS",
                "RAMCOCEM.NS",
                "VOLTAS.NS",
                "INDHOTEL.NS",
                "CHALET.NS",
                "TATAMTRDVR.NS",
                "OBEROIRLTY.NS",
                "TATAELXSI.NS",
                "TATATECH.NS",
                "RALLIS.NS",
                "TATAPHARM.NS",
                "BFINVEST.NS",
                "INDIACEM.NS",
            ],
            "tcs": ["TCS.NS", "TCS.BO"],
            "reliance": ["RELIANCE.NS"],
            "sbi": ["SBIN.NS"],
            "infy": ["INFY.NS"],
            "infosys": ["INFY.NS"],
            "hdfc": ["HDFCBANK.NS", "HDFC.NS"],
            "icici": ["ICICIBANK.NS"],
        }
        for symbol in fallback_terms.get(query_norm, []):
            if symbol in seen:
                continue
            candidates.append({
                "symbol": symbol,
                "name": symbol,
                "exchange": "NSE",
                "quote_type": "EQUITY",
                "score": 10,
            })
            seen.add(symbol)

    candidates.sort(key=lambda item: (item["score"], item["symbol"]), reverse=True)
    return candidates[:max_results]

def fetch_stock_data(ticker: str, period="1y") -> pd.DataFrame:
    """
    Fetches historical stock data from yfinance.
    """
    stock = yf.Ticker(ticker)
    hist = stock.history(period=period)
    
    if hist.empty:
        return pd.DataFrame()
        
    hist.reset_index(inplace=True)
    # yfinance Date might be timezone aware, make it string
    if 'Date' in hist.columns:
        hist['Date'] = pd.to_datetime(hist['Date']).dt.strftime('%Y-%m-%d')
    elif 'Datetime' in hist.columns:
        hist['Date'] = pd.to_datetime(hist['Datetime']).dt.strftime('%Y-%m-%d')
        hist.drop('Datetime', axis=1, inplace=True)
        
    # Keep required columns
    cols = ['Date', 'Open', 'High', 'Low', 'Close', 'Volume']
    hist = hist[[c for c in cols if c in hist.columns]]
    
    return hist

def fetch_stock_news(ticker: str) -> list:
    """
    Fetches recent news for the ticker from yfinance.
    """
    stock = yf.Ticker(ticker)
    try:
        news = stock.news
        return [item['title'] for item in news if 'title' in item]
    except Exception as e:
        return []


def fetch_stock_details(ticker: str) -> dict:
    """
    Fetches company profile and live price snapshot for the ticker.
    Returns two sections: stock_details and price_snapshot.
    """
    stock = yf.Ticker(ticker)

    info = {}
    try:
        info = stock.info or {}
    except Exception:
        info = {}

    history = pd.DataFrame()
    try:
        history = stock.history(period="5d")
    except Exception:
        history = pd.DataFrame()

    last_close = float(history["Close"].iloc[-1]) if not history.empty else None
    prev_close = float(history["Close"].iloc[-2]) if len(history.index) > 1 else None

    change = None
    change_pct = None
    if last_close is not None and prev_close not in (None, 0):
        change = last_close - prev_close
        change_pct = (change / prev_close) * 100

    stock_details = {
        "company_name": info.get("longName") or info.get("shortName") or ticker,
        "symbol": ticker,
        "exchange": info.get("exchange") or "N/A",
        "sector": info.get("sector") or "N/A",
        "industry": info.get("industry") or "N/A",
        "country": info.get("country") or "N/A",
        "market_cap": info.get("marketCap") or 0,
        "currency": info.get("currency") or "USD",
        "website": info.get("website") or "",
    }

    price_snapshot = {
        "current_price": round(last_close, 2) if last_close is not None else 0,
        "previous_close": round(prev_close, 2) if prev_close is not None else 0,
        "day_change": round(change, 2) if change is not None else 0,
        "day_change_pct": round(change_pct, 2) if change_pct is not None else 0,
        "open": round(float(info.get("open", 0)), 2),
        "day_high": round(float(info.get("dayHigh", 0)), 2),
        "day_low": round(float(info.get("dayLow", 0)), 2),
        "fifty_two_week_high": round(float(info.get("fiftyTwoWeekHigh", 0)), 2),
        "fifty_two_week_low": round(float(info.get("fiftyTwoWeekLow", 0)), 2),
        "volume": int(info.get("volume", 0) or 0),
        "avg_volume": int(info.get("averageVolume", 0) or 0),
    }

    return {
        "stock_details": stock_details,
        "price_snapshot": price_snapshot,
    }
