#!/bin/bash
# Stop all running servers

echo "Stopping all servers..."

# Kill Python processes related to cloud-drive-demo
pkill -f "services/auth/server.py"
pkill -f "services/metadata/server.py"
pkill -f "services/storage_nodes/node.py"

echo "All servers stopped."
