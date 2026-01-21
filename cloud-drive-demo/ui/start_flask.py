#!/usr/bin/env python3
import sys
import os

# Add parent directory to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

try:
    from ui.app import app
    print("✓ Flask app imported successfully")
    print("✓ Starting Flask on 0.0.0.0:8080")
    app.run(host="0.0.0.0", port=8080, debug=False, use_reloader=False)
except Exception as e:
    print(f"✗ Error: {e}")
    import traceback
    traceback.print_exc()
