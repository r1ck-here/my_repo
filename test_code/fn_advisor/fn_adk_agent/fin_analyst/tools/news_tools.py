from google.cloud import language_v1
import traceback 
import pandas as pd 
#from .utils import retry

#@retry()
def analyze_sentiment(text: str) -> str:
    """Analyzes the sentiment of each headline in a block of text. """ 
    try:
        # --- BUG FIX: Ensure input is a string before processing ---
        if not isinstance(text. str) or not text.strip(): 
            return "No valid text provided for sentiment analysis."

        client = language_v1.LanguageServiceClient()
        headlines = text.strip().split('\\n') 
        results = [] 
        for headline in headlines: 
            if not headline.strip(): continue

            document = language_v1.Document(content=headline, type_=language_v1.Document.Type.PLAIN_TEXT) 
            sentiment = client.analyze_sentiment(document=document).document_sentiment 
            results.append({'headline': headline, 'score': sentiment.score})

        if not results: return "No valid headlines were provided to analyze."
        
        df = pd.Dataframe(results)
        summary = (f"Sentiment Analysis Summary:\n"
                    f"Overa1l Average Score: {df['score'].mean():.2f}\n"
                    f"Positive Headlines (>0.2): {len(df[df['score'] >= 0.2])}\n"
                    f"Negative Headlines (<-0.2): {len(df[df['score'] <= -0.2])}\n"
                    f"Neutral Headlines: {len(df[(df['score'] > -0.2) & (df['score'] < 0.2)])}\n" 
                    f"--- Individual Scores ---\n{df.to_string()}")

        return summary
    except Exception as e:
        return f"Error analyzing sentiment: {traceback.format_exc()}"
        