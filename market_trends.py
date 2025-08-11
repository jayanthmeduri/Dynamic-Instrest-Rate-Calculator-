import requests
import math
from jugaad_data.rbi import RBI

# -----------------------------
# 🔑 API Setup
# -----------------------------
ALPHA_VANTAGE_KEY = "DNURB4RQKAN0HBWX"  # Replace with your key

# -----------------------------
# 🔧 Utility: Logistic Z-score Normalization
# -----------------------------
def logistic_normalize(value, mean, std, inverse=False):
    if std == 0:
        return 5.0
    z = (value - mean) / std
    prob = 1 / (1 + math.exp(-z))  # sigmoid
    score = prob * 10
    return 10 - score if inverse else score

# -----------------------------
# 📈 Fetch Live & Simulated Data
# -----------------------------

def fetch_repo_rate():
    rbi = RBI()
    rates = rbi.current_rates()
    return float(rates.get("Policy Repo Rate", "6.00%").strip('%'))

def fetch_bond_yield(symbol="IN10Y.BOND"):
    url = f"https://www.alphavantage.co/query?function=GLOBAL_QUOTE&symbol={symbol}&apikey={ALPHA_VANTAGE_KEY}"
    try:
        response = requests.get(url)
        data = response.json()
        return float(data["Global Quote"]["05. price"])
    except:
        return 6.39  # fallback

def fetch_stock_5d_change(symbol="HDFCBANK.BSE"):
    url = f"https://www.alphavantage.co/query?function=TIME_SERIES_DAILY_ADJUSTED&symbol={symbol}&apikey={ALPHA_VANTAGE_KEY}"
    try:
        res = requests.get(url).json()
        prices = list(res["Time Series (Daily)"].items())
        if len(prices) >= 5:
            today = float(prices[0][1]["4. close"])
            prev = float(prices[4][1]["4. close"])
            return ((today - prev) / prev) * 100
    except:
        return 0
    return 0

def fetch_inflation():
    return 5.22  # Simulated April 2025 data

def fetch_gdp_growth():
    return 5.4  # Simulated latest projection

def fetch_sentiment():
    return 0.2  # Simulated: from -1 to +1

# -----------------------------
# 🛡️ Risk Adjustment
# -----------------------------
def adjust_for_risk(score, stock_score, volatility):
    if stock_score < 4 or volatility > 4:
        return max(score - 1.0, 0)  # reduce score for risky conditions
    return score

# -----------------------------
# 📊 Main Trend Score Logic
# -----------------------------
def calculate_trend_score():
    # Fetch live/simulated data
    repo = fetch_repo_rate()
    inflation = fetch_inflation()
    bond = fetch_bond_yield()
    gdp = fetch_gdp_growth()
    stock_change = fetch_stock_5d_change()
    sentiment = fetch_sentiment()

    # Estimate volatility (absolute daily % change)
    volatility = abs(stock_change) / 5  # crude proxy for stock volatility

    # Z-score based scoring
    repo_score     = logistic_normalize(repo,      mean=6.0,  std=0.5, inverse=True)
    inflation_score= logistic_normalize(inflation, mean=5.5,  std=1.0, inverse=True)
    bond_score     = logistic_normalize(bond,      mean=6.7,  std=0.4, inverse=True)
    gdp_score      = logistic_normalize(gdp,       mean=5.0,  std=1.5)
    stock_score    = logistic_normalize(stock_change, mean=0, std=3.0)
    sentiment_score= (sentiment + 1) * 5  # [-1,1] → [0,10]

    # Final weighted average
    raw_score = (
        repo_score     * 0.25 +
        inflation_score* 0.20 +
        bond_score     * 0.10 +
        gdp_score      * 0.20 +
        stock_score    * 0.15 +
        sentiment_score* 0.10
    )

    final_score = round(adjust_for_risk(raw_score, stock_score, volatility), 2)
    return final_score

def explain_score(score):
    if score < 4:
        return "⚠️ Unfavorable: High risk and tight economic conditions."
    elif score < 7:
        return "📉 Neutral: Mixed signals, recommend caution."
    else:
        return "📈 Favorable: Good conditions for competitive lending."

# -----------------------------
# 🚀 Run
# -----------------------------
def run_trend_analysis():
    score = calculate_trend_score()
    print(f"📊 Market Trend Score: {score}/10")
    print(f"ℹ️ Interpretation: {explain_score(score)}")
    return score