import grpc
from concurrent import futures
import os
import sys
import yaml
import argparse

# Add parent directories to path so we can import generated
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))

from generated import storage_pb2, storage_pb2_grpc

# --- Parse command line arguments ---
parser = argparse.ArgumentParser(description='Storage Node Server')
parser.add_argument('--config', type=str, default='node_config.yaml', help='Config file name (default: node_config.yaml)')
args = parser.parse_args()

# --- Read node config ---
# Check if config is absolute path or relative
if os.path.isabs(args.config):
    CONFIG_FILE = args.config
else:
    # If it's relative, check if it exists as-is, otherwise look in script directory
    if os.path.exists(args.config):
        CONFIG_FILE = args.config
    else:
        CONFIG_FILE = os.path.join(os.path.dirname(__file__), args.config)

with open(CONFIG_FILE, "r") as f:
    config = yaml.safe_load(f)

NODE_ID = config["node_id"]
HOST = config["host"]
PORT = config["port"]
STORAGE_PATH = config["storage_path"]

# Make STORAGE_PATH absolute relative to script directory if it's relative
if not os.path.isabs(STORAGE_PATH):
    STORAGE_PATH = os.path.join(os.path.dirname(__file__), STORAGE_PATH)

# Ensure storage directory exists
os.makedirs(STORAGE_PATH, exist_ok=True)

print(f"Node {NODE_ID} starting on {HOST}:{PORT} with storage {STORAGE_PATH}")

# --- Storage service implementation ---
class StorageService(storage_pb2_grpc.StorageServiceServicer):
    
    def UploadFile(self, request, context):
        file_path = os.path.join(STORAGE_PATH, request.filename)
        
        try:
            with open(file_path, "wb") as f:
                f.write(request.filechunk)
            print(f"[UPLOAD] File saved: {request.filename} ({len(request.filechunk)} bytes)")
            return storage_pb2.FileUploadResponse(success=True, message="File uploaded successfully")
        except Exception as e:
            print(f"[UPLOAD ERROR] Failed to save {request.filename}: {e}")
            return storage_pb2.FileUploadResponse(success=False, message=f"Upload failed: {str(e)}")
    
    def DownloadFile(self, request, context):
        file_path = os.path.join(STORAGE_PATH, request.filename)
        
        if not os.path.exists(file_path):
            print(f"[DOWNLOAD] File not found: {request.filename}")
            return storage_pb2.FileDownloadResponse(filechunk=b"", success=False, message="File not found")
        
        try:
            with open(file_path, "rb") as f:
                data = f.read()
            print(f"[DOWNLOAD] File retrieved: {request.filename} ({len(data)} bytes)")
            return storage_pb2.FileDownloadResponse(filechunk=data, success=True, message="OK")
        except Exception as e:
            print(f"[DOWNLOAD ERROR] Failed to read {request.filename}: {e}")
            return storage_pb2.FileDownloadResponse(filechunk=b"", success=False, message=f"Download failed: {str(e)}")
    
    def GetNodeSpace(self, request, context):
        # Return available storage space
        try:
            import shutil
            stat = shutil.disk_usage(STORAGE_PATH)
            return storage_pb2.NodeSpaceResponse(
                total_space=stat.total,
                used_space=stat.used,
                free_space=stat.free
            )
        except Exception as e:
            return storage_pb2.NodeSpaceResponse(total_space=0, used_space=0, free_space=0)
    
    def DeleteFile(self, request, context):
        # Delete file from this node
        file_path = os.path.join(STORAGE_PATH, request.filename)
        try:
            if os.path.exists(file_path):
                os.remove(file_path)
                print(f"[DELETE] File deleted: {request.filename} from node {NODE_ID}")
                return storage_pb2.DeleteFileResponse(
                    success=True,
                    message=f"File deleted from node {NODE_ID}"
                )
            else:
                return storage_pb2.DeleteFileResponse(
                    success=True,
                    message=f"File not found on node {NODE_ID} (already deleted)"
                )
        except Exception as e:
            print(f"[DELETE ERROR] Failed to delete {request.filename}: {e}")
            return storage_pb2.DeleteFileResponse(
                success=False,
                message=f"Delete failed: {str(e)}"
            )

# --- Run gRPC server ---
def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    storage_pb2_grpc.add_StorageServiceServicer_to_server(StorageService(), server)
    server.add_insecure_port(f"{HOST}:{PORT}")
    server.start()
    print(f"Storage node {NODE_ID} running on {HOST}:{PORT}")
    server.wait_for_termination()

if __name__ == "__main__":
    serve()
