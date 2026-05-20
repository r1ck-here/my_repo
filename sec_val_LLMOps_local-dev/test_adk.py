import google.adk as adk

def test_connection():
    try:
        print("Checking ADK connection..")
        # to test if library can initialize
        agent = adk.Agent(name="ConnectionTester")
        print(f"✅ ADK Initialized successfully: {agent.name}")
    except Exception as e:
        print(f"❌ ADK Error: {e}")

if __name__ == "__main__":
    test_connection()