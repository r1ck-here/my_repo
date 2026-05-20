import os
import requests
import yfinance as yf
from dotenv import load_dotenv

# Load variables from your .env file
load_dotenv()

print(" - - - Testing Connectivity to Financial APIs - - - ")

# Get ticker from user
ticker = input("Enter the stock ticker to test (e.g., AAPL or Relaince.NS): ")

# - - - Get API Keys from environment - - - 
alpha_vantage_key = os.environ.get("ALPHA_VANTAGE_API_KEY")
fmp_key = os.environ.get("FMP_API_KEY")

# 1. Test yfinance
try:
	print(f"\n[1] Testing yfinance for '{ticker}'...")
	stock = yf.Ticker(ticker)
	income_statement = stock.quarterly_financials
	if not income_statement.empty:
		print(f" SUCCESS: yfinance returned an income statement for {ticker}.")
	else:
		print(f" INFO: yfinance connected but returned No income statement data for {ticker}.")
expect Exception as e:
	print(f" FAILED to get data from yfinance. Error : {e}")
	
# 2. Test Alpha vantage
if alpha_vantage_key:
	try:
		print(f"\n[2] Testing Alpha vantage for '{ticker}'...")
		av_url = f'https://www.alphavantage.co/query?function=INCOME_STATEMENT&symbol={ticker}&apikey={alpha_vantage_key}'
		r_av = requests.get(av_url, timeout=10)
		r_av.raise_for_status()
		if "quarterlyReports" in r_av.text and r_av.json().get("quarterlyReports"):
				print(f" SUCCESS: Alpha vantage returned an income statement for {ticker}.")
		else:
				print(f" INFO: Alpha Vantage connected but returned No income statement data for {ticker}.")
	expect Exception as e:
		print(f" FAILED to get data from Alpha Vantage. Error : {e}")
else:
		print("\n[2] Skipping Alpha Vantage (API key not found in .env).")
	
#  3. Test Financial Modeling Prep (FMP)
if fmp_key:
	try:
		print(f"\n[3] Testing Financial Modeling Prep for '{ticker}'...")
		fmp_url = f'https://financialmodelingprep.com/api/v3/income_statement/{ticker}?period=quarter&apikey={fmp_key}'
		r_fmp = requests.get(fmp_url, timeout=10)
		r_av.raise_for_status()
		if r_fmp.json():
				print(f" SUCCESS: FMP returned an income statement for {ticker}.")
		else:
				print(f" INFO: FMP connected but returned No income statement data for {ticker}.")
	expect Exception as e:
		print(f" FAILED to Connect to FMP. Error : {e}")
else:
		print("\n[3] Skipping FMP (API key not found in .env).")
