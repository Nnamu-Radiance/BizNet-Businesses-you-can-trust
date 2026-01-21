# Admin Dashboard User Guide

## 📱 Dashboard Overview

```
┌─────────────────────────────────────────────────────────────┐
│  👨‍💼 Admin Dashboard        [Back to Dashboard] [Logout]     │
├─────────────────────────────────────────────────────────────┤
│                                                               │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐       │
│  │ Total Users  │  │ Admin Users  │  │ Verified     │       │
│  │      15      │  │       2      │  │     12       │       │
│  └──────────────┘  └──────────────┘  └──────────────┘       │
│                                                               │
│  ╔════════════════════════════════════════════════════════╗ │
│  ║ All Users                                              ║ │
│  ╠════╦═════════════╦════════════════╦════╦══════╦════════╣ │
│  ║ ✓  ║ Username    ║ Email          ║ST  ║Quota ║Created  ║ │
│  ╠════╬═════════════╬════════════════╬════╬══════╬════════╣ │
│  ║    ║ john_doe    ║ john@ex.com    ║👨  ║  2.0 ║2026-01  ║ │
│  ║    ║             ║                ║✅  ║  GB  ║          ║ │
│  ║ [...EDIT][DELETE]                                      ║ │
│  ╠════╬═════════════╬════════════════╬════╬══════╬════════╣ │
│  ║    ║ jane_smith  ║ jane@ex.com    ║✅  ║  1.0 ║2026-01  ║ │
│  ║    ║             ║                ║    ║  GB  ║          ║ │
│  ║ [...EDIT][DELETE]                                      ║ │
│  ╠════╬═════════════╬════════════════╬════╬══════╬════════╣ │
│  ║    ║ bob_jones   ║ bob@ex.com     ║⏳  ║  1.0 ║2026-01  ║ │
│  ║    ║             ║                ║    ║  GB  ║          ║ │
│  ║ [...EDIT][DELETE]                                      ║ │
│  ╚════╩═════════════╩════════════════╩════╩══════╩════════╝ │
│                                                               │
└─────────────────────────────────────────────────────────────┘
```

## 🎯 Key Features

### 1. User Statistics
Shows at the top:
- **Total Users** - Count of all registered users
- **Admin Users** - How many users have admin privileges
- **Verified Users** - Users who verified their email

### 2. User Table

Each row shows:
- **Username** - User's login name
- **Email** - User's email address
- **Status** - Badges indicating:
  - 👨‍💼 ADMIN - User is an administrator
  - ✅ Verified - Email is verified
  - ⏳ Unverified - Email not yet verified
- **Storage Quota** - Allocated storage in GB
- **Created** - Date account was created
- **Actions** - Edit and Delete buttons

### 3. Edit User

Click [EDIT] to open the Edit modal:

```
┌────────────────────────────────────┐
│  Edit User               [×]       │
├────────────────────────────────────┤
│                                     │
│  Email Address                      │
│  ┌─────────────────────────────────┤
│  │ john@example.com                │
│  └─────────────────────────────────┤
│                                     │
│  ☐ Grant Admin Privileges           │
│                                     │
│           [Cancel]  [Save Changes]  │
│                                     │
└────────────────────────────────────┘
```

**You can:**
- Change the user's email address
- Check the box to give them admin privileges
- Uncheck to remove admin privileges

### 4. Update Storage Quota

For quota updates, a modal appears:

```
┌────────────────────────────────────┐
│  Update Storage Quota    [×]       │
├────────────────────────────────────┤
│                                     │
│  Storage Quota (GB)                 │
│  ┌─────────────────────────────────┤
│  │ 2.5                             │
│  └─────────────────────────────────┤
│                                     │
│           [Cancel]  [Update Quota]  │
│                                     │
└────────────────────────────────────┘
```

**You can:**
- Enter any value in GB (1.0, 5.0, 100.0, etc.)
- Assign different quotas to different users
- Values are converted to bytes for storage

### 5. Delete User

Click [DELETE] to remove a user:

```
Are you sure you want to delete user "john_doe"?
This action cannot be undone.

[Cancel]  [Delete]
```

**Behavior:**
- User is removed from Firebase Auth
- User's Firestore document is deleted
- User cannot log in anymore
- **Cannot be undone!**

## 📊 Badge Legend

| Badge | Meaning | Color |
|-------|---------|-------|
| 👨‍💼 ADMIN | User has admin privileges | Yellow |
| ✅ Verified | Email verified | Green |
| ⏳ Unverified | Email not verified yet | Orange |

## 🔐 Admin Permissions

As an admin, you can:
- ✅ View all users and their details
- ✅ Edit any user's email
- ✅ Grant/revoke admin privileges
- ✅ Update storage quotas
- ✅ Delete users

You **cannot:**
- ❌ See user passwords (not stored in plaintext)
- ❌ See file contents or usage
- ❌ Change user creation date
- ❌ Access other users' files

## 🚀 Common Tasks

### Make Someone an Admin
1. Click [EDIT] next to the user
2. Check "Grant Admin Privileges"
3. Click [Save Changes]

### Remove Admin Privileges
1. Click [EDIT] next to admin user
2. Uncheck "Grant Admin Privileges"
3. Click [Save Changes]

### Increase User's Storage
1. Click [EDIT] next to user
2. Update quota (e.g., 5.0 for 5GB)
3. Click [Update Quota]

### Remove a User
1. Click [DELETE] next to user
2. Confirm deletion
3. User is permanently removed

## 🔍 Status Indicators

### Email Verification
- **✅ Verified** - User clicked verification link in email
- **⏳ Unverified** - User hasn't verified email yet

### Admin Status
- **👨‍💼 ADMIN** - User can access admin panel and manage users
- **(no badge)** - Regular user

## 💡 Tips & Tricks

1. **Multiple Admins** - Promote multiple users to admin for redundancy
2. **Storage Tiers** - Different users can have different quotas
3. **User Cleanup** - Delete inactive users to free up resources
4. **Email Updates** - Update emails if users request to change them
5. **Backup Admin** - Always keep at least one admin account

## ⚠️ Important Notes

- **Deleting Admin Users** - You can delete admins, but keep at least one!
- **Your Own Account** - You can edit your own details via Edit modal
- **Storage in GB** - Dashboard shows GB, but system stores bytes
- **Email Changes** - Updates both Firebase Auth and Firestore
- **No Undo** - Deletions are permanent, no recycle bin

## 🔄 Workflow Example

**Scenario: New employee joins, needs 10GB storage**

1. They sign up via Google OAuth
2. You see them in the user table (⏳ Unverified)
3. Click [EDIT]
4. Update their quota to 10.0 GB
5. (Optional) Check "Grant Admin Privileges" if they're IT staff
6. Click [Save Changes]
7. They can now use their 10GB storage
8. Once they verify email, ✅ Verified badge appears

Done! 🎉

## 📞 Support

For issues:
- Check that you're logged in as an admin
- Verify admin status with: `python setup_admin.py --list`
- Check auth service is running on port 50050
- Check Flask is running on port 8080
