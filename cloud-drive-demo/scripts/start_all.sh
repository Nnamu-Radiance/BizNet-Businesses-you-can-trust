#!/bin/bash
# Start full cloud drive demo

echo "Starting auth server..."
python services/auth/server.py &

echo "Starting metadata server..."
python services/metadata/server.py &

# Start storage nodes
echo "Starting storage nodes..."
bash scripts/start_nodes.sh

echo "All servers and nodes started!"
