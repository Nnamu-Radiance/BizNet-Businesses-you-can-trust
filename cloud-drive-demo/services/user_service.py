import grpc
from concurrent import futures
import generated.auth_pb2
import generated.auth_pb2_grpc

# Keep user data in memory for now
users = {}  # username -> {"password": str, "used_storage": int}

class UserService(generated.auth_pb2_grpc.UserServiceServicer):
    def SignUp(self, request, context):
        if request.username in users:
            return generated.auth_pb2.SignUpResponse(success=False, message="User exists")
        users[request.username] = {"password": request.password, "used_storage": 0}
        return generated.auth_pb2.SignUpResponse(success=True, message="User created")

    def Login(self, request, context):
        if request.username not in users or users[request.username]["password"] != request.password:
            return generated.auth_pb2.LoginResponse(success=False, message="Invalid credentials")
        return generated.auth_pb2.LoginResponse(success=True, message="Login successful")

    def GetStorageUsage(self, request, context):
        if request.username not in users:
            return generated.auth_pb2.StorageResponse(used_bytes=0, total_bytes=1073741824)
        used = users[request.username]["used_storage"]
        return generated.auth_pb2.StorageResponse(used_bytes=used, total_bytes=1073741824)
