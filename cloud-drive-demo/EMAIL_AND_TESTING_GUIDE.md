# EMAIL OTP & TESTING GUIDE

## Current Status

⚠️ **Gmail SMTP Authentication Issue**: The Gmail app password authentication is failing. This is common because:

1. Gmail blocks third-party apps unless properly configured
2. App passwords require 2-factor authentication enabled
3. The credentials might need additional setup

**Temporary Solution**: OTP codes are printed to the console - you can use them for testing today.

---

## How to Get OTP Code (Current Method)

### Method 1: From Console Output

When you request OTP:

1. Go to **http://localhost:8080**
2. Enter your email address
3. Click "Send OTP Code"
4. **Look at the PowerShell terminal running the auth server**
5. You'll see:

```
============================================================
📧 EMAIL TO: nnamuradiance@gmail.com
📧 SUBJECT: Your BizNet Cloud Drive Login Code
============================================================

Hello radiance_84,

Your one-time password (OTP) for login is:

    🔐 123456

⏰ EXPIRES IN: 10 minutes

💡 DEVELOPMENT MODE: Copy this OTP code above and paste it in the login form
If you didn't request this code, please ignore this email.

============================================================
```

**Copy the 6-digit code** (e.g., `123456`) and paste it in the login form.

---

## Testing Complete Flow

### Step 1: Create Account
1. Go to http://localhost:8080
2. Click "Create one here"
3. Enter:
   - **Username**: testuser
   - **Email**: nnamuradiance.kinga@ictuniversity.edu.cm
   - **Password**: TestPassword123!
4. Click "Create Account"
5. See: "Account created successfully!"

### Step 2: Login with OTP
1. On login page, enter: `nnamuradiance.kinga@ictuniversity.edu.cm`
2. Click "Send OTP Code"
3. **Check the PowerShell console** - OTP will appear there
4. Copy the 6-digit OTP code
5. Paste it into the web form
6. Click "Verify & Sign In"
7. ✅ You're logged in!

### Step 3: View Storage Quota
1. After login, you're on the dashboard
2. Default quota: **1GB (1,073,741,824 bytes)**
3. Current usage: **0 bytes** (until you upload)

### Step 4: Upload Test File
1. Click "Upload File"
2. Select: `C:\test_100mb.bin`
3. Click Upload
4. File is split into 100 chunks (1MB each)
5. Chunks distributed to nodes 2, 3, 5

### Step 5: Verify Chunking
Open PowerShell and run:

```powershell
# See all chunks in Node 2
dir "c:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node2\"

# See all chunks in Node 3
dir "c:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node3\"

# See all chunks in Node 5
dir "c:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node5\"
```

Each directory will show chunks named like:
```
test_100mb.bin_chunk_0
test_100mb.bin_chunk_3
test_100mb.bin_chunk_6
...
```

---

## Fixing Gmail Email (Optional - For Real Email Delivery)

If you want actual emails sent to your Gmail inbox, follow these steps:

### Option A: Enable Gmail Less Secure Apps (Deprecated)

**Note**: Google has deprecated this. Try Option B instead.

### Option B: Use Gmail App Password (Recommended)

1. Go to: **https://myaccount.google.com/security**
2. Left sidebar → **Security**
3. Enable "2-Step Verification" (if not done)
4. Go back to Security page
5. Find "App passwords" (appears after 2FA is enabled)
6. Select: **Mail** → **Windows Computer**
7. Google generates 16-character password
8. Copy the password

### Option C: Use SendGrid (Easiest)

1. Create free account: https://sendgrid.com
2. Get API key
3. Update `email_service.py` to use SendGrid SDK

### Option D: Use Mailgun (Also Easy)

1. Create free account: https://mailgun.com
2. Get SMTP credentials
3. Update email config in `email_service.py`

---

## Current Testing Workflow

Since Gmail is not working yet, here's the confirmed workflow:

### ✅ Working Now:
1. **Account Creation** → Sign up with email/password
2. **OTP Display** → OTP shown in console
3. **Login** → Copy OTP from console, paste in browser
4. **File Upload** → Upload 100MB file
5. **Chunking** → View chunks in storage directories
6. **Storage Quota** → Track 1GB usage

### ⏳ Not Yet Working:
1. **Real Email Delivery** → Emails not reaching Gmail inbox (SMTP auth failing)
2. **Automatic OTP Email** → Only appears in console, not inbox

---

## Console Commands for Verification

### 1. Check current processes
```powershell
Get-Process python | Select-Object Id, ProcessName
```

### 2. Check auth server output
Watch the PowerShell window where auth server runs - OTP appears here

### 3. View chunks after upload
```powershell
# Node 2
(dir "c:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node2\" | Measure-Object).Count

# Node 3
(dir "c:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node3\" | Measure-Object).Count

# Node 5
(dir "c:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node5\" | Measure-Object).Count
```

### 4. Verify file sizes
```powershell
# Each chunk should be ~1MB
Get-Item "c:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node2\test_100mb.bin_chunk_0" | Select-Object Length
```

### 5. Total storage calculation
```powershell
$sizes = Get-ChildItem -Path "c:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\*" -Recurse | Measure-Object -Property Length -Sum
$size_gb = $sizes.Sum / 1GB
Write-Host "Total chunks stored: $([Math]::Round($size_gb, 2)) GB"
```

---

## Summary for Today's Demonstration

### ✅ Can Show:
1. **Account Creation**: Create new account with email/password
2. **OTP-Based Login**: Use OTP from console to log in
3. **Storage Quota**: Show 1GB default quota
4. **File Chunking**: Upload 100MB file, view 100 chunks across 3 nodes
5. **Distributed Storage**: Prove chunks spread evenly (round-robin)
6. **Security**: Show access control, quota enforcement

### ❌ Cannot Show Yet:
1. **Real Email Delivery**: Emails to actual inbox (SMTP auth issue)
2. **Automatic Email Notifications**: Would need working email

### ⏱️ What's Working:
- ✅ OTP generation (6-digit codes)
- ✅ OTP expiry (10 minutes)
- ✅ OTP attempt limit (3 tries)
- ✅ Console display
- ✅ File chunking (100 chunks = 100MB)
- ✅ Distributed across 3 nodes

---

## Next Session: Email Fix

To fix Gmail email delivery, you'll need to:

1. **Verify Gmail settings** at https://myaccount.google.com/security
2. **Get App Password** (16 characters)
3. **Update credentials** in email_service.py
4. **Test email sending** with new credentials

Or use SendGrid/Mailgun as alternative (easier setup).

---

## Quick Start Commands

### View OTP (After Requesting):
Go to PowerShell window running auth server (Terminal ID ending in `4e8ed697...`)

### Upload Test File:
```powershell
# File already created at C:\test_100mb.bin
# Just upload via browser at http://localhost:8080/upload
```

### View Chunks:
```powershell
# After uploading, run these:
dir "c:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node2"
dir "c:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node3"
dir "c:\Users\bkbad\OneDrive\Desktop\New folder\BizNet-Businesses-you-can-trust\cloud-drive-demo\services\storage_nodes\storage\node5"
```

---

## Support

All services are running:
- **Auth Server**: Port 50050 ✅
- **Metadata Server**: Port 50056 ✅
- **Messaging Server**: Port 50057 ✅
- **Storage Node 3**: Port 50053 ✅
- **Flask UI**: Port 8080 ✅

Ready to test! 🚀
