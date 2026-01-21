import grpc
from concurrent import futures
import generated.storage_pb2
import generated.storage_pb2_grpc
import generated.messaging_pb2
import generated.messaging_pb2_grpc
from user_service import UserService, users

# In-memory storage per user
files = {}  # username -> {filename -> [chunks]}

class StorageService(generated.storage_pb2_grpc.StorageServiceServicer):
    def UploadFile(self, request, context):
        user = request.username
        if user not in users:
            return generated.storage_pb2.FileUploadResponse(success=False, message="User not found")

        # Initialize storage
        if user not in files:
            files[user] = {}
        if request.filename not in files[user]:
            files[user][request.filename] = {}

        # Save chunk
        files[user][request.filename][request.chunk_id] = request.filechunk
        users[user]["used_storage"] += len(request.filechunk)

        return generated.storage_pb2.FileUploadResponse(success=True, message=f"Chunk {request.chunk_id} saved")

    def DownloadFile(self, request, context):
        user = request.username
        filename = request.filename
        chunk_id = request.chunk_id

        try:
            chunk = files[user][filename][chunk_id]
            return generated.storage_pb2.FileDownloadResponse(filechunk=chunk, success=True, message="Chunk retrieved")
        except KeyError:
            return generated.storage_pb2.FileDownloadResponse(filechunk=b"", success=False, message="Chunk not found")

    def ListFiles(self, request, context):
        user = request.username
        filenames = list(files.get(user, {}).keys())
        return generated.storage_pb2.ListFilesResponse(filenames=filenames)

class NodeService(generated.messaging_pb2_grpc.NodeServiceServicer):
    def ReplicateFile(self, request, context):
        # Save chunk in-memory (simulate replication)
        # Could reuse StorageService logic
        return generated.messaging_pb2.FileReplicationResponse(success=True, message=f"Chunk {request.chunk_id} replicated")
    
def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))

    # Add all services
    generated.user_pb2_grpc.add_UserServiceServicer_to_server(UserService(), server)
    generated.storage_pb2_grpc.add_StorageServiceServicer_to_server(StorageService(), server)
    generated.messaging_pb2_grpc.add_NodeServiceServicer_to_server(NodeService(), server)

    port = 50051
    server.add_insecure_port(f"[::]:{port}")
    print(f"🚀 Node server running on port {port}")
    server.start()
    server.wait_for_termination()

if __name__ == "__main__":
    serve()
