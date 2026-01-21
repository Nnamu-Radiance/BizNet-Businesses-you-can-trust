import grpc
from concurrent import futures
import json
import os
import sys
import time

# Make sure we can import the generated stubs
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "..", ".."))

from generated import messaging_pb2, messaging_pb2_grpc

# Database file for messages and shared files
os.makedirs(BASE_DIR, exist_ok=True)
MESSAGES_DB = os.path.join(BASE_DIR, "messages_db.json")
SHARED_FILES_DB = os.path.join(BASE_DIR, "shared_files_db.json")

def load_messages_db():
    if os.path.exists(MESSAGES_DB):
        with open(MESSAGES_DB, 'r') as f:
            return json.load(f)
    return {}

def save_messages_db(db):
    with open(MESSAGES_DB, 'w') as f:
        json.dump(db, f, indent=2)

def load_shared_files_db():
    if os.path.exists(SHARED_FILES_DB):
        with open(SHARED_FILES_DB, 'r') as f:
            return json.load(f)
    return {}

def save_shared_files_db(db):
    with open(SHARED_FILES_DB, 'w') as f:
        json.dump(db, f, indent=2)

class MessagingService(messaging_pb2_grpc.MessagingServiceServicer):
    
    def SendMessage(self, request, context):
        """Store a message from one user to another"""
        db = load_messages_db()
        
        # Create message entry
        message_entry = {
            "from_user": request.from_user,
            "to_user": request.to_user,
            "message": request.message,
            "timestamp": request.timestamp,
            "direction": "received"  # Will be marked as received for recipient
        }
        
        # Store for recipient (received messages)
        if request.to_user not in db:
            db[request.to_user] = []
        message_entry_received = message_entry.copy()
        message_entry_received["direction"] = "received"
        db[request.to_user].append(message_entry_received)
        
        # Store for sender (sent messages)
        if request.from_user not in db:
            db[request.from_user] = []
        message_entry_sent = message_entry.copy()
        message_entry_sent["direction"] = "sent"
        db[request.from_user].append(message_entry_sent)
        
        save_messages_db(db)
        
        return messaging_pb2.SendMessageResponse(
            success=True,
            message=f"Message sent to {request.to_user}"
        )
    
    def GetMessages(self, request, context):
        """Retrieve all messages for a user"""
        db = load_messages_db()
        messages = db.get(request.username, [])
        
        # Convert to proto messages
        proto_messages = [
            messaging_pb2.Message(
                from_user=msg["from_user"],
                to_user=msg["to_user"],
                message=msg["message"],
                timestamp=msg["timestamp"],
                direction=msg.get("direction", "")
            )
            for msg in messages
        ]
        
        return messaging_pb2.GetMessagesResponse(messages=proto_messages)
    
    def ShareFile(self, request, context):
        """Share a file with another user"""
        db = load_shared_files_db()
        
        # Create shared file entry
        if request.to_user not in db:
            db[request.to_user] = []
        
        shared_file_entry = {
            "from_user": request.from_user,
            "filename": request.filename,
            "message": request.message,
            "timestamp": request.timestamp,
            "accepted": False
        }
        
        db[request.to_user].append(shared_file_entry)
        save_shared_files_db(db)
        
        return messaging_pb2.ShareFileResponse(
            success=True,
            message=f"File '{request.filename}' shared with {request.to_user}"
        )
    
    def GetSharedFiles(self, request, context):
        """Retrieve all files shared with a user"""
        db = load_shared_files_db()
        shared_files = db.get(request.username, [])
        
        # Convert to proto messages
        proto_shared_files = [
            messaging_pb2.SharedFile(
                from_user=sf["from_user"],
                filename=sf["filename"],
                message=sf["message"],
                timestamp=sf["timestamp"],
                accepted=sf["accepted"]
            )
            for sf in shared_files
        ]
        
        return messaging_pb2.GetSharedFilesResponse(shared_files=proto_shared_files)
    
    def DeleteMessage(self, request, context):
        """Delete a message by timestamp for a user"""
        db = load_messages_db()
        username = request.username
        timestamp = request.timestamp
        
        if username in db:
            # Find and remove message with matching timestamp
            original_count = len(db[username])
            db[username] = [msg for msg in db[username] if msg["timestamp"] != timestamp]
            
            if len(db[username]) < original_count:
                save_messages_db(db)
                return messaging_pb2.DeleteMessageResponse(
                    success=True,
                    message="Message deleted successfully"
                )
            else:
                return messaging_pb2.DeleteMessageResponse(
                    success=False,
                    message="Message not found"
                )
        
        return messaging_pb2.DeleteMessageResponse(
            success=False,
            message="User not found"
        )

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    messaging_pb2_grpc.add_MessagingServiceServicer_to_server(MessagingService(), server)
    server.add_insecure_port("127.0.0.1:50057")  # Messaging server runs on 50057
    server.start()
    print("Messaging server running on port 50057...")
    server.wait_for_termination()

if __name__ == "__main__":
    serve()
