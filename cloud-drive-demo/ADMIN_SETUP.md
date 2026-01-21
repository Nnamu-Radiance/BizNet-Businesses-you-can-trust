# Admin Dashboard Setup Guide

## Overview
The admin dashboard allows administrators to:
- View all users in the system
- Edit user information (email, admin status)
- Update storage quotas for users
- Delete users from the system

## Getting Started

### 1. Setup Your Admin User

First, create an account via Google Sign-In at http://127.0.0.1:8080/signup

Then, run the admin setup script:

```bash
# List all users
python setup_admin.py --list

# Promote a user to admin
python setup_admin.py <username>
```

Example:
```bash
python setup_admin.py john_doe
```

### 2. Access the Admin Dashboard

1. Log in with your admin account
2. Click "Admin Panel" button on the dashboard
3. View all users and manage them

## Admin Features

### View All Users
The admin dashboard displays:
- **Username** - User's login name
- **Email** - User's email address
- **Status** - Admin badge, verification status
- **Storage Quota** - Allocated storage in GB
- **Created** - Account creation date

### Edit User
- Change user's email address
- Grant/revoke admin privileges
- Click the "Edit" button next to any user

### Update Storage Quota
- Assign custom storage allocations
- Set different quotas for different users
- Quota is stored in bytes (1 GB = 1,073,741,824 bytes)
- Dashboard converts to GB for display

### Delete User
- Permanently remove a user from the system
- Deletes from both Firebase Auth and Firestore
- Click "Delete" and confirm

## API Methods

The following RPC methods are available to admin users:

### IsAdmin(username) → AdminCheckResponse
Check if a user has admin privileges

### ListAllUsers(admin_username) → ListUsersResponse
Get all users (admin-only, requires admin_username)

### UpdateUserQuota(admin_username, target_uid, new_quota_bytes) → UpdateQuotaResponse
Update a user's storage quota

### DeleteUser(admin_username, target_uid) → DeleteUserResponse
Delete a user from the system

### UpdateUserInfo(admin_username, target_uid, new_email, is_admin) → UpdateUserInfoResponse
Edit user information

## Security Notes

- Admin access is checked on every admin operation
- Only users with `is_admin: true` in Firestore can access admin functions
- Admin actions are logged in the auth service console
- User deletion requires confirmation in the UI
- All sensitive operations (quota updates, deletions) require admin_username verification

## Firestore Schema

Users are stored in the `users` collection with this structure:

```json
{
  "uid": "firebase_user_id",
  "username": "john_doe",
  "email": "john@example.com",
  "email_verified": true,
  "is_admin": false,
  "storage_quota": 1073741824,
  "created_at": "2026-01-07T10:30:00Z",
  "oauth_provider": "google",
  "google_id": "google_sub_id"
}
```

## Troubleshooting

**"Admin privileges required" error:**
- Your user account is not marked as admin
- Run `python setup_admin.py <your_username>` to promote yourself

**Users not showing in admin panel:**
- Make sure the auth service is running on port 50050
- Check that Firestore has properly stored user documents
- Run `python setup_admin.py --list` to verify users exist

**Can't delete a user:**
- User might be in use by other systems
- Check the console output of auth service for error details
- Verify you have admin privileges

## Future Enhancements

Possible features to add:
- Storage usage analytics (actual bytes used vs. quota)
- User activity logs
- Bulk user operations
- User role management (different admin levels)
- Storage tier management (tiers with different quotas)
- Audit logging for admin actions
