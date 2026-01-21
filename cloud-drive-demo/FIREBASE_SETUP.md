# Firebase Setup Guide

## Prerequisites
1. Create a Firebase project at https://console.firebase.google.com/
2. Enable Firebase Authentication with Email/Password and Google providers
3. Enable Firestore Database

## Setup Steps

### 1. Download Service Account Key
1. Go to Firebase Console → Project Settings → Service Accounts
2. Click "Generate New Private Key"
3. Save the JSON file as `services/auth/firebase-key.json`

### 2. Enable Authentication Methods
1. Go to Firebase Console → Authentication → Sign-in method
2. Enable **Email/Password** authentication
3. Enable **Google** authentication (for OAuth)

### 3. Configure Email Templates
1. Go to Firebase Console → Authentication → Templates
2. Customize the "Email address verification" template
3. Set your app's domain (e.g., http://127.0.0.1:8080)

### 4. Firestore Security Rules
Go to Firestore → Rules and add:
```
rules_version = '2';
service cloud.firestore {
  match /databases/{database}/documents {
    match /users/{userId} {
      allow read, write: if request.auth != null && request.auth.uid == userId;
      allow read: if request.auth != null;
    }
  }
}
```

### 5. Environment Variables (Optional)
Instead of using firebase-key.json, you can set:
```bash
export GOOGLE_APPLICATION_CREDENTIALS="/path/to/firebase-key.json"
```

## Firebase Features Used

### Firebase Authentication
- **Email/Password**: Automatic password hashing and security
- **Email Verification**: Built-in email verification with customizable templates
- **Google OAuth**: One-click Google sign-in
- **User Management**: View and manage users in Firebase Console

### Firestore Database
- **users collection**: Stores username, email, storage_quota, email_verified
- **Real-time sync**: Optional - can sync user data in real-time
- **Scalable**: Handles millions of users automatically

## Benefits Over SQLite

✅ **Automatic Email Sending**: Firebase sends verification emails automatically  
✅ **No SMTP Configuration**: No need to configure email servers  
✅ **Secure Password Storage**: Industry-standard password hashing  
✅ **Built-in OAuth**: Google, Facebook, Twitter, GitHub authentication  
✅ **Real-time Updates**: Firestore provides real-time data sync  
✅ **Scalability**: Cloud-hosted, auto-scales with traffic  
✅ **Admin Console**: Manage users via web interface  
✅ **Security Rules**: Fine-grained access control  

## Testing Without Real Firebase

For local development, you can use Firebase Emulators:
```bash
npm install -g firebase-tools
firebase login
firebase init emulators
firebase emulators:start
```

Then set environment variable:
```bash
export FIRESTORE_EMULATOR_HOST="localhost:8080"
export FIREBASE_AUTH_EMULATOR_HOST="localhost:9099"
```

## Current Implementation Status

✅ Firebase Admin SDK installed  
✅ Auth service updated to use Firebase Auth  
✅ User signup with automatic email verification  
✅ Email verification check via Firebase  
✅ Google OAuth integration with Firebase  
✅ User data stored in Firestore  
✅ Security: Generic error messages (no email enumeration)  

## Next Steps

1. Place `firebase-key.json` in `services/auth/`
2. Restart auth service: `python services/auth/server.py`
3. Test signup - Firebase will send verification email automatically
4. Users click link in email to verify
5. Login only works after email verification
