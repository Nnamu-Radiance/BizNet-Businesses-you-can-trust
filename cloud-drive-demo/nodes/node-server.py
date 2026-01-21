import grpc
from concurrent import futures
import generated.storage_pb2_grpc
from services.storage_service import StorageService

def serve(node_id, port):
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    generated.storage_pb2_grpc.add_StorageServiceServicer_to_server(
        StorageService(node_id=node_id),
        server
    )
    
    server.add_insecure_port(f"[::]:{port}")
    print(f"Node {node_id} running on port {port}...")
    server.start()
    server.wait_for_termination()

if __name__ == "__main__":
    import sys
    node_id = int(sys.argv[1])  # Example: python node_server.py 1
    port = 50050 + node_id
    serve(node_id, port)
