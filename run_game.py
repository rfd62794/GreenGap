import uvicorn
import os
import sys

if __name__ == "__main__":
    # Ensure backend directory is in path
    sys.path.append(os.path.join(os.path.dirname(__file__), "backend"))
    
    print("🌱 Starting GreenGap Simulation Server...")
    print("🌍 Open your browser to: http://localhost:8000")
    
    # Run the uvicorn server
    # We reload=True for development convenience
    uvicorn.run("backend.main:app", host="0.0.0.0", port=8000, reload=True)
