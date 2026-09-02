"""
FastAPI Server Startup Script for IPO Copilot
Starts the REST API server on http://localhost:8000
"""

import os
import sys
import uvicorn

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

if __name__ == "__main__":
    print("🚀 Starting IPO Copilot API Server on http://localhost:8000 ...")
    uvicorn.run("ipo_copilot.api.app:app", host="0.0.0.0", port=8000, reload=False)
