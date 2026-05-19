import os
import pandas as pd

DATA_DIR = os.path.join(os.path.dirname(os.path.dirname(__file__)), "data")
DATA_FILE = os.path.join(DATA_DIR, "stock_data.csv")

def ensure_data_dir():
    if not os.path.exists(DATA_DIR):
        os.makedirs(DATA_DIR)

def save_or_append_data(df: pd.DataFrame, ticker: str):
    """
    Appends new data to the CSV or creates it if it doesn't exist.
    """
    ensure_data_dir()
    df = df.copy()
    df['Ticker'] = ticker
    
    if os.path.exists(DATA_FILE):
        existing_df = pd.read_csv(DATA_FILE)
        # Combine and drop duplicates based on Date and Ticker
        combined = pd.concat([existing_df, df])
        if 'Date' in combined.columns:
            combined = combined.drop_duplicates(subset=['Date', 'Ticker'], keep='last')
            combined['Date'] = pd.to_datetime(combined['Date'], errors='coerce')
            combined = combined.sort_values(by=['Ticker', 'Date'])
            combined['Date'] = combined['Date'].dt.strftime('%Y-%m-%d')
        combined.to_csv(DATA_FILE, index=False)
    else:
        df.to_csv(DATA_FILE, index=False)

def load_data(ticker: str = None) -> pd.DataFrame:
    if not os.path.exists(DATA_FILE):
        return pd.DataFrame()
    df = pd.read_csv(DATA_FILE)
    if ticker:
        df = df[df['Ticker'] == ticker]
    return df
