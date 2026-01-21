import grpc
from concurrent import futures
from generated import metadata_pb2, metadata_pb2_grpc

# In-memory storage of file locations
file_locations = {}

class MetadataService(metadata_pb2_grpc.MetadataServiceServicer):
    def GetFileLocation(self, request, context):
        key = f"{request.username}:{request.filename}"
        nodes = file_locations.get(key, [])
        if nodes:
            return metadata_pb2.FileLocationResponse(
                nodes=nodes,
                success=True,
                message="File locations found"
            )
        else:
            return metadata_pb2.FileLocationResponse(
                nodes=[],
                success=False,
                message="File not found"
            )

    def UpdateFileLocation(self, request, context):
        key = f"{request.username}:{request.filename}"
        file_locations[key] = list(request.nodes)
        return metadata_pb2.FileUpdateResponse(
            success=True,
            message="File locations updated"
        )

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    metadata_pb2_grpc.add_MetadataServiceServicer_to_server(MetadataService(), server)
    server.add_insecure_port("[::]:50052")  # Metadata service on port 50052
    server.start()
    print("Metadata server running on port 50052...")
    server.wait_for_termination()

if __name__ == "__main__":
    serve()
