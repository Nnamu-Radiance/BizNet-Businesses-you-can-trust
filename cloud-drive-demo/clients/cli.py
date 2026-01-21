import grpc
from generated import auth_pb2, auth_pb2_grpc
from generated import storage_pb2, storage_pb2_grpc

AUTH_SERVER = "localhost:50050"
STORAGE_SERVER = "localhost:50051"  # node1 for simplicity

def signup():
    username = input("Username: ")
    password = input("Password: ")

    with grpc.insecure_channel(AUTH_SERVER) as channel:
        stub = auth_pb2_grpc.AuthServiceStub(channel)
        response = stub.Signup(auth_pb2.SignupRequest(username=username, password=password))

    print(response.message)
    return username if response.success else None

def login():
    username = input("Username: ")
    password = input("Password: ")

    with grpc.insecure_channel(AUTH_SERVER) as channel:
        stub = auth_pb2_grpc.AuthServiceStub(channel)
        response = stub.Login(auth_pb2.LoginRequest(username=username, password=password))

    print(response.message)
    return username if response.success else None

def list_files(username):
    with grpc.insecure_channel(STORAGE_SERVER) as channel:
        stub = storage_pb2_grpc.StorageServiceStub(channel)
        response = stub.ListFiles(storage_pb2.ListFilesRequest(username=username))
    print("Files:", response.filenames)

def upload_file(username):
    filename = input("File path to upload: ")
    try:
        with open(filename, "rb") as f:
            content = f.read()
    except FileNotFoundError:
        print("File not found.")
        return

    # Split into chunks
    chunk_size = 1024 * 1024  # 1 MB per chunk
    chunks = [content[i:i+chunk_size] for i in range(0, len(content), chunk_size)]

    with grpc.insecure_channel(STORAGE_SERVER) as channel:
        stub = storage_pb2_grpc.StorageServiceStub(channel)
        for idx, chunk in enumerate(chunks):
            response = stub.UploadFile(
                storage_pb2.FileUploadRequest(
                    username=username,
                    filename=filename,
                    filesize=len(content),
                    filechunk=chunk,
                    chunk_id=idx
                )
            )
            if not response.success:
                print("Error:", response.message)
                return
    print("Upload completed!")

def download_file(username):
    filename = input("File name to download: ")
    output_path = input("Save as: ")

    with grpc.insecure_channel(STORAGE_SERVER) as channel:
        stub = storage_pb2_grpc.StorageServiceStub(channel)
        content = b""
        chunk_id = 0
        while True:
            response = stub.DownloadFile(storage_pb2.FileDownloadRequest(
                username=username, filename=filename, chunk_id=chunk_id))
            if not response.success:
                break
            content += response.filechunk
            chunk_id += 1

    if content:
        with open(output_path, "wb") as f:
            f.write(content)
        print("Download completed!")
    else:
        print("File not found or empty.")

def main():
    print("Welcome to Mini Cloud CLI")
    action = input("Do you want to [signup/login]? ").lower()
    username = signup() if action == "signup" else login()
    if not username:
        return

    while True:
        print("\nActions: list, upload, download, quit")
        cmd = input("> ").lower()
        if cmd == "list":
            list_files(username)
        elif cmd == "upload":
            upload_file(username)
        elif cmd == "download":
            download_file(username)
        elif cmd == "quit":
            break
        else:
            print("Unknown command.")

if __name__ == "__main__":
    main()
