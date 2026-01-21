# cloud-drive-demo/ui/app.py

import sys
import os
import json
# Add parent directory to path so we can import generated
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from flask import Flask, render_template, request, redirect, session, send_file, jsonify, url_for, make_response
import grpc
import tempfile
import time
from datetime import datetime
from authlib.integrations.flask_client import OAuth
import requests
import secrets

from generated import auth_pb2, auth_pb2_grpc
from generated import storage_pb2, storage_pb2_grpc
from generated import messaging_pb2, messaging_pb2_grpc
import tempfile
from pathlib import Path

# Firebase initialization helper (UI uses Firestore reads for admin checks and username lookups)
def get_firestore_client():
    import firebase_admin
    from firebase_admin import credentials, firestore

    # Reuse service account from auth service if available
    default_key_path = Path(__file__).resolve().parent.parent / "services" / "auth" / "firebase-key.json"
    firebase_key = os.getenv("FIREBASE_CONFIG_FILE", str(default_key_path))

    if not firebase_admin._apps:
        if os.path.exists(firebase_key):
            cred = credentials.Certificate(firebase_key)
            firebase_admin.initialize_app(cred)
        else:
            firebase_admin.initialize_app()

    return firestore.client()

# OAuth state store - use session storage (survives redirects and Flask reloader)
def store_oauth_state(state):
    """Store OAuth state in session"""
    try:
        session["oauth_state"] = state
        session["oauth_state_time"] = time.time()
        print(f"[OAUTH STATE] Stored state in session: {state[:20]}...")
        return True
    except Exception as e:
        print(f"[OAUTH STATE ERROR] Failed to store state: {e}")
        return False

def verify_oauth_state(state):
    """Verify OAuth state from session"""
    try:
        print(f"[OAUTH STATE] Verifying state: {state[:20]}...")
        
        stored_state = session.get("oauth_state")
        stored_time = session.get("oauth_state_time", 0)
        
        if not stored_state:
            print(f"[OAUTH STATE] No state found in session")
            return False
        
        print(f"[OAUTH STATE] Found stored state: {stored_state[:20]}...")
        
        # Check if expired (10 minutes)
        elapsed = time.time() - stored_time
        print(f"[OAUTH STATE] State age: {elapsed:.1f}s")
        
        if elapsed > 600:  # 10 minutes
            print(f"[OAUTH STATE] State expired (>10min)")
            session.pop("oauth_state", None)
            session.pop("oauth_state_time", None)
            return False
        
        # Check if matches
        if stored_state == state:
            print(f"[OAUTH STATE] State valid, clearing from session")
            session.pop("oauth_state", None)
            session.pop("oauth_state_time", None)
            return True
        else:
            print(f"[OAUTH STATE] State mismatch")
            return False
    except Exception as e:
        print(f"[OAUTH STATE ERROR] Verification failed: {e}")
        import traceback
        traceback.print_exc()
        return False

app = Flask(__name__)
app.secret_key = "cloud_drive_secret_key_12345"
app.config['SESSION_COOKIE_SECURE'] = False  # Allow HTTP in dev
app.config['SESSION_COOKIE_HTTPONLY'] = True
app.config['SESSION_COOKIE_SAMESITE'] = 'Lax'
app.config['PERMANENT_SESSION_LIFETIME'] = 3600  # 1 hour

# Initialize OAuth
oauth = OAuth(app)

# Google OAuth configuration - set these environment variables:
# GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET
# Or configure manually below
google = oauth.register(
    name='google',
    client_id=os.getenv('GOOGLE_CLIENT_ID', 'YOUR_GOOGLE_CLIENT_ID'),
    client_secret=os.getenv('GOOGLE_CLIENT_SECRET', 'YOUR_GOOGLE_CLIENT_SECRET'),
    authorize_url='https://accounts.google.com/o/oauth2/v2/auth',
    token_url='https://oauth2.googleapis.com/token',
    userinfo_url='https://openidconnect.googleapis.com/v1/userinfo',
    client_kwargs={'scope': 'openid email profile'}
)

AUTH_ADDRESS = "127.0.0.1:50050"
STORAGE_ADDRESS = "127.0.0.1:50053"  # Node3
MESSAGING_ADDRESS = "127.0.0.1:50057"  # Messaging service

# Storage node addresses for chunked distribution (round-robin)
STORAGE_NODES = [
    "127.0.0.1:50052",  # Node 2
    "127.0.0.1:50053",  # Node 3
    "127.0.0.1:50055"   # Node 5
]
CHUNK_SIZE = 1_048_576  # 1 MB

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

def add_file_to_db(username, filename, size_bytes):
    db = load_files_db()
    if username not in db:
        db[username] = []
    # compute chunk metadata (1MB chunks)
    chunk_size = 1_048_576
    chunk_count = (size_bytes + chunk_size - 1) // chunk_size
    chunk_meta = {
        "size_bytes": chunk_size,
        "count": int(chunk_count),
        "distribution": {"node3": int(chunk_count)}
    }
    # prevent duplicates
    exists = any((isinstance(f, dict) and f.get("name") == filename) or (isinstance(f, str) and f == filename) for f in db[username])
    if not exists:
        db[username].append({
            "name": filename,
            "size_bytes": int(size_bytes),
            "chunks": chunk_meta
        })
    save_files_db(db)

def get_user_files(username):
    db = load_files_db()
    files = db.get(username, [])
    normalized = []
    for f in files:
        if isinstance(f, str):
            normalized.append({"name": f, "size_bytes": 0, "chunks": {"size_bytes": 1_048_576, "count": 0, "distribution": {"node3": 0}}})
        else:
            normalized.append(f)
    return normalized

# ---------------------------
#   AUTH HELPERS
# ---------------------------
def auth_stub():
    channel = grpc.insecure_channel(AUTH_ADDRESS)
    return auth_pb2_grpc.UserServiceStub(channel)


def storage_stub():
    channel = grpc.insecure_channel(STORAGE_ADDRESS)
    return storage_pb2_grpc.StorageServiceStub(channel)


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


@app.route("/auth/google")
def auth_google():
    """Redirect to Google OAuth login"""
    print(f"[GOOGLE OAUTH] /auth/google route called")
    
    # DEBUG: Print what credentials are being used
    client_id = os.getenv('GOOGLE_CLIENT_ID')
    client_secret = os.getenv('GOOGLE_CLIENT_SECRET')
    print(f"[GOOGLE OAUTH] Client ID: {client_id}")
    print(f"[GOOGLE OAUTH] Client Secret: {client_secret[:20]}..." if client_secret else "None")
    
    # Generate and store state in file
    state = secrets.token_urlsafe(32)
    print(f"[GOOGLE OAUTH] Generated state: {state}")
    
    success = store_oauth_state(state)
    print(f"[GOOGLE OAUTH] store_oauth_state returned: {success}")

    redirect_uri = url_for('auth_google_callback', _external=True)
    
    # Build authorization URL
    auth_url = (
        f"https://accounts.google.com/o/oauth2/v2/auth?"
        f"client_id={client_id}"
        f"&redirect_uri={redirect_uri}"
        f"&response_type=code"
        f"&scope=openid%20email%20profile"
        f"&state={state}"
    )
    
    print(f"[GOOGLE OAUTH] State generated and stored: {state[:20]}...")
    print(f"[GOOGLE OAUTH] Redirect URI: {redirect_uri}")
    print(f"[GOOGLE OAUTH] Redirecting to Google...")
    
    # Redirect to Google
    return redirect(auth_url)


@app.route("/auth/google/callback")
def auth_google_callback():
    """Handle Google OAuth callback"""
    try:
        # Verify state from file
        state_from_url = request.args.get('state')
        
        print(f"[GOOGLE CALLBACK] Callback received")
        print(f"[GOOGLE CALLBACK] State from URL: {state_from_url[:20] if state_from_url else 'None'}...")
        
        if not state_from_url:
            print(f"[GOOGLE CALLBACK ERROR] No state parameter in URL")
            return render_template("login.html", msg="No state parameter received from Google")
        
        # Verify state from file
        if not verify_oauth_state(state_from_url):
            print(f"[GOOGLE CALLBACK ERROR] State verification failed")
            return render_template("login.html", msg="OAuth state validation failed. Please try again.")
        
        print(f"[GOOGLE CALLBACK] State validated successfully!")
        
        # Get authorization code
        code = request.args.get('code')
        error = request.args.get('error')
        
        if error:
            print(f"[GOOGLE CALLBACK ERROR] Google returned error: {error}")
            return render_template("login.html", msg=f"Google OAuth error: {error}")
        
        if not code:
            print(f"[GOOGLE CALLBACK ERROR] No authorization code received")
            return render_template("login.html", msg="Failed to get authorization code from Google")
        
        # Exchange code for token
        client_id = os.getenv('GOOGLE_CLIENT_ID')
        client_secret = os.getenv('GOOGLE_CLIENT_SECRET')
        redirect_uri = url_for('auth_google_callback', _external=True)
        
        token_url = 'https://oauth2.googleapis.com/token'
        token_data = {
            'code': code,
            'client_id': client_id,
            'client_secret': client_secret,
            'redirect_uri': redirect_uri,
            'grant_type': 'authorization_code'
        }
        
        print(f"[GOOGLE CALLBACK] Exchanging code for token...")
        print(f"[GOOGLE CALLBACK] Using client_id: {client_id[:20]}...")
        print(f"[GOOGLE CALLBACK] Using redirect_uri: {redirect_uri}")
        token_response = requests.post(token_url, data=token_data)
        
        if token_response.status_code != 200:
            print(f"[GOOGLE CALLBACK ERROR] Token exchange failed: {token_response.text}")
            return render_template("login.html", msg="Failed to exchange code for token")
        
        token_json = token_response.json()
        access_token = token_json.get('access_token')
        
        if not access_token:
            print(f"[GOOGLE CALLBACK ERROR] No access token in response")
            return render_template("login.html", msg="Failed to get access token from Google")
        
        # Get user info
        userinfo_url = 'https://openidconnect.googleapis.com/v1/userinfo'
        headers = {'Authorization': f'Bearer {access_token}'}
        
        print(f"[GOOGLE CALLBACK] Fetching user info...")
        userinfo_response = requests.get(userinfo_url, headers=headers)
        
        if userinfo_response.status_code != 200:
            print(f"[GOOGLE CALLBACK ERROR] Failed to get user info: {userinfo_response.text}")
            return render_template("login.html", msg="Failed to get user info from Google")
        
        user_info = userinfo_response.json()
        print(f"[GOOGLE CALLBACK] Got user info: {user_info.get('email')}")
        
        # Check if user already exists by checking Firestore
        try:
            db = get_firestore_client()
            google_id = user_info.get('sub')
            
            # Query for existing user with this Google ID
            users_ref = db.collection('users')
            query = users_ref.where('google_id', '==', google_id)
            docs = list(query.stream())
            
            if docs:
                # User exists, log them in
                user_doc = docs[0]
                user_data = user_doc.to_dict()
                username = user_data.get('username')
                email = user_data.get('email')
                session["username"] = username
                print(f"[GOOGLE CALLBACK] Existing user logged in: {username}")
                # Check if admin and redirect accordingly
                if email == "nnamuradiance@gmail.com":
                    print(f"[GOOGLE CALLBACK] Admin user detected, redirecting to admin dashboard")
                    return redirect("/admin")
                return redirect("/dashboard")
            else:
                # New user, redirect to username selection
                print(f"[GOOGLE CALLBACK] New user detected, redirecting to username selection")
                session["google_id"] = google_id
                session["google_email"] = user_info.get('email')
                session["google_name"] = user_info.get('name', '')
                return redirect("/choose-username")
        except Exception as e:
            print(f"[GOOGLE CALLBACK ERROR] Firestore query failed: {e}")
            import traceback
            traceback.print_exc()
            return render_template("login.html", msg=f"Error during login: {str(e)}")
            
    except Exception as e:
        print(f"[GOOGLE CALLBACK ERROR] Exception: {e}")
        import traceback
        traceback.print_exc()
        return render_template("login.html", msg=f"OAuth error: {str(e)}")
        return render_template("login.html", msg=f"Google login failed: {str(e)}")


@app.route("/signup", methods=["GET", "POST"])
def signup():
    if request.method == "POST":
        try:
            username = request.form["username"]
            password = request.form["password"]
            email = request.form.get("email", "")

            print(f"[SIGNUP] Attempting signup: username={username}, email={email}")

            stub = auth_stub()
            response = stub.SignUp(auth_pb2.SignUpRequest(
                username=username, password=password, email=email
            ))

            print(f"[SIGNUP] Response: success={response.success}, message={response.message}")
            return render_template("signup.html", msg=response.message, success=response.success)
        except Exception as e:
            error_msg = f"Signup error: {str(e)}"
            print(f"[SIGNUP ERROR] {error_msg}")
            return render_template("signup.html", msg=error_msg, success=False)

    return render_template("signup.html")


@app.route("/choose-username", methods=["GET", "POST"])
def choose_username():
    """Allow new Google users to choose their username"""
    # Check if user has Google session data
    if "google_email" not in session:
        print(f"[CHOOSE USERNAME] No Google session, redirecting to signup")
        return redirect("/signup")
    
    if request.method == "POST":
        try:
            username = request.form.get("username", "").strip()
            
            if not username:
                return render_template("choose_username.html", 
                                     email=session.get("google_email"),
                                     name=session.get("google_name"),
                                     error="Username cannot be empty")
            
            # Check if username is valid (alphanumeric + underscore)
            if not username.replace("_", "").isalnum():
                return render_template("choose_username.html",
                                     email=session.get("google_email"),
                                     name=session.get("google_name"),
                                     error="Username can only contain letters, numbers, and underscores")
            
            print(f"[CHOOSE USERNAME] User selected username: {username}")
            
            # Call auth service to create user with Google credentials
            stub = auth_stub()
            response = stub.GoogleLogin(auth_pb2.GoogleLoginRequest(
                google_id=session.get("google_id"),
                email=session.get("google_email"),
                name=session.get("google_name"),
                username=username  # Pass chosen username
            ))
            
            if response.success:
                # Clear Google session data
                email = session.get("google_email", "")
                session.pop("google_id", None)
                session.pop("google_email", None)
                session.pop("google_name", None)
                
                # Set username and redirect to dashboard or admin
                session["username"] = response.username
                print(f"[CHOOSE USERNAME] User created successfully: {response.username}")
                # Check if admin and redirect accordingly
                if email == "nnamuradiance@gmail.com":
                    print(f"[CHOOSE USERNAME] Admin user detected, redirecting to admin dashboard")
                    return redirect("/admin")
                return redirect("/dashboard")
            else:
                print(f"[CHOOSE USERNAME ERROR] Auth service rejected: {response.message}")
                return render_template("choose_username.html",
                                     email=session.get("google_email"),
                                     name=session.get("google_name"),
                                     error=response.message)
        except Exception as e:
            print(f"[CHOOSE USERNAME ERROR] Exception: {e}")
            import traceback
            traceback.print_exc()
            return render_template("choose_username.html",
                                 email=session.get("google_email"),
                                 name=session.get("google_name"),
                                 error=f"Error: {str(e)}")
    
    # GET request - show username selection form
    return render_template("choose_username.html",
                         email=session.get("google_email"),
                         name=session.get("google_name"),
                         error=None)


@app.route("/login", methods=["GET", "POST"])
def login():
    if request.method == "POST":
        email = request.form.get("email", "")
        otp = request.form.get("otp", "")
        
        print(f"[LOGIN] POST received - email={email}, otp={otp}")
        
        if not email or not otp:
            print(f"[LOGIN] Missing email or otp: email={bool(email)}, otp={bool(otp)}")
            return render_template("login.html", msg="Email and OTP are required")

        stub = auth_stub()
        response = stub.VerifyOTP(auth_pb2.VerifyOTPRequest(
            email=email, otp=otp
        ))

        print(f"[LOGIN] VerifyOTP response - success={response.success}, username={response.username}")

        if response.success:
            session["username"] = response.username
            session.permanent = True
            print(f"[LOGIN] Session set for {response.username}, redirecting to dashboard")
            resp = make_response(redirect("/dashboard"))
            return resp
        else:
            print(f"[LOGIN] OTP verification failed: {response.message}")
            return render_template("login.html", msg=response.message)

    return render_template("login.html")

@app.route("/request-otp", methods=["POST"])
def request_otp():
    """API endpoint to request OTP"""
    try:
        data = request.json
        email = data.get("email", "")
        
        if not email:
            return jsonify({"success": False, "message": "Email is required"})
        
        stub = auth_stub()
        response = stub.RequestOTP(auth_pb2.OTPRequest(email=email))
        
        return jsonify({
            "success": response.success,
            "message": response.message
        })
    except Exception as e:
        print(f"[ERROR] OTP request failed: {e}")
        return jsonify({"success": False, "message": "Failed to send OTP"})

def remove_file_from_db(username, filename):
    db = load_files_db()
    if username in db:
        db[username] = [f for f in db[username] if (isinstance(f, dict) and f.get("name") != filename) and (not isinstance(f, str) or f != filename)]
        save_files_db(db)

# Chunked upload/download helpers
def get_storage_stub(node_address):
    """Get storage stub for a specific node"""
    channel = grpc.insecure_channel(node_address)
    return storage_pb2_grpc.StorageServiceStub(channel)

def upload_file_chunked(username, filename, file_data):
    """Split file into chunks and distribute round-robin across nodes"""
    chunk_distribution = {}  # node_address -> chunk_count
    total_chunks = (len(file_data) + CHUNK_SIZE - 1) // CHUNK_SIZE
    
    for chunk_id in range(total_chunks):
        start = chunk_id * CHUNK_SIZE
        end = min(start + CHUNK_SIZE, len(file_data))
        chunk_data = file_data[start:end]
        
        # Round-robin select node
        node_idx = chunk_id % len(STORAGE_NODES)
        node_address = STORAGE_NODES[node_idx]
        
        try:
            stub = get_storage_stub(node_address)
            response = stub.UploadFile(storage_pb2.FileUploadRequest(
                username=username,
                filename=f"{filename}_chunk_{chunk_id:05d}",
                filesize=len(chunk_data),
                filechunk=chunk_data,
                chunk_id=chunk_id
            ))
            
            if not response.success:
                print(f"[UPLOAD ERROR] Chunk {chunk_id} upload failed to {node_address}: {response.message}")
                return False
            
            # Track distribution
            node_name = f"node{node_idx + 2}"  # node2, node3, node5
            chunk_distribution[node_name] = chunk_distribution.get(node_name, 0) + 1
            print(f"[UPLOAD] Chunk {chunk_id} uploaded to {node_address}")
        except Exception as e:
            print(f"[UPLOAD ERROR] Failed to upload chunk {chunk_id}: {e}")
            return False
    
    # Update DB with accurate chunk distribution
    db = load_files_db()
    if username not in db:
        db[username] = []
    
    db[username].append({
        "name": filename,
        "size_bytes": int(len(file_data)),
        "chunks": {
            "size_bytes": CHUNK_SIZE,
            "count": total_chunks,
            "distribution": chunk_distribution
        }
    })
    save_files_db(db)
    return True

def download_file_chunked(username, filename):
    """Reconstruct file from chunks across multiple nodes"""
    db = load_files_db()
    if username not in db:
        return None
    
    file_meta = next((f for f in db[username] if isinstance(f, dict) and f.get("name") == filename), None)
    if not file_meta:
        return None
    
    total_chunks = file_meta["chunks"]["count"]
    reconstructed = b""
    
    for chunk_id in range(total_chunks):
        # Determine which node has this chunk
        node_idx = chunk_id % len(STORAGE_NODES)
        node_address = STORAGE_NODES[node_idx]
        
        try:
            stub = get_storage_stub(node_address)
            response = stub.DownloadFile(storage_pb2.FileDownloadRequest(
                username=username,
                filename=f"{filename}_chunk_{chunk_id:05d}",
                chunk_id=chunk_id
            ))
            
            if response.success and response.filechunk:
                reconstructed += response.filechunk
                print(f"[DOWNLOAD] Chunk {chunk_id} retrieved from {node_address}")
            else:
                print(f"[DOWNLOAD ERROR] Chunk {chunk_id} not found on {node_address}")
                return None
        except Exception as e:
            print(f"[DOWNLOAD ERROR] Failed to download chunk {chunk_id}: {e}")
            return None
    
    return reconstructed

def delete_file_chunked(username, filename):
    """Delete all chunks of a file from all nodes"""
    db = load_files_db()
    if username not in db:
        return False
    
    file_meta = next((f for f in db[username] if isinstance(f, dict) and f.get("name") == filename), None)
    if not file_meta:
        return False
    
    total_chunks = file_meta["chunks"]["count"]
    
    for chunk_id in range(total_chunks):
        node_idx = chunk_id % len(STORAGE_NODES)
        node_address = STORAGE_NODES[node_idx]
        
        try:
            stub = get_storage_stub(node_address)
            response = stub.DeleteFile(storage_pb2.DeleteFileRequest(
                username=username,
                filename=f"{filename}_chunk_{chunk_id:05d}"
            ))
            print(f"[DELETE] Chunk {chunk_id} deleted from {node_address}: {response.message}")
        except Exception as e:
            print(f"[DELETE ERROR] Failed to delete chunk {chunk_id} from {node_address}: {e}")
    
    # Remove from DB
    remove_file_from_db(username, filename)
    return True



@app.route("/verify", methods=["GET"])
def verify_email():
    username = request.args.get("username", "")
    token = request.args.get("token", "")
    
    if not username or not token:
        return render_template("verify.html", msg="Invalid verification link")
    
    stub = auth_stub()
    response = stub.VerifyEmail(auth_pb2.VerifyEmailRequest(
        username=username, token=token
    ))
    
    return render_template("verify.html", msg=response.message, success=response.success)

@app.route("/dashboard")
def dashboard():
    if "username" not in session:
        return redirect("/login")
    username = session["username"]
    # Compute storage usage
    user_files = get_user_files(username)
    used_bytes = sum(int(f.get("size_bytes", 0)) for f in user_files)
    total_bytes = 1_073_741_824
    used_percent = (used_bytes / total_bytes * 100.0) if total_bytes > 0 else 0.0
    unread_count = get_unread_count(username)
    return render_template("dashboard.html", username=username, unread_count=unread_count, used_bytes=used_bytes, total_bytes=total_bytes, used_percent=used_percent)


@app.route("/upload", methods=["POST"])
def upload():
    if "username" not in session:
        return redirect("/login")

    file = request.files.get("file")
    if not file or file.filename == "":
        return "No file selected.", 400

    username = session["username"]
    filename = file.filename
    data = file.read()
    
    print(f"[UPLOAD ROUTE] Starting upload for {username}: {filename} ({len(data)} bytes)")

    # Upload using chunked round-robin distribution
    if not upload_file_chunked(username, filename, data):
        print(f"[UPLOAD ROUTE] Upload failed for {filename}")
        return "Upload failed", 500
    
    print(f"[UPLOAD ROUTE] Upload successful for {filename}")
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

    username = session["username"]
    
    # Download using chunked reconstruction
    file_data = download_file_chunked(username, filename)
    
    if file_data:
        file_path = tempfile.mktemp()
        with open(file_path, "wb") as f:
            f.write(file_data)
        return send_file(file_path, as_attachment=True, download_name=filename)
    else:
        return "File not found", 404


@app.route("/delete/<filename>", methods=["POST"])
def delete_file(filename):
    if "username" not in session:
        return jsonify({"success": False, "message": "Not logged in"}), 401
    username = session["username"]
    if delete_file_chunked(username, filename):
        return jsonify({"success": True, "message": "File deleted"})
    else:
        return jsonify({"success": False, "message": "File not found or already deleted"}), 404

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


# ---------------------------
#   ADMIN ROUTES
# ---------------------------

def is_admin(username):
    """Check if user is the designated admin (nnamuradiance@gmail.com)"""
    try:
        stub = auth_stub()
        response = stub.IsAdmin(auth_pb2.AdminCheckRequest(username=username))
        return response.is_admin
    except Exception as e:
        print(f"Error checking admin status: {e}")
        return False


def get_user_email(username):
    """Get user's email from auth service"""
    try:
        stub = auth_stub()
        # We'll use a simple check - call IsAdmin which returns user info
        # For now, we need to query Firestore directly via the service
        # But since we don't have a dedicated GetUserInfo RPC, we'll check via IsAdmin
        # which is called by the service and can return email context
        response = stub.IsAdmin(auth_pb2.AdminCheckRequest(username=username))
        # The response doesn't include email, so we need another approach
        # Let's assume we need to extend the service or use Firestore directly
        return None
    except Exception as e:
        print(f"Error getting user email: {e}")
        return None


def is_admin_email(username):
    """Check if user's email matches the admin email"""
    ADMIN_EMAIL = "nnamuradiance@gmail.com"
    try:
        db = get_firestore_client()
        # Lookup by username field (document ID is UID, not username)
        query = db.collection('users').where('username', '==', username).limit(1)
        docs = list(query.stream())

        if docs:
            user_data = docs[0].to_dict()
            user_email = user_data.get('email', '')
            is_match = user_email == ADMIN_EMAIL
            print(f"[ADMIN CHECK] User {username} email: {user_email}, match: {is_match}")
            return is_match
        else:
            print(f"[ADMIN CHECK] User {username} not found in Firestore")
            return False
    except Exception as e:
        print(f"[ADMIN CHECK ERROR] Failed to check admin email: {e}")
        import traceback
        traceback.print_exc()
        return False


@app.route("/admin")
def admin_dashboard():
    """Admin dashboard"""
    if "username" not in session:
        return redirect("/login")
    
    if not is_admin_email(session["username"]):
        return render_template("login.html", msg="Access denied: Only nnamuradiance@gmail.com can access admin panel")
    
    try:
        stub = auth_stub()
        response = stub.ListAllUsers(auth_pb2.ListUsersRequest(
            admin_username=session["username"]
        ))
        
        if not response.success:
            return render_template("admin_dashboard.html", 
                                 users=[],
                                 message=response.message,
                                 success=False,
                                 total_users=0,
                                 admin_count=0,
                                 verified_count=0)
        
        users = []
        admin_count = 0
        verified_count = 0
        
        for user in response.users:
            users.append({
                'uid': user.uid,
                'username': user.username,
                'email': user.email,
                'storage_quota': user.storage_quota,
                'email_verified': user.email_verified,
                'is_admin': user.is_admin,
                'created_at': user.created_at
            })
            
            if user.is_admin:
                admin_count += 1
            if user.email_verified:
                verified_count += 1
        
        return render_template("admin_dashboard.html",
                             users=users,
                             total_users=len(users),
                             admin_count=admin_count,
                             verified_count=verified_count,
                             message="",
                             success=True)
        
    except Exception as e:
        print(f"[ADMIN ERROR] Failed to load admin dashboard: {e}")
        import traceback
        traceback.print_exc()
        return render_template("admin_dashboard.html",
                             users=[],
                             message=f"Error loading users: {str(e)}",
                             success=False,
                             total_users=0,
                             admin_count=0,
                             verified_count=0)


@app.route("/admin/user/<user_id>/delete", methods=["POST"])
def admin_delete_user(user_id):
    """Delete user (admin only)"""
    if "username" not in session:
        return jsonify({"success": False, "message": "Not logged in"}), 401
    
    if not is_admin_email(session["username"]):
        return jsonify({"success": False, "message": "Admin privileges required"}), 403
    
    try:
        stub = auth_stub()
        response = stub.DeleteUser(auth_pb2.DeleteUserRequest(
            admin_username=session["username"],
            target_uid=user_id
        ))
        
        return jsonify({
            "success": response.success,
            "message": response.message
        })
    except Exception as e:
        print(f"[ADMIN ERROR] Delete user failed: {e}")
        return jsonify({
            "success": False,
            "message": f"Error: {str(e)}"
        }), 500


@app.route("/admin/user/edit", methods=["POST"])
def admin_edit_user():
    """Edit user info (admin only)"""
    if "username" not in session:
        return redirect("/login")
    
    if not is_admin_email(session["username"]):
        return redirect("/login")
    
    try:
        user_id = request.form.get("user_id")
        email = request.form.get("email", "")
        is_admin_flag = request.form.get("is_admin") == "true"
        
        stub = auth_stub()
        response = stub.UpdateUserInfo(auth_pb2.UpdateUserInfoRequest(
            admin_username=session["username"],
            target_uid=user_id,
            new_email=email,
            is_admin=is_admin_flag
        ))
        
        message = response.message
        success = response.success
        
    except Exception as e:
        print(f"[ADMIN ERROR] Edit user failed: {e}")
        message = f"Error: {str(e)}"
        success = False
    
    # Redirect back to admin dashboard with message
    return redirect(f"/admin?message={message}&success={success}")


@app.route("/admin/user/<user_id>/quota", methods=["POST"])
def admin_update_quota(user_id):
    """Update user storage quota (admin only)"""
    if "username" not in session:
        return redirect("/login")
    
    if not is_admin_email(session["username"]):
        return redirect("/login")
    
    try:
        quota_gb = float(request.form.get("quota_gb", 1))
        quota_bytes = int(quota_gb * 1_073_741_824)  # Convert GB to bytes
        
        stub = auth_stub()
        response = stub.UpdateUserQuota(auth_pb2.UpdateQuotaRequest(
            admin_username=session["username"],
            target_uid=user_id,
            new_quota_bytes=quota_bytes
        ))
        
        message = response.message
        success = response.success
        
    except Exception as e:
        print(f"[ADMIN ERROR] Update quota failed: {e}")
        message = f"Error: {str(e)}"
        success = False
    
    # Redirect back to admin dashboard
    return redirect(f"/admin?message={message}&success={success}")


if __name__ == "__main__":
    # Explicitly bind to all interfaces on IPv4
    app.run(host="0.0.0.0", port=8080, debug=True, use_reloader=False)
