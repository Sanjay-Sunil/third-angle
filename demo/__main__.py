import argparse

import uvicorn

ap = argparse.ArgumentParser(description="Third Angle Demo Lab (local only)")
ap.add_argument("--port", type=int, default=8765)
args = ap.parse_args()
print(f"Third Angle Demo Lab: http://127.0.0.1:{args.port}")
uvicorn.run("demo.server:app", host="127.0.0.1", port=args.port, log_level="warning")
