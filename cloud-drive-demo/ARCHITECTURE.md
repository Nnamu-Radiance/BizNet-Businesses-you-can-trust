# Cloud Drive System - Architecture Diagram

## System Overview

```
┌─────────────────────────────────────────────────────────────────────────┐
│                          WEB BROWSER (User Interface)                   │
│                        http://localhost:8080                            │
└─────────────────────────────────┬───────────────────────────────────────┘
                                  │
                                  ▼
┌─────────────────────────────────────────────────────────────────────────┐
│                       FLASK WEB APPLICATION                            │
│                    (ui/app.py - Port 8080)                             │
├─────────────────────────────────────────────────────────────────────────┤
│  Routes:                                                                │
│  ├─ POST /signup, /login, /logout                                      │
│  ├─ POST /upload                                                       │
│  ├─ GET  /dashboard, /list, /download/<filename>                      │
│  ├─ POST /send-message, /share-file                                    │
│  ├─ GET  /messages, /shared-with-me, /api/unread-count                │
│  └─ GET  /download-shared/<filename>                                   │
│                                                                         │
│  Databases:                                                             │
│  ├─ files_db.json ........... File tracking                            │
│  ├─ messages_db.json ........ Received messages                        │
│  └─ shared_files_db.json .... Shared file inventory                    │
└─────────────┬─────────────────────────────┬──────────────────┬─────────┘
              │                             │                  │
        gRPC  │                      gRPC   │                  │ gRPC
              │                             │                  │
    ┌─────────▼──────┐        ┌────────────▼────────┐  ┌──────▼────────┐
    │   AUTH SERVER   │        │  STORAGE NODE 3      │  │ MESSAGING SVC │
    │  Port 50050     │        │   Port 50053        │  │ Port 50057    │
    └─────────────────┘        └─────────────────────┘  └───────────────┘
    │                          │                      │
    │                          │                      │
    ├─ SignUp                  ├─ UploadFile         ├─ SendMessage
    ├─ Login                   ├─ DownloadFile       ├─ GetMessages
    ├─ GetStorageUsage         └─ GetNodeSpace       ├─ ShareFile
    │                                                └─ GetSharedFiles
    │
    ▼
    db.sqlite3
    (User credentials)

    
                            ┌──────────────────────────────┐
                            │  STORAGE NODES (Optional)    │
                            ├──────────────────────────────┤
                            │ Node 1: Port 50052           │
                            │ Node 4: Port 50055           │
                            │ Node 5: Port 50056           │
                            └──────────────────────────────┘
```

## Data Flow Diagrams

### 1. User Registration Flow

```
User Browser                    Flask App                Auth Server
    │                               │                        │
    ├─ GET /signup ─────────────────► signup.html
    │                               │
    ├─ POST form data ──────────────► verify form data
    │                               │
    │                               ├─ gRPC: SignUp() ────────► Store to SQLite
    │                               │◄────── Response ────────┤
    │◄───────────── redirect ───────┤
    │ (to login page)               │
```

### 2. File Upload Flow

```
User Browser                    Flask App                Storage Node
    │                               │                        │
    ├─ POST file ──────────────────► Receive file data
    │                               │
    │                               ├─ gRPC: UploadFile() ───► Store to disk
    │                               │                         (storage/node3/)
    │                               │◄───── Response ────────┤
    │                               │
    │                               ├─ Add to files_db.json
    │                               │
    │◄──── redirect /dashboard ─────┤
```

### 3. Messaging Flow

```
Sender (Alice)              Flask App              Messaging Service
    │                           │                        │
    ├─ Click "Send Message" ───► /send-message (form)
    │                           │
    ├─ Enter bob + message ────► POST /send-message
    │                           │
    │                           ├─ gRPC: SendMessage() ──► Append to
    │                           │                          messages_db.json
    │                           │                          (bob's messages)
    │                           │◄───── Response ────────┤
    │◄──── redirect /messages ──┤
    
    
Recipient (Bob)             Flask App              Messaging Service
    │                           │                        │
    ├─ Visit dashboard ─────────► /dashboard (with badge)
    │                           │
    │                           ├─ AJAX: /api/unread-count
    │                           │◄───── {count: 1} ─────┤ (reads messages_db.json)
    │                           │
    ├─ Click badge ────────────► /messages
    │                           │
    │                           ├─ Load messages_db.json
    │                           │
    │◄──── Show messages ───────┤
```

### 4. File Sharing Flow

```
Alice (Sender)              Flask App              Messaging Service
    │                           │                        │
    ├─ Click "Share File" ──────► /share-file (form)
    │                           │
    ├─ Select file + bob ───────► POST /share-file
    │                           │
    │                           ├─ gRPC: ShareFile() ────► Append to
    │                           │                          shared_files_db.json
    │                           │                          (bob's shares)
    │                           │◄───── Response ────────┤
    │◄──── Success message ─────┤


Bob (Recipient)             Flask App              Messaging Service
    │                           │                        │
    ├─ Click "Shared with Me" ──► /shared-with-me
    │                           │
    │                           ├─ Load shared_files_db.json
    │                           │
    │◄──── Show shared files ───┤
    │                           │
    ├─ Click "Download" ───────► /download-shared/file.txt
    │                           │
    │                           ├─ gRPC: DownloadFile() ─► Retrieve from
    │                           │                          storage/node3/
    │                           │◄───── File data ──────┤
    │◄──── Download file ───────┤
```

## Component Dependencies

```
┌─ Flask Web App (ui/app.py)
│  ├─ imports generated/auth_pb2_grpc.py
│  ├─ imports generated/storage_pb2_grpc.py
│  ├─ imports generated/messaging_pb2_grpc.py
│  └─ depends on:
│     ├─ Auth Server (gRPC)
│     ├─ Storage Node (gRPC)
│     ├─ Messaging Service (gRPC)
│     └─ Templates (Jinja2 rendering)
│
├─ Auth Server (services/auth/server.py)
│  ├─ imports generated/auth_pb2_grpc.py
│  └─ depends on:
│     └─ SQLite database (db.sqlite3)
│
├─ Storage Nodes (services/storage_nodes/node.py)
│  ├─ imports generated/storage_pb2_grpc.py
│  └─ depends on:
│     ├─ YAML config files (node1.yaml, node3.yaml, etc.)
│     └─ Local filesystem (storage/node*//)
│
└─ Messaging Service (services/messaging/server.py)
   ├─ imports generated/messaging_pb2_grpc.py
   └─ depends on:
      ├─ messages_db.json
      └─ shared_files_db.json
```

## Proto File Relationships

```
messaging.proto
    │
    ├─ service MessagingService
    │  ├─ rpc SendMessage
    │  ├─ rpc GetMessages
    │  ├─ rpc ShareFile
    │  └─ rpc GetSharedFiles
    │
    ├─ message SendMessageRequest
    ├─ message SendMessageResponse
    ├─ message GetMessagesRequest
    ├─ message Message
    ├─ message GetMessagesResponse
    ├─ message ShareFileRequest
    ├─ message ShareFileResponse
    ├─ message GetSharedFilesRequest
    ├─ message SharedFile
    └─ message GetSharedFilesResponse
    
    ▼
    
    Generated Files:
    ├─ messaging_pb2.py
    │  └─ Contains message classes
    │     (SendMessageRequest, Message, etc.)
    │
    └─ messaging_pb2_grpc.py
       ├─ MessagingServiceServicer (for server)
       ├─ MessagingServiceStub (for client)
       └─ add_MessagingServiceServicer_to_server
```

## Database Schema Visualization

### SQLite (auth/db.sqlite3)
```
users table:
┌────────────────┬──────────────┐
│ username       │ password     │
├────────────────┼──────────────┤
│ alice          │ pass123      │
│ bob            │ secret456    │
└────────────────┴──────────────┘
```

### JSON: files_db.json
```
{
  "alice": ["vacation.jpg", "resume.pdf"],
  "bob": ["presentation.pptx", "budget.xlsx"]
}
```

### JSON: messages_db.json
```
{
  "alice": [
    {
      "from_user": "bob",
      "to_user": "alice",
      "message": "Great vacation!",
      "timestamp": "2024-01-15 14:30:25.123456",
      "read": false
    }
  ],
  "bob": [
    {
      "from_user": "alice",
      "to_user": "bob",
      "message": "Check out my trip!",
      "timestamp": "2024-01-15 14:20:10.654321",
      "read": true
    }
  ]
}
```

### JSON: shared_files_db.json
```
{
  "bob": [
    {
      "from_user": "alice",
      "filename": "vacation.jpg",
      "message": "My vacation photos",
      "timestamp": "2024-01-15 14:35:00.000000",
      "accepted": false
    }
  ]
}
```

## Port Assignment Chart

```
Port    │ Service              │ Status    │ Protocol
────────┼──────────────────────┼───────────┼──────────
8080    │ Flask Web UI         │ ✅ Main   │ HTTP
        │                      │           │
50050   │ Auth Server          │ ✅ Main   │ gRPC
        │                      │           │
50053   │ Storage Node 3       │ ✅ Main   │ gRPC
        │ (default for upload) │           │
        │                      │           │
50057   │ Messaging Service    │ 🔄 Opt    │ gRPC
        │                      │           │
50052   │ Storage Node 1       │ 🔄 Opt    │ gRPC
50055   │ Storage Node 4       │ 🔄 Opt    │ gRPC
50056   │ Storage Node 5       │ 🔄 Opt    │ gRPC

Legend: ✅ Required | 🔄 Optional
```

## Navigation Flow in UI

```
Login Page
    │
    ├─► Sign Up
    │
    └─► Login ──────┐
                    │
                    ▼
              Dashboard
              │     │     │     │     │
              ▼     ▼     ▼     ▼     ▼
            My   Send   Share Shared Logout
           Files Message  File  with Me
            │                   │
            ▼                   ▼
          List      (redirects to ┌──────────────────┐
          Files)   same dashboard │ All pages have   │
                                  │ Back to Dashboard│
                                  │ link at bottom   │
                                  └──────────────────┘
```

## Service Communication Matrix

```
                    │ Auth   │ Storage│ Message│
                    │ Server │ Nodes  │ Service│
────────────────────┼────────┼────────┼────────┤
Flask Web App       │ ✓ Yes  │ ✓ Yes  │ ✓ Yes  │
Auth Server         │   —    │   ✗    │   ✗    │
Storage Nodes       │   ✗    │   —    │   ✗    │
Messaging Service   │   ✗    │   ✗    │   —    │

Legend: ✓ Communicates via gRPC
        ✗ No communication
        — Itself
```

## Request/Response Cycle Example

### Sending a Message (Complete Flow)

```
1. User in browser types message
   │
   ├─ POST /send-message
   │   └─ Sends: {"recipient": "bob", "message": "Hello!"}
   │
   ▼
2. Flask app receives request
   │
   ├─ Validate form data
   │
   ├─ Create gRPC channel to 127.0.0.1:50057
   │
   ├─ Create SendMessageRequest proto
   │   └─ from_user: "alice"
   │   └─ to_user: "bob"
   │   └─ message: "Hello!"
   │   └─ timestamp: 1705343425.123456
   │
   ▼
3. Messaging Service receives gRPC call
   │
   ├─ Read messages_db.json
   │   └─ Parse JSON to dict
   │
   ├─ Create new message entry
   │   └─ message_entry = {from_user, to_user, message, timestamp}
   │
   ├─ Append to db["bob"]
   │
   ├─ Write back to messages_db.json
   │
   ├─ Return SendMessageResponse
   │   └─ success: True
   │   └─ message: "Message sent to bob"
   │
   ▼
4. Flask app receives response
   │
   ├─ Check response.success
   │
   ├─ Redirect to /messages
   │
   ▼
5. User sees success
   │
   ├─ Dashboard with "Shared with Me" link
   │
   ▼
6. Bob logs in later
   │
   ├─ Dashboard shows unread count badge (1)
   │
   ├─ Click "Messages"
   │
   ├─ Flask calls /messages
   │   │
   │   ├─ Load messages_db.json
   │   │
   │   ├─ Get db["bob"] entries
   │   │
   │   ├─ Mark all as read = True
   │   │
   │   ├─ Write back to messages_db.json
   │   │
   │   ▼
   │   ├─ Render messages.html
   │       └─ Shows message from alice
   │
   └─ Bob can now reply or download file if shared
```

## Storage File Structure

```
cloud-drive-demo/
├── services/storage_nodes/storage/
│   ├── node1/
│   │   ├── file1.txt
│   │   ├── image.jpg
│   │   └── document.pdf
│   │
│   ├── node3/
│   │   ├── vacation.jpg
│   │   ├── resume.pdf
│   │   └── presentation.pptx
│   │
│   ├── node4/
│   │   └── budget.xlsx
│   │
│   └── node5/
│       └── report.docx

Maximum file size: Limited by available disk space
                   (no chunking in demo version)
```

---

This visualization shows how all components interact to create a distributed cloud drive system with messaging and file sharing capabilities.
