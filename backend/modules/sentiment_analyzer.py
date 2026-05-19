from vaderSentiment.vaderSentiment import SentimentIntensityAnalyzer

analyzer = SentimentIntensityAnalyzer()

def analyze_sentiment(texts: list) -> dict:
    """
    Analyzes sentiment of a list of news headlines.
    Returns average score and sentiment label.
    """
    if not texts:
        return {"score": 0.0, "label": "neutral"}
        
    scores = [analyzer.polarity_scores(text)['compound'] for text in texts]
    avg_score = sum(scores) / len(scores)
    
    if avg_score > 0.05:
        label = "positive"
    elif avg_score < -0.05:
        label = "negative"
    else:
        label = "neutral"
        
    return {
        "score": avg_score,
        "label": label
    }
