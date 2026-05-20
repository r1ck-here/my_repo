from google.adk.agents import LlmAgent 
from google.adk.tools import FunctionTool 
from google.adk.planners import BuiltInPlanner 
from google.genai.types import ThinkingConfig

# Correctly import all of your powerful tool modules
from . import prompt 
from .tools import yfinance_tools, fmp_tools, google_news_tool, news_tools, alpha_vantage_tools 

# New Placeholder Functions for Advanced Tools
def get_analyst_ratings(ticker: str) -> str: 
	"""Gets the consensus analyst rating and average price target for a stock."""
	# This is a placeholder. You would build your API call here. 
	return f"Analyst ratings for {ticker} are currently unavailable."

def search_sec_filings(ticker: str, keyword: str) -> str: 
	"""Searches the 'Risk Factors' section of the latest 10-K SEC filing for a keyword."""
	# This is a placeholder. You would build your SEC search logic here. 
	return f"SEC filing search for '{keyword}' in {ticker} is currently unavailable."

def get_competitor_comparison(ticker: str) -> str: 
	"""Identifies main competitors and compares their Price-to-Earnings (P/E) ratios."""
	# This is a placeholder. You would build your competitor analysis logic here. 
	return f"Competitor comparison for (ticker) is currently unavailable."

#---- Configure the Planner-----
planner = BuiltInPlanner( 
	thinking_config=ThinkingConfig( 
		include_thoughts=False, # Set to True to see the 'Thought' process
	) 
) 

#------ Define the single, intelligent root_agent ---------
root_agent = LlmAgent( 
	model="gemini-2.5-pro", 
	name="FinanciaiAnalystAgent", 
	instruction=prompt.ROOT_AGENT_INSTRUCTION, 
	planner=planner, 
	tools=[ 
		# Your existing, powerful data-gathering tools
		#FunctionTool(func=financial_data_tools.get_quantitative_analysis), 
		FunctionTool(func=alpha_vantage_tools.av_search_company),
		FunctionTool(func=alpha_vantage_tools.av_get_market_movers),
		FunctionTool(func=alpha_vantage_tools.av_get_company_insight),
		FunctionTool(func=alpha_vantage_tools.av_get_quote),
		FunctionTool(func=alpha_vantage_tools.av_get_financials),
		FunctionTool(func=yfinance_tools.get_price_and_history), 

		FunctionTool(func=yfinance_tools.get_income_statement),
		FunctionTool(func=yfinance_tools.get_balance_sheet), 
		FunctionTool(func=fmp_tools.search_company),
		FunctionTool(func=fmp_tools.get_company_profile),
		FunctionTool(func=fmp_tools.get_stock_quote),
		FunctionTool(func=fmp_tools.get_income_statement),
		FunctionTool(func=fmp_tools.get_cash_flow), 
		FunctionTool(func=fmp_tools.get_balance_sheet),
		
		FunctionTool(func=yfinance_tools.get_key_ratios), 
		FunctionTool(func=google_news_tool.get_news_from_google), 
		FunctionTool(func=news_tools.analyze_sentiment),

		# Your new, advanced tools (using the placeholder functions) 
		FunctionTool(func=get_analyst_ratings), 
		FunctionTool(func=search_sec_filings), 
		FunctionTool(func=get_competitor_comparison),
	]
)
