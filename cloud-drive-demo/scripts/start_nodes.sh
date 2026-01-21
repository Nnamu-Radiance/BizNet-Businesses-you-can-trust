#!/bin/bash
# Start all storage nodes

echo "Starting storage nodes..."

for i in {1..5}
do
    echo "Starting node $i on port $((50050 + i))..."
    python services/storage_nodes/node.py --config services/storage_nodes/configs/node$i.yaml &
done

echo "All storage nodes started."
