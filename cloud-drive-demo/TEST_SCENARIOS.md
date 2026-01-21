# Test Scenarios & Validation Guide

## Test Environment Setup

### Prerequisites
- All services running (Auth, Storage Node 3, Messaging Service, Flask UI)
- Two browser windows or tabs (for multi-user testing)
- Fresh database (optional: delete `.json` files to start clean)

### Quick Start
```bash
# Terminal 1
cd cloud-drive-demo/services/auth
python server.py

# Terminal 2  
cd cloud-drive-demo/services/storage_nodes
python node.py --config configs/node3.yaml

# Terminal 3
cd cloud-drive-demo/services/messaging
python server.py

# Terminal 4
cd cloud-drive-demo/ui
python app.py

# Browser
open http://localhost:8080
```

---

## Test Suite

### ✅ Test 1: User Registration

**Objective**: Verify new users can sign up successfully

**Steps**:
1. Go to http://localhost:8080
2. Click "Sign up"
3. Enter:
   - Username: `testuser1`
   - Password: `password123`
4. Click "Sign Up"
5. Verify redirected to login page

**Expected Result**:
- ✅ Form submits without error
- ✅ Redirected to login page
- ✅ Message displayed: "User created successfully" (or similar)
- ✅ New user entry in `services/auth/db.sqlite3`

**Failure Indicators**:
- ❌ Form shows validation error
- ❌ Stays on signup page
- ❌ 500 error in Flask
- ❌ "Address already in use" error

---

### ✅ Test 2: User Login

**Objective**: Verify users can log in with correct credentials

**Steps**:
1. From signup page, click "Login" or go to `/login`
2. Enter same credentials from Test 1:
   - Username: `testuser1`
   - Password: `password123`
3. Click "Login"

**Expected Result**:
- ✅ Redirected to dashboard
- ✅ Username displayed: "Welcome testuser1"
- ✅ Session created (page shows logged-in state)

**Failure Indicators**:
- ❌ Login error message displayed
- ❌ Stays on login page
- ❌ Username not displayed on dashboard

---

### ✅ Test 3: Invalid Login

**Objective**: Verify system rejects incorrect credentials

**Steps**:
1. Go to login page
2. Enter:
   - Username: `testuser1`
   - Password: `wrongpassword`
3. Click "Login"

**Expected Result**:
- ✅ Stays on login page
- ✅ Error message: "Invalid username or password"
- ✅ No session created

**Failure Indicators**:
- ❌ Redirects to dashboard (wrong password accepted)
- ❌ System error instead of user-friendly message

---

### ✅ Test 4: Session Management

**Objective**: Verify sessions are properly managed

**Steps**:
1. Login as `testuser1`
2. Navigate to `/dashboard` - should show welcome message
3. Open a different tab and go to `/dashboard` without logging in
4. Should be redirected to login

**Expected Result**:
- ✅ First tab maintains session
- ✅ Second tab requires login
- ✅ Logout clears session

**Failure Indicators**:
- ❌ Cannot navigate to protected pages after login
- ❌ Second tab has access without login

---

### ✅ Test 5: File Upload

**Objective**: Verify files can be uploaded to storage node

**Pre-requisite**: User logged in as `testuser1`

**Steps**:
1. On dashboard, click "Upload"
2. Select a file (any type, < 10MB)
3. Click "Upload"

**Expected Result**:
- ✅ File upload completes
- ✅ Redirected to dashboard
- ✅ File appears in `/services/storage_nodes/storage/node3/`
- ✅ File name added to `ui/files_db.json`

**Test Files**:
- Text: `test.txt` (5KB)
- Image: `photo.jpg` (2MB)
- PDF: `document.pdf` (1MB)

**Failure Indicators**:
- ❌ "File not found" error
- ❌ File doesn't appear in storage
- ❌ Timeout during upload
- ❌ 413 Payload Too Large error

---

### ✅ Test 6: View Uploaded Files

**Objective**: Verify user can see their uploaded files

**Pre-requisite**: At least one file uploaded (Test 5 passed)

**Steps**:
1. On dashboard, click "My Files"
2. Should see list of uploaded files

**Expected Result**:
- ✅ File list displays
- ✅ All previously uploaded files visible
- ✅ File icons displayed (📄)
- ✅ Download buttons visible

**Failure Indicators**:
- ❌ Empty list when files exist
- ❌ "No files" message (incorrect)
- ❌ Files from other users visible

---

### ✅ Test 7: File Download

**Objective**: Verify users can download their files

**Pre-requisite**: Uploaded file visible in "My Files" (Test 6 passed)

**Steps**:
1. Go to "My Files"
2. Click download button next to a file
3. File should download to computer

**Expected Result**:
- ✅ File downloads successfully
- ✅ Downloaded file is identical to original
- ✅ Browser shows download notification

**Validation**:
```bash
# Compare file checksums
md5sum original_file.txt
md5sum downloaded_file.txt
# Both should produce same hash
```

**Failure Indicators**:
- ❌ 404 Not Found error
- ❌ Corrupted file after download
- ❌ Downloaded file different size

---

### ✅ Test 8: Logout

**Objective**: Verify logout clears session

**Pre-requisite**: User logged in

**Steps**:
1. On dashboard, click "Logout"
2. Verify redirected to login page
3. Try to access `/dashboard` directly
4. Should redirect to login

**Expected Result**:
- ✅ Redirected to login page
- ✅ Session cleared
- ✅ Protected pages inaccessible

**Failure Indicators**:
- ❌ Session persists after logout
- ❌ Can access protected pages

---

## Messaging Tests (Requires Messaging Service)

### ✅ Test 9: Send Message

**Objective**: Verify messages can be sent between users

**Setup**:
- Browser 1: Logged in as `alice`
- Browser 2: Logged in as `bob` (create account if needed)

**Steps (Browser 1 - Alice)**:
1. Click "Send Message"
2. Enter:
   - Recipient: `bob`
   - Message: `Hello Bob! This is a test message.`
3. Click "Send Message"
4. Should see "Message sent successfully"

**Expected Result**:
- ✅ Message sends without error
- ✅ Confirmation page displayed
- ✅ Message appears in `ui/messages_db.json`

```json
{
  "bob": [
    {
      "from_user": "alice",
      "to_user": "bob",
      "message": "Hello Bob! This is a test message.",
      "timestamp": "...",
      "read": false
    }
  ]
}
```

**Failure Indicators**:
- ❌ "Connection refused" error (Messaging Service not running)
- ❌ Message not appearing in database
- ❌ Timeout error

---

### ✅ Test 10: Receive Message Notification

**Objective**: Verify message badge appears on recipient dashboard

**Pre-requisite**: Message sent from Alice to Bob (Test 9 passed)

**Steps (Browser 2 - Bob)**:
1. Refresh dashboard (or wait for auto-refresh)
2. Look for "Messages" link
3. Should see badge with number "1"

**Expected Result**:
- ✅ Badge appears with count
- ✅ Badge shows correct count
- ✅ Updates every ~5 seconds

**Timing**:
- Delay should be < 6 seconds (5-second polling + network)

**Failure Indicators**:
- ❌ Badge doesn't appear
- ❌ Badge shows wrong count
- ❌ Badge doesn't update
- ❌ JavaScript console errors (F12)

---

### ✅ Test 11: Read Messages

**Objective**: Verify messages can be viewed and marked as read

**Pre-requisite**: Unread message exists (Test 10 passed)

**Steps (Browser 2 - Bob)**:
1. Click "Messages"
2. See message from alice
3. Message should show:
   - Sender: `alice`
   - Content: `Hello Bob! This is a test message.`
   - Timestamp

**Expected Result**:
- ✅ Message displays correctly
- ✅ Sender name shown
- ✅ Message content visible
- ✅ Message marked as read in database

**Database Check**:
```json
{
  "bob": [
    {
      "from_user": "alice",
      "to_user": "bob",
      "message": "Hello Bob! This is a test message.",
      "timestamp": "...",
      "read": true  // ← Changed to true
    }
  ]
}
```

**Failure Indicators**:
- ❌ Message not displaying
- ❌ Sender name missing
- ❌ Message content garbled

---

### ✅ Test 12: Multiple Messages

**Objective**: Verify system handles multiple messages correctly

**Steps (Simulate conversation)**:
1. Alice sends: "Message 1"
2. Wait 2 seconds
3. Alice sends: "Message 2"
4. Wait 2 seconds
5. Alice sends: "Message 3"
6. Switch to Bob's dashboard
7. Badge should show "3"
8. Click Messages
9. All 3 messages should appear in order

**Expected Result**:
- ✅ All messages received
- ✅ Messages in correct order
- ✅ Badge count accurate
- ✅ No duplicates

**Failure Indicators**:
- ❌ Messages missing
- ❌ Wrong order
- ❌ Duplicate messages
- ❌ Count mismatch

---

## File Sharing Tests

### ✅ Test 13: Share File

**Objective**: Verify files can be shared with other users

**Setup**:
- Alice: Logged in, has uploaded file
- Bob: Logged in (different browser)

**Steps (Alice)**:
1. Click "Share File"
2. Select file: (choose an uploaded file)
3. Enter recipient: `bob`
4. Click "Share File"
5. Should see "File shared successfully!"

**Expected Result**:
- ✅ Share form displays available files
- ✅ Share succeeds
- ✅ File added to `ui/shared_files_db.json`

```json
{
  "bob": [
    {
      "from_user": "alice",
      "filename": "vacation.jpg",
      "message": "Here are my vacation photos",
      "timestamp": "...",
      "accepted": false
    }
  ]
}
```

**Failure Indicators**:
- ❌ File list empty
- ❌ Share fails with error
- ❌ File not in database

---

### ✅ Test 14: View Shared Files

**Objective**: Verify recipient sees shared files

**Pre-requisite**: File shared from Alice (Test 13 passed)

**Steps (Bob)**:
1. Click "Shared with Me"
2. Should see shared file:
   - Filename: `vacation.jpg`
   - Shared by: `alice`
   - Timestamp shown

**Expected Result**:
- ✅ Shared files display
- ✅ Sender name shown
- ✅ Download button available
- ✅ Correct file shown

**Failure Indicators**:
- ❌ "No files shared" message (incorrect)
- ❌ Wrong file displayed
- ❌ Empty list

---

### ✅ Test 15: Download Shared File

**Objective**: Verify recipient can download shared files

**Pre-requisite**: Shared files visible (Test 14 passed)

**Steps (Bob)**:
1. Go to "Shared with Me"
2. Click "Download" button
3. File should download

**Expected Result**:
- ✅ File downloads
- ✅ Same content as original
- ✅ Checksums match

**Failure Indicators**:
- ❌ 404 error
- ❌ Corrupted download
- ❌ File size different

---

## Cross-User Data Isolation Tests

### ✅ Test 16: File Privacy

**Objective**: Verify users can't see other users' files

**Setup**:
- Alice: Logged in with 3 files uploaded
- Bob: Different account

**Steps**:
1. Alice logs in, uploads files
2. Check `ui/files_db.json` - should have alice's files
3. Bob logs in, check "My Files"
4. Should be empty (Bob hasn't uploaded)
5. Alice's files should NOT be visible

**Expected Result**:
- ✅ Bob's file list is empty
- ✅ Alice's files not visible to Bob
- ✅ Each user sees only their files

**Failure Indicators**:
- ❌ Bob sees Alice's files
- ❌ Users can access other users' files

---

### ✅ Test 17: Message Privacy

**Objective**: Verify messages only go to intended recipient

**Setup**:
- Alice, Bob, Charlie all logged in
- Alice sends message to Bob

**Steps**:
1. Alice sends: "Secret message to Bob"
2. Charlie checks "Messages" 
3. Should NOT see Alice's message
4. Check `messages_db.json` - message should only be in bob's list

**Expected Result**:
- ✅ Charlie doesn't receive message
- ✅ Message only in bob's inbox
- ✅ No cross-user message leakage

**Failure Indicators**:
- ❌ Charlie sees Bob's messages
- ❌ Message in wrong user's list
- ❌ Broadcast instead of unicast

---

## Persistence Tests

### ✅ Test 18: File Persistence After Logout

**Objective**: Verify uploaded files persist across sessions

**Steps**:
1. Alice logs in
2. Upload file: `important.txt`
3. Verify in "My Files"
4. Click "Logout"
5. Alice logs back in
6. Check "My Files"

**Expected Result**:
- ✅ File still visible after logout/login
- ✅ File still on storage node
- ✅ Can still download it

**Database Check**:
- `files_db.json` persists
- `storage/node3/important.txt` exists

**Failure Indicators**:
- ❌ File list empty after login
- ❌ File deleted from storage
- ❌ "File not found" on download

---

### ✅ Test 19: Message Persistence

**Objective**: Verify messages persist across sessions

**Setup**:
- Alice sends message to Bob

**Steps**:
1. Bob logs in, sees unread message
2. Bob logs out
3. Bob logs back in
4. Check "Messages"

**Expected Result**:
- ✅ Message still visible
- ✅ Message content intact
- ✅ Read status preserved

**Failure Indicators**:
- ❌ Message disappears
- ❌ Message content lost
- ❌ Read status reset

---

### ✅ Test 20: Share Persistence

**Objective**: Verify shared files persist across sessions

**Setup**:
- Alice shares file with Bob

**Steps**:
1. Bob logs in, sees shared file in "Shared with Me"
2. Bob logs out
3. Bob logs back in
4. Check "Shared with Me"

**Expected Result**:
- ✅ Share still visible
- ✅ File still downloadable
- ✅ Share metadata intact

**Failure Indicators**:
- ❌ Share disappears
- ❌ File not downloadable
- ❌ Metadata lost

---

## Performance Tests

### ✅ Test 21: Upload Speed

**Objective**: Verify reasonable upload performance

**Test Files**:
- 100KB text file
- 1MB image file
- 5MB document

**Steps**:
1. Upload each file
2. Measure time from click to redirect

**Expected Result**:
- 100KB: < 2 seconds
- 1MB: < 5 seconds
- 5MB: < 10 seconds

**Performance Metrics**:
```
File Size | Max Time | Target Network
100KB     | 2 sec    | 56k modem minimum
1MB       | 5 sec    | DSL/Cable
5MB       | 10 sec   | Good broadband
```

**Failure Indicators**:
- ❌ Timeout (> 30 seconds)
- ❌ Connection reset
- ❌ Memory exhaustion

---

### ✅ Test 22: Message Delivery Speed

**Objective**: Verify message delivery latency

**Steps**:
1. Record time: Alice clicks "Send Message"
2. Send message to Bob
3. Record time: Bob's badge updates
4. Calculate latency

**Expected Result**:
- Latency: < 6 seconds (5-second poll + network)
- Ideal: < 2 seconds

**Failure Indicators**:
- ❌ > 10 seconds
- ❌ Message never arrives

---

## Error Handling Tests

### ✅ Test 23: Network Errors

**Objective**: Verify graceful error handling

**Steps**:
1. Stop Messaging Service (kill process)
2. Try to send message
3. Should see friendly error

**Expected Result**:
- ✅ Error message displayed
- ✅ No server crash
- ✅ User guided to retry

**Error Message Example**:
```
"Failed to send message. Please check your connection and try again."
```

**Failure Indicators**:
- ❌ 500 server error
- ❌ Cryptic traceback shown
- ❌ Service crashes

---

### ✅ Test 24: Missing Files

**Objective**: Verify handling of deleted files

**Steps**:
1. Upload file
2. Manually delete from `storage/node3/`
3. Try to download
4. Should see "File not found"

**Expected Result**:
- ✅ 404 error (not 500)
- ✅ User-friendly message
- ✅ No server crash

**Failure Indicators**:
- ❌ 500 error
- ❌ Stack trace shown
- ❌ Cryptic message

---

### ✅ Test 25: Invalid Usernames

**Objective**: Verify handling of non-existent users

**Steps**:
1. Try to send message to non-existent user: `fakeuserXYZ`
2. Should handle gracefully

**Expected Result**:
- ✅ Message sent (stores anyway)
- OR ✅ Error: "User not found"
- ✅ No system crash

**Note**: Depends on design - either:
- Permissive: Allow sending to any username (store in DB)
- Strict: Validate username exists first

**Failure Indicators**:
- ❌ 500 error
- ❌ No feedback to user

---

## Browser Compatibility Tests

### ✅ Test 26: Chrome/Chromium

**Test**:
- Open http://localhost:8080 in Chrome
- Run Tests 1-15

**Expected Result**:
- ✅ All tests pass
- ✅ Responsive design works
- ✅ No console errors

---

### ✅ Test 27: Firefox

**Test**:
- Open http://localhost:8080 in Firefox
- Run Tests 1-15

**Expected Result**:
- ✅ All tests pass
- ✅ Responsive design works
- ✅ No console errors

---

### ✅ Test 28: Safari / Edge

**Test**:
- Open http://localhost:8080 in Safari or Edge
- Run Tests 1-15

**Expected Result**:
- ✅ All tests pass
- ✅ Responsive design works
- ✅ No console errors

---

## Test Summary Checklist

```
User Management
  [ ] Test 1:  User Registration
  [ ] Test 2:  User Login
  [ ] Test 3:  Invalid Login
  [ ] Test 4:  Session Management
  [ ] Test 8:  Logout

File Operations
  [ ] Test 5:  File Upload
  [ ] Test 6:  View Uploaded Files
  [ ] Test 7:  File Download
  [ ] Test 18: File Persistence

Messaging
  [ ] Test 9:  Send Message
  [ ] Test 10: Receive Notification
  [ ] Test 11: Read Messages
  [ ] Test 12: Multiple Messages
  [ ] Test 19: Message Persistence

File Sharing
  [ ] Test 13: Share File
  [ ] Test 14: View Shared Files
  [ ] Test 15: Download Shared Files
  [ ] Test 20: Share Persistence

Security & Isolation
  [ ] Test 16: File Privacy
  [ ] Test 17: Message Privacy

Performance
  [ ] Test 21: Upload Speed
  [ ] Test 22: Message Delivery Speed

Error Handling
  [ ] Test 23: Network Errors
  [ ] Test 24: Missing Files
  [ ] Test 25: Invalid Usernames

Browser Compatibility
  [ ] Test 26: Chrome
  [ ] Test 27: Firefox
  [ ] Test 28: Safari/Edge
```

---

## Regression Testing

After making changes, run:

**Critical Path** (15 min):
- Test 1, 2, 5, 6, 7, 9, 11, 13, 14

**Full Suite** (45 min):
- All 28 tests in order

**Smoke Test** (5 min):
- Test 2 (login) + Test 5 (upload) + Test 9 (message)

---

## Test Report Template

```
Date: 2024-01-15
Tester: [Name]
Build: 1.0
Browser: Chrome 120

Test Results:
✅ Test 1-15: PASSED (all basic functionality)
⚠️  Test 16: FAILED (file privacy issue found)
❌ Test 21: FAILED (upload timeout on 5MB)

Issues Found:
1. User A can see User B's files (Security issue)
2. Upload times out for files > 2MB (Performance issue)

Next Steps:
- Review file permission logic in app.py
- Implement chunked upload for large files
```

---

**Happy Testing!** 🧪
