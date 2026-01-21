import grpc
from concurrent import futures
import generated.storage_pb2_grpc
import generated.storage_pb2
from services.storage_nodes import StorageNodeService
import sys
import os

class StorageServiceServicer(generated.storage_pb2_grpc.StorageServiceServicer):
    def __init__(self, node_id):
        node_folder = f"nodes/node{node_id}/data"
        self.service = StorageNodeService(node_folder)

    def UploadFile(self, request, context):
        ok = self.service.save_chunk(
            request.username,
            request.filename,
            request.chunk_id,
            request.filechunk
        )

        return generated.storage_service_pb2.FileUploadResponse(
            success=ok,
            message="Chunk saved"
        )

    def DownloadFile(self, request, context):
        chunk = self.service.get_chunk(
            request.username,
            request.filename,
            request.chunk_id
        )
        if chunk is None:
            return generated.storage_service_pb2.FileDownloadResponse(
                success=False,
                message="Chunk not found",
                filechunk=b""
            )

        return generated.storage_service_pb2.FileDownloadResponse(
            success=True,
            message="Chunk retrieved",
            filechunk=chunk
        )

    def ListFiles(self, request, context):
        files = self.service.list_files(request.username)
        return generated.storage_pb2_grpc.ListFilesResponse(
            filenames=files
        )


def serve(node_id):
    port = 50050 + node_id
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))

    generated.storage_pb2_grpc.add_StorageServiceServicer_to_server(
        StorageServiceServicer(node_id),
        server
    )

    server.add_insecure_port(f"[::]:{port}")
    print(f"Node {node_id} running on port {port}")
    server.start()
    server.wait_for_termination()


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python servers/node_server.py <node_id>")
        sys.exit(1)

    node_id = int(sys.argv[1])
    serve(node_id)
