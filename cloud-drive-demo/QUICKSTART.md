# Cloud Drive System - Quick Start Guide

## System Architecture

The cloud drive system consists of 5 main components:

1. **Auth Server** (Port 50050) - User authentication & registration
2. **Storage Nodes** (Ports 50052, 50053, 50055, 50056) - Distributed file storage
3. **Messaging Service** (Port 50057) - Inter-user messaging & file sharing
4. **Web UI** (Port 8080) - Flask web interface
5. **Databases** - SQLite + JSON files for persistence

## Prerequisites

- Python 3.7+
- gRPC and Protocol Buffers (`pip install grpcio grpcio-tools protobuf`)
- Flask (`pip install flask`)
- YAML support (`pip install pyyaml`)

## Installation

```bash
# Install dependencies
pip install grpcio grpcio-tools protobuf flask pyyaml

# Verify proto files are generated (they should be in /generated/)
ls cloud-drive-demo/generated/
```

## Running the System

### Option 1: Individual Terminals (Recommended for Development)

**Terminal 1 - Auth Server**
```bash
cd cloud-drive-demo/services/auth
python server.py
# Output: Auth server listening on port 50050...
```

**Terminal 2 - Storage Node 3**
```bash
cd cloud-drive-demo/services/storage_nodes
python node.py --config configs/node3.yaml
# Output: Storage Node 3 listening on port 50053...
```

**Terminal 3 - Messaging Service**
```bash
cd cloud-drive-demo/services/messaging
python server.py
# Output: Messaging server running on port 50057...
```

**Terminal 4 - Web UI**
```bash
cd cloud-drive-demo/ui
python app.py
# Output: WARNING in app.run_simple
#        * Running on http://127.0.0.1:8080
```

Then open browser to: **http://localhost:8080**

### Option 2: Using Bash Script (Linux/Mac)

```bash
cd cloud-drive-demo/scripts

# Make scripts executable
chmod +x start_all.sh stop_all.sh

# Start all services
./start_all.sh

# Stop all services
./stop_all.sh
```

### Option 3: Optional - Multiple Storage Nodes

Start multiple storage nodes for distributed storage:

```bash
# Terminal 2a - Node 1
cd cloud-drive-demo/services/storage_nodes
python node.py --config configs/node1.yaml

# Terminal 2b - Node 4  
python node.py --config configs/node4.yaml

# Terminal 2c - Node 5
python node.py --config configs/node5.yaml
```

## Default Ports

| Service | Port | Status |
|---------|------|--------|
| Auth Server | 50050 | ✅ Required |
| Storage Node 1 | 50052 | Optional |
| Storage Node 3 | 50053 | ✅ Required (Default) |
| Storage Node 4 | 50055 | Optional |
| Storage Node 5 | 50056 | Optional |
| Messaging Service | 50057 | Optional (for messaging) |
| Web UI | 8080 | ✅ Required |

## Using the Web UI

### 1. Sign Up
- Go to http://localhost:8080
- Click "Sign up"
- Enter username and password
- Click "Sign Up"

### 2. Upload Files
- After login, you're on the Dashboard
- Select a file from your computer
- Click "Upload"
- File is now stored on the storage node

### 3. Download Files
- Click "My Files"
- Click the download button next to any file
- File downloads to your computer

### 4. Send Messages (Requires Messaging Service)
- Click "Send Message"
- Enter recipient's username
- Type your message
- Click "Send Message"

### 5. Share Files (Requires Messaging Service)
- Click "Share File"
- Select a file you've uploaded
- Enter recipient's username
- Click "Share File"

### 6. View Shared Files
- Click "Shared with Me"
- See all files shared by other users
- Click "Download" to download any shared file

### 7. Message Notifications
- Dashboard shows unread message count badge
- Count updates every 5 seconds
- Click "Messages" to view and read all messages

## Data Persistence

### User Data (SQLite)
```
cloud-drive-demo/services/auth/db.sqlite3
```

### File Tracking (JSON)
```
cloud-drive-demo/ui/files_db.json
```

### Messages (JSON)
```
cloud-drive-demo/ui/messages_db.json
```

### Shared Files (JSON)
```
cloud-drive-demo/ui/shared_files_db.json
```

### Stored Files
```
cloud-drive-demo/services/storage_nodes/storage/node3/
cloud-drive-demo/services/storage_nodes/storage/node1/  # If running
cloud-drive-demo/services/storage_nodes/storage/node4/  # If running
cloud-drive-demo/services/storage_nodes/storage/node5/  # If running
```

## Troubleshooting

### "Address already in use" Error
Port is already bound. Check for:
- Running services on the same port
- Previous process still holding port
- Try: `lsof -i :PORT_NUMBER` (Mac/Linux) or `netstat -ano | findstr :PORT_NUMBER` (Windows)

### "ModuleNotFoundError: No module named 'generated'"
Make sure you're running from the correct directory:
```bash
# ✅ Correct
cd cloud-drive-demo/services/auth
python server.py

# ❌ Wrong
cd cloud-drive-demo
python services/auth/server.py
```

### Messages not working
1. Verify messaging service is running on port 50057
2. Check Flask app config: `MESSAGING_ADDRESS = "127.0.0.1:50057"`
3. Ensure messaging proto files exist in `/generated/`

### "File not found" when downloading
File may be stored on a different storage node. Currently configured to use Node 3 (port 50053). Upload and download from same session to ensure it works.

## Example Test Scenario

```bash
# 1. Start services as above

# 2. User Alice's workflow
#    - Sign up as: alice / password123
#    - Upload: vacation.jpg
#    - Send message to bob: "Check out my vacation photos!"
#    - Share: vacation.jpg with bob

# 3. User Bob's workflow  
#    - Sign up as: bob / password456
#    - View Messages - should see Alice's message
#    - View Shared with Me - should see vacation.jpg
#    - Download vacation.jpg
#    - Send reply to alice

# 4. Back to Alice
#    - Messages should show unread count badge
#    - View Messages - see Bob's reply
```

## Performance Notes

- **File Size**: Currently supports files up to a few MB without chunking
- **Users**: Tested with 2-3 concurrent users
- **Messages**: Unlimited message history (all stored in JSON)
- **Storage**: Limited by available disk space for storage nodes

## Security Notes

⚠️ **This is a demo system. NOT for production use.**

- Passwords stored in plaintext (SQLite)
- No encryption for messages
- No authentication tokens
- All gRPC connections are insecure
- No rate limiting or DDoS protection

For production, add:
- Password hashing (bcrypt)
- TLS/SSL encryption
- JWT tokens
- Input validation
- Rate limiting
- HTTPS

## Development Tips

### Restart Services
If you make code changes, restart the corresponding service:
```bash
# Kill previous process (Ctrl+C) then restart
python server.py
```

### View Logs
Check browser console for client-side errors:
- Open: http://localhost:8080
- Press F12 for Developer Tools
- Check Console tab

### Test with curl
```bash
# Create user
curl -X POST http://localhost:8080/signup \
  -d "username=testuser&password=pass123"

# Check unread messages
curl http://localhost:8080/api/unread-count
```

## Getting Help

Check these files for more info:
- `MESSAGING_IMPLEMENTATION.md` - Detailed messaging feature docs
- `cloud-drive-demo/README.md` - General system info
- `cloud-drive-demo/protos/*.proto` - Service definitions
- Python file docstrings - Implementation details

---

**Last Updated**: 2024-01-15
**Version**: 1.0 with Messaging & File Sharing
