from gnews import GNews
import traceback
#from .utils import retru

#@retry()
def get_news_from_google(query: str) -> str:
    """
    Gets recent news headlines from a given query (like a company name or ticket) from the GNews service. 
    This is a very reliable tool.
    """
    print(f"Tool Called: get_news_from_google(query='{query}')")
    try:
        google_news = GNews()
        news = google_news.get_news(query)
        # Get titles from the top 3 articles
        headlines = [item['title'] for item in news[:3]]

        if not headlines:
            return "No recent news found from Google news"

        return "\\n".join(headlines)
    except Exception as e:
        return f"Error using GNews: {traceback.format_exc()}"
