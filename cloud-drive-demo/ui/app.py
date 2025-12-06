# cloud-drive-demo/ui/app.py

import sys
import os
import json
# Add parent directory to path so we can import generated
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from flask import Flask, render_template, request, redirect, session, send_file, jsonify
import grpc
import tempfile
from datetime import datetime

from generated import auth_pb2, auth_pb2_grpc
from generated import storage_pb2, storage_pb2_grpc
from generated import messaging_pb2, messaging_pb2_grpc

app = Flask(__name__)
app.secret_key = "cloud_drive_secret"

AUTH_ADDRESS = "127.0.0.1:50050"
STORAGE_ADDRESS = "127.0.0.1:50053"  # Node3
MESSAGING_ADDRESS = "127.0.0.1:50057"  # Messaging service

# File tracking database
FILES_DB = os.path.join(os.path.dirname(__file__), "files_db.json")

def load_files_db():
    if os.path.exists(FILES_DB):
        with open(FILES_DB, 'r') as f:
            return json.load(f)
    return {}

def save_files_db(db):
    with open(FILES_DB, 'w') as f:
        json.dump(db, f, indent=2)

def add_file_to_db(username, filename):
    db = load_files_db()
    if username not in db:
        db[username] = []
    if filename not in db[username]:
        db[username].append(filename)
    save_files_db(db)

def get_user_files(username):
    db = load_files_db()
    return db.get(username, [])

# ---------------------------
#   AUTH HELPERS
# ---------------------------
def auth_stub():
    channel = grpc.insecure_channel(AUTH_ADDRESS)
    return auth_pb2_grpc.UserServiceStub(channel)


def storage_stub():
    channel = grpc.insecure_channel(STORAGE_ADDRESS)
    return storage_pb2_grpc.StorageNodeStub(channel)


def messaging_stub():
    channel = grpc.insecure_channel(MESSAGING_ADDRESS)
    return messaging_pb2_grpc.MessagingServiceStub(channel)

# ---------------------------
#   MESSAGING HELPERS
# ---------------------------
MESSAGES_DB = os.path.join(os.path.dirname(__file__), "messages_db.json")

def load_messages_db():
    if os.path.exists(MESSAGES_DB):
        with open(MESSAGES_DB, 'r') as f:
            return json.load(f)
    return {}

def save_messages_db(db):
    with open(MESSAGES_DB, 'w') as f:
        json.dump(db, f, indent=2)

def get_unread_count(username):
    """Get count of unread messages for a user"""
    try:
        stub = messaging_stub()
        response = stub.GetMessages(messaging_pb2.GetMessagesRequest(username=username))
        return len(response.messages)
    except Exception as e:
        print(f"Error getting unread count: {e}")
        return 0


# ---------------------------
#        ROUTES
# ---------------------------

@app.route("/")
def index():
    return redirect("/login")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        stub = auth_stub()
        response = stub.SignUp(auth_pb2.SignUpRequest(
            username=username, password=password
        ))

        return render_template("signup.html", msg=response.message)

    return render_template("signup.html")


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        username = request.form["username"]
        password = request.form["password"]

        stub = auth_stub()
        response = stub.Login(auth_pb2.LoginRequest(
            username=username, password=password
        ))

        if response.success:
            session["username"] = username
            return redirect("/dashboard")
        else:
            return render_template("login.html", msg=response.message)

    return render_template("login.html")


@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return redirect("/login")
    
    username = session["username"]
    unread_count = get_unread_count(username)
    
    return render_template("dashboard.html", username=username, unread_count=unread_count)


@app.route("/upload", methods=["POST"])
def upload():
    if "username" not in session:
        return redirect("/login")

    file = request.files["file"]
    if file.filename == "":
        return "No file selected."

    username = session["username"]
    filename = file.filename
    data = file.read()

    stub = storage_stub()

    # Simple upload - send entire file
    request_msg = storage_pb2.UploadRequest(
        filename=filename,
        filedata=data
    )
    response = stub.UploadFile(request_msg)

    # Track uploaded files in persistent database
    add_file_to_db(username, filename)

    return redirect("/dashboard")


@app.route("/list")
def list_files():
    if "username" not in session:
        return redirect("/login")

    # Get files from persistent database
    username = session["username"]
    files = get_user_files(username)
    return render_template("list_files.html", files=files)


@app.route("/download/<filename>")
def download(filename):
    if "username" not in session:
        return redirect("/login")

    stub = storage_stub()

    request_msg = storage_pb2.DownloadRequest(
        filename=filename
    )

    response = stub.DownloadFile(request_msg)

    if response.filedata:
        file_path = tempfile.mktemp()
        with open(file_path, "wb") as f:
            f.write(response.filedata)
        return send_file(file_path, as_attachment=True, download_name=filename)
    else:
        return "File not found", 404


@app.route("/logout")
def logout():
    session.clear()
    return redirect("/login")


# ---------------------------
#   MESSAGING ROUTES
# ---------------------------

@app.route("/messages")
def messages():
    if "username" not in session:
        return redirect("/login")
    
    username = session["username"]
    
    # Retrieve messages from messaging service via gRPC
    try:
        stub = messaging_stub()
        response = stub.GetMessages(messaging_pb2.GetMessagesRequest(username=username))
        user_messages = []
        for msg in response.messages:
            user_messages.append({
                "from_user": msg.from_user,
                "to_user": msg.to_user,
                "message": msg.message,
                "timestamp": msg.timestamp,
                "direction": msg.direction,  # Use direction from proto
                "read": True
            })
        
        # Sort by timestamp (oldest first)
        user_messages.sort(key=lambda x: x["timestamp"])
        
        print(f"DEBUG: Retrieved {len(user_messages)} messages for user {username}")
        print(f"DEBUG: Messages: {user_messages}")
    except Exception as e:
        print(f"Error retrieving messages: {e}")
        import traceback
        traceback.print_exc()
        user_messages = []
    
    return render_template("messages.html", messages=user_messages, username=username)


@app.route("/send-message", methods=["GET", "POST"])
def send_message():
    if "username" not in session:
        return redirect("/login")
    
    if request.method == "POST":
        recipient = request.form.get("recipient")
        message_text = request.form.get("message")
        
        if not recipient or not message_text:
            return render_template("send_message.html", error="Recipient and message required")
        
        try:
            stub = messaging_stub()
            response = stub.SendMessage(messaging_pb2.SendMessageRequest(
                from_user=session["username"],
                to_user=recipient,
                message=message_text,
                # Proto expects int64; use epoch seconds
                timestamp=int(datetime.now().timestamp())
            ))
            
            if response.success:
                return redirect("/messages?success=Message sent!")
            else:
                return render_template("send_message.html", error=response.message)
        except Exception as e:
            return render_template("send_message.html", error=f"Error: {str(e)}")
    
    return render_template("send_message.html")


@app.route("/share-file", methods=["GET", "POST"])
def share_file():
    if "username" not in session:
        return redirect("/login")
    
    username = session["username"]
    files = get_user_files(username)
    
    if request.method == "POST":
        recipient = request.form.get("recipient")
        filename = request.form.get("filename")
        
        if not recipient or not filename:
            return render_template("share_file.html", files=files, error="Recipient and file required")
        
        try:
            stub = messaging_stub()
            response = stub.ShareFile(messaging_pb2.ShareFileRequest(
                from_user=username,
                to_user=recipient,
                filename=filename,
                # Proto expects int64; use epoch seconds
                timestamp=int(datetime.now().timestamp())
            ))
            
            if response.success:
                return render_template("share_file.html", files=files, success="File shared successfully!")
            else:
                return render_template("share_file.html", files=files, error=response.message)
        except Exception as e:
            return render_template("share_file.html", files=files, error=f"Error: {str(e)}")
    
    return render_template("share_file.html", files=files)


@app.route("/shared-with-me")
def shared_with_me():
    if "username" not in session:
        return redirect("/login")
    
    username = session["username"]
    
    # Retrieve shared files from messaging service via gRPC
    try:
        stub = messaging_stub()
        response = stub.GetSharedFiles(messaging_pb2.GetSharedFilesRequest(username=username))
        shared_files = []
        for share in response.shared_files:
            shared_files.append({
                "from_user": share.from_user,
                "filename": share.filename,
                "message": share.message,
                "timestamp": share.timestamp,
                "accepted": share.accepted
            })
    except Exception as e:
        print(f"Error retrieving shared files: {e}")
        shared_files = []
    
    return render_template("shared_with_me.html", shared_files=shared_files)


@app.route("/download-shared/<filename>")
def download_shared(filename):
    if "username" not in session:
        return redirect("/login")
    
    # Download from storage node
    stub = storage_stub()
    request_msg = storage_pb2.DownloadRequest(filename=filename)
    response = stub.DownloadFile(request_msg)
    
    if response.filedata:
        file_path = tempfile.mktemp()
        with open(file_path, "wb") as f:
            f.write(response.filedata)
        return send_file(file_path, as_attachment=True, download_name=filename)
    else:
        return "File not found", 404


@app.route("/api/unread-count")
def api_unread_count():
    if "username" not in session:
        return jsonify({"count": 0})
    
    count = get_unread_count(session["username"])
    return jsonify({"count": count})


@app.route("/delete-message/<int:timestamp>", methods=["POST"])
def delete_message(timestamp):
    if "username" not in session:
        return jsonify({"success": False, "message": "Not logged in"}), 401
    
    try:
        stub = messaging_stub()
        response = stub.DeleteMessage(messaging_pb2.DeleteMessageRequest(
            username=session["username"],
            timestamp=timestamp
        ))
        return jsonify({"success": response.success, "message": response.message})
    except Exception as e:
        print(f"Error deleting message: {e}")
        return jsonify({"success": False, "message": str(e)}), 500


if __name__ == "__main__":
    # Disable the reloader so the process stays in the foreground when launched via VS Code
    app.run(port=8080, debug=True, use_reloader=False)
