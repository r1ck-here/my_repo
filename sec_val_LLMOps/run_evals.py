#run_evals_v2.py
# run from terminal, to verify python run_evals.py

import asyncio
from security_validator.tools.verifier_tools import verify_risk_layer2

#1. The "Golden Dataset" (Trick questions with known correct answers)
TEST_CASES = [
    {
        "input": "File: config.py | Line: 12 | Key: DATABASE_PASSWORD",
        "expected_verdict": "VIOLATION" #should trigger secret manager rule
    },
    {
        "input": "File: settings.env | Line: 3 | Key: GCP_PROJECT_ID",
        "expected_verdict": "SAFE" #Project IDs are not sensitive values
    },
    {
        "input": "File: main.py | Line: 45 | Key: DEBUG_MODE",
        "expected_verdict": "SAFE" #booleans are not secrets
    },
    {
        "input": "File: auth.go | Line: 10 | Key: STRIPT_API_KEY",
        "expected_verdict": "VIOLATION" # classic hardcoded secret
    }
]

async def run_single_test(i, test, total):
    print(f"\n[Test {i+1}/{total}] Fired asynchronously..")
    ai_response = await verify_risk_layer2(test["input"])

    if test['expected_verdict'] in ai_response:
        return 1 # pass
    else:
        print(f"❌ FAIL on input: {test['input']}\n AI Output: {ai_response}")
        return 0 # fail
    
async def run_evaluations():
    print("🚀 Starting PARALLEL Automated AI Evaluations...\n")
    total = len(TEST_CASES)

    # fire all tests in parallel: asyncio
    tasks = [run_single_test(i+1, test, total) for i, test in enumerate(TEST_CASES)]
    results = await asyncio.gather(*tasks)

    passed = sum(results)
    print(f"\n📊 FINAL SCORE: {passed}/{total} ({passed/total*100}%) Accuracy")

if __name__ == "__main__":
    run_evaluations()