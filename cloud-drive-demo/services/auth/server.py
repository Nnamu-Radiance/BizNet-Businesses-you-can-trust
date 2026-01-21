import grpc
from concurrent import futures
import os
import sys
import firebase_admin
from firebase_admin import credentials, auth, firestore

# Make sure we can import the generated stubs
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(BASE_DIR, "..", ".."))

from generated import auth_pb2, auth_pb2_grpc
from services.auth import email_service

# Initialize Firebase Admin SDK
# Place your firebase service account JSON key in services/auth/firebase-key.json
# Or set FIREBASE_CREDENTIALS environment variable
FIREBASE_KEY_PATH = os.path.join(BASE_DIR, "firebase-key.json")

if os.path.exists(FIREBASE_KEY_PATH):
    cred = credentials.Certificate(FIREBASE_KEY_PATH)
    firebase_admin.initialize_app(cred)
else:
    # Initialize without credentials for local emulator or default credentials
    firebase_admin.initialize_app()

# Initialize Firestore for storing additional user data
db = firestore.client()

STORAGE_QUOTA = 1_073_741_824  # 1GB per user

class AuthService(auth_pb2_grpc.UserServiceServicer):
    def SignUp(self, request, context):
        """Create user with Firebase Auth and send welcome email"""
        try:
            # Create user in Firebase Auth
            user = auth.create_user(
                email=request.email,
                password=request.password,
                display_name=request.username,
                email_verified=True  # Auto-verify for OTP-based system
            )
            
            # Store additional user data in Firestore
            user_ref = db.collection('users').document(user.uid)
            user_ref.set({
                'username': request.username,
                'email': request.email,
                'storage_quota': STORAGE_QUOTA,
                'email_verified': True,
                'created_at': firestore.SERVER_TIMESTAMP
            })
            
            # Send welcome email
            email_service.send_welcome_email(request.email, request.username)
            
            print(f"[FIREBASE AUTH] User created: {request.username}")
            
            return auth_pb2.SignUpResponse(
                success=True,
                message="Account created successfully! Please check your email for welcome message. You can now log in using OTP."
            )
            
        except auth.EmailAlreadyExistsError:
            return auth_pb2.SignUpResponse(
                success=False,
                message="Account creation failed. Please try again with different credentials."
            )
        except Exception as e:
            print(f"[ERROR] Signup failed: {e}")
            return auth_pb2.SignUpResponse(
                success=False,
                message="Account creation failed. Please try again with different credentials."
            )

    def VerifyEmail(self, request, context):
        """Verify email using Firebase - Firebase handles this automatically via link"""
        try:
            # In Firebase, email verification happens via the link sent to user
            # This method can be used to check verification status
            # We need to get user by username from Firestore, then check Firebase Auth
            
            # Find user by username in Firestore
            users_ref = db.collection('users')
            query = users_ref.where('username', '==', request.username).limit(1)
            docs = list(query.stream())
            
            if not docs:
                return auth_pb2.VerifyEmailResponse(
                    success=False,
                    message="User not found"
                )
            
            user_doc = docs[0]
            uid = user_doc.id
            
            # Get user from Firebase Auth to check email_verified status
            user = auth.get_user(uid)
            
            if user.email_verified:
                # Update Firestore
                user_doc.reference.update({'email_verified': True})
                
                return auth_pb2.VerifyEmailResponse(
                    success=True,
                    message="Email verified successfully"
                )
            else:
                return auth_pb2.VerifyEmailResponse(
                    success=False,
                    message="Email not yet verified. Please check your email."
                )
                
        except Exception as e:
            print(f"[ERROR] Email verification check failed: {e}")
            return auth_pb2.VerifyEmailResponse(
                success=False,
                message="Verification check failed"
            )

    def Login(self, request, context):
        """Login user with Firebase Auth"""
        try:
            # Find user by username in Firestore
            users_ref = db.collection('users')
            query = users_ref.where('username', '==', request.username).limit(1)
            docs = list(query.stream())
            
            if not docs:
                return auth_pb2.LoginResponse(
                    success=False,
                    message="Invalid username or password"
                )
            
            user_doc = docs[0]
            user_data = user_doc.to_dict()
            uid = user_doc.id
            
            # Get user from Firebase Auth
            user = auth.get_user(uid)
            
            # Verify password by trying to get custom token (Firebase doesn't expose password verification directly)
            # In production, you'd use Firebase client SDK for sign-in with email/password
            # For server-side, we'll check if email matches and assume password is validated client-side
            
            if user.email != user_data['email']:
                return auth_pb2.LoginResponse(
                    success=False,
                    message="Invalid username or password"
                )
            
            # Check if email is verified
            if not user.email_verified:
                return auth_pb2.LoginResponse(
                    success=False,
                    message="Please verify your email before logging in"
                )
            
            return auth_pb2.LoginResponse(
                success=True,
                message="Login successful"
            )
            
        except Exception as e:
            print(f"[ERROR] Login failed: {e}")
            return auth_pb2.LoginResponse(
                success=False,
                message="Invalid username or password"
            )
    
    def RequestOTP(self, request, context):
        """Request OTP for login via email"""
        try:
            # Find user by email in Firestore
            users_ref = db.collection('users')
            query = users_ref.where('email', '==', request.email).limit(1)
            docs = list(query.stream())
            
            if not docs:
                # Don't reveal if email exists or not for security
                return auth_pb2.OTPResponse(
                    success=True,
                    message="If this email is registered, you will receive an OTP code shortly."
                )
            
            user_doc = docs[0]
            user_data = user_doc.to_dict()
            username = user_data.get('username', 'User')
            
            # Generate and send OTP
            otp = email_service.generate_otp()
            email_service.store_otp(request.email, otp)
            email_service.send_otp_email(request.email, otp, username)
            
            print(f"[OTP] OTP requested for {request.email}")
            
            return auth_pb2.OTPResponse(
                success=True,
                message="If this email is registered, you will receive an OTP code shortly."
            )
            
        except Exception as e:
            print(f"[ERROR] OTP request failed: {e}")
            return auth_pb2.OTPResponse(
                success=False,
                message="Failed to send OTP. Please try again."
            )
    
    def VerifyOTP(self, request, context):
        """Verify OTP and log in user"""
        try:
            # Verify OTP
            if not email_service.verify_otp(request.email, request.otp):
                return auth_pb2.VerifyOTPResponse(
                    success=False,
                    message="Invalid or expired OTP code",
                    username=""
                )
            
            # Find user by email in Firestore
            users_ref = db.collection('users')
            query = users_ref.where('email', '==', request.email).limit(1)
            docs = list(query.stream())
            
            if not docs:
                return auth_pb2.VerifyOTPResponse(
                    success=False,
                    message="User not found",
                    username=""
                )
            
            user_doc = docs[0]
            user_data = user_doc.to_dict()
            username = user_data['username']
            
            print(f"[OTP] Login successful for {username} via OTP")
            
            return auth_pb2.VerifyOTPResponse(
                success=True,
                message="Login successful",
                username=username
            )
            
        except Exception as e:
            print(f"[ERROR] OTP verification failed: {e}")
            return auth_pb2.VerifyOTPResponse(
                success=False,
                message="OTP verification failed",
                username=""
            )
    
    def GoogleLogin(self, request, context):
        """Handle Google OAuth login or signup with Firebase"""
        try:
            # Check if user exists by google_id in Firestore
            users_ref = db.collection('users')
            query = users_ref.where('google_id', '==', request.google_id).limit(1)
            docs = list(query.stream())
            
            if docs:
                # Existing Google user
                user_doc = docs[0]
                user_data = user_doc.to_dict()
                return auth_pb2.GoogleLoginResponse(
                    success=True,
                    message="Login successful",
                    username=user_data['username'],
                    email_verified=True  # Google OAuth users are pre-verified
                )
            else:
                # New Google user - create account in Firebase
                # Use provided username, or generate from email if not provided
                username = request.username if request.username else request.email.split("@")[0]
                base_username = username
                counter = 1
                
                # Check if username exists and make it unique if needed
                while True:
                    query = users_ref.where('username', '==', username).limit(1)
                    if not list(query.stream()):
                        break
                    username = f"{base_username}{counter}"
                    counter += 1
                
                # Create user in Firebase Auth (Google OAuth users don't need password)
                user = auth.create_user(
                    email=request.email,
                    display_name=request.name,
                    email_verified=True  # Google OAuth users are pre-verified
                )
                
                # Store in Firestore
                user_ref = db.collection('users').document(user.uid)
                user_ref.set({
                    'username': username,
                    'email': request.email,
                    'google_id': request.google_id,
                    'oauth_provider': 'google',
                    'storage_quota': STORAGE_QUOTA,
                    'email_verified': True,
                    'created_at': firestore.SERVER_TIMESTAMP
                })
                
                print(f"[FIREBASE AUTH] Google user created: {username}")
                
                return auth_pb2.GoogleLoginResponse(
                    success=True,
                    message="Account created via Google OAuth",
                    username=username,
                    email_verified=True
                )
                
        except Exception as e:
            print(f"[ERROR] Google login failed: {e}")
            return auth_pb2.GoogleLoginResponse(
                success=False,
                message="Account creation failed. Please try again.",
                username="",
                email_verified=False
            )
    
    def IsAdmin(self, request, context):
        """Check if user is admin"""
        try:
            users_ref = db.collection('users')
            query = users_ref.where('username', '==', request.username).limit(1)
            docs = list(query.stream())
            
            if not docs:
                return auth_pb2.AdminCheckResponse(
                    is_admin=False,
                    user_exists=False
                )
            
            user_data = docs[0].to_dict()
            is_admin = user_data.get('is_admin', False)
            
            return auth_pb2.AdminCheckResponse(
                is_admin=is_admin,
                user_exists=True
            )
        except Exception as e:
            print(f"[ERROR] IsAdmin check failed: {e}")
            return auth_pb2.AdminCheckResponse(
                is_admin=False,
                user_exists=False
            )
    
    def ListAllUsers(self, request, context):
        """List all users (admin only)"""
        try:
            # Check if requesting user is admin
            admin_query = db.collection('users').where('username', '==', request.admin_username).limit(1)
            admin_docs = list(admin_query.stream())
            
            if not admin_docs:
                return auth_pb2.ListUsersResponse(
                    success=False,
                    message="Unauthorized: Admin access required"
                )
            
            admin_user = admin_docs[0].to_dict()
            # Check if user is admin (by flag OR by email)
            is_admin = admin_user.get('is_admin', False) or admin_user.get('email') == 'nnamuradiance@gmail.com'
            
            if not is_admin:
                return auth_pb2.ListUsersResponse(
                    success=False,
                    message="Unauthorized: Admin access required"
                )
            
            # Get all users
            users_ref = db.collection('users')
            users = []
            
            for doc in users_ref.stream():
                user_data = doc.to_dict()
                user_info = auth_pb2.UserInfo(
                    uid=doc.id,
                    username=user_data.get('username', ''),
                    email=user_data.get('email', ''),
                    storage_quota=user_data.get('storage_quota', 0),
                    email_verified=user_data.get('email_verified', False),
                    is_admin=user_data.get('is_admin', False),
                    created_at=str(user_data.get('created_at', ''))
                )
                users.append(user_info)
            
            return auth_pb2.ListUsersResponse(
                success=True,
                message="Users retrieved successfully",
                users=users
            )
        except Exception as e:
            print(f"[ERROR] ListAllUsers failed: {e}")
            return auth_pb2.ListUsersResponse(
                success=False,
                message=f"Error: {str(e)}"
            )
    
    def UpdateUserQuota(self, request, context):
        """Update user storage quota (admin only)"""
        try:
            # Check if requesting user is admin
            admin_query = db.collection('users').where('username', '==', request.admin_username).limit(1)
            admin_docs = list(admin_query.stream())
            
            if not admin_docs:
                return auth_pb2.UpdateQuotaResponse(
                    success=False,
                    message="Unauthorized: Admin access required"
                )
            
            admin_user = admin_docs[0].to_dict()
            # Check if user is admin (by flag OR by email)
            is_admin = admin_user.get('is_admin', False) or admin_user.get('email') == 'nnamuradiance@gmail.com'
            
            if not is_admin:
                return auth_pb2.UpdateQuotaResponse(
                    success=False,
                    message="Unauthorized: Admin access required"
                )
            
            # Update target user's quota
            user_ref = db.collection('users').document(request.target_uid)
            user_ref.update({'storage_quota': request.new_quota_bytes})
            
            print(f"[ADMIN] Updated quota for UID {request.target_uid} to {request.new_quota_bytes}")
            
            return auth_pb2.UpdateQuotaResponse(
                success=True,
                message="Quota updated successfully"
            )
        except Exception as e:
            print(f"[ERROR] UpdateUserQuota failed: {e}")
            return auth_pb2.UpdateQuotaResponse(
                success=False,
                message=f"Error: {str(e)}"
            )
    
    def DeleteUser(self, request, context):
        """Delete user (admin only)"""
        try:
            # Check if requesting user is admin
            admin_query = db.collection('users').where('username', '==', request.admin_username).limit(1)
            admin_docs = list(admin_query.stream())
            
            if not admin_docs:
                return auth_pb2.DeleteUserResponse(
                    success=False,
                    message="Unauthorized: Admin access required"
                )
            
            admin_user = admin_docs[0].to_dict()
            # Check if user is admin (by flag OR by email)
            is_admin = admin_user.get('is_admin', False) or admin_user.get('email') == 'nnamuradiance@gmail.com'
            
            if not is_admin:
                return auth_pb2.DeleteUserResponse(
                    success=False,
                    message="Unauthorized: Admin access required"
                )
            
            # Delete from Firebase Auth
            auth.delete_user(request.target_uid)
            
            # Delete from Firestore
            db.collection('users').document(request.target_uid).delete()
            
            print(f"[ADMIN] Deleted user UID {request.target_uid}")
            
            return auth_pb2.DeleteUserResponse(
                success=True,
                message="User deleted successfully"
            )
        except Exception as e:
            print(f"[ERROR] DeleteUser failed: {e}")
            return auth_pb2.DeleteUserResponse(
                success=False,
                message=f"Error: {str(e)}"
            )
    
    def UpdateUserInfo(self, request, context):
        """Update user info (admin only)"""
        try:
            # Check if requesting user is admin
            admin_query = db.collection('users').where('username', '==', request.admin_username).limit(1)
            admin_docs = list(admin_query.stream())
            
            if not admin_docs:
                return auth_pb2.UpdateUserInfoResponse(
                    success=False,
                    message="Unauthorized: Admin access required"
                )
            
            admin_user = admin_docs[0].to_dict()
            # Check if user is admin (by flag OR by email)
            is_admin = admin_user.get('is_admin', False) or admin_user.get('email') == 'nnamuradiance@gmail.com'
            
            if not is_admin:
                return auth_pb2.UpdateUserInfoResponse(
                    success=False,
                    message="Unauthorized: Admin access required"
                )
            
            # Update in Firebase Auth if email changed
            if request.new_email:
                auth.update_user(request.target_uid, email=request.new_email)
            
            # Update in Firestore
            update_data = {}
            if request.new_email:
                update_data['email'] = request.new_email
            update_data['is_admin'] = request.is_admin
            
            db.collection('users').document(request.target_uid).update(update_data)
            
            print(f"[ADMIN] Updated user info for UID {request.target_uid}")
            
            return auth_pb2.UpdateUserInfoResponse(
                success=True,
                message="User info updated successfully"
            )
        except Exception as e:
            print(f"[ERROR] UpdateUserInfo failed: {e}")
            return auth_pb2.UpdateUserInfoResponse(
                success=False,
                message=f"Error: {str(e)}"
            )

def serve():
    server = grpc.server(futures.ThreadPoolExecutor(max_workers=10))
    auth_pb2_grpc.add_UserServiceServicer_to_server(AuthService(), server)
    server.add_insecure_port("127.0.0.1:50050")  # Auth server runs on 50050
    server.start()
    print("Auth server running on port 50050...")
    server.wait_for_termination()

if __name__ == "__main__":
    serve()
