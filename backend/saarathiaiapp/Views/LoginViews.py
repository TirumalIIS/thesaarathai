# from rest_framework.views import APIView
# from rest_framework.response import Response
# from rest_framework import status
# import requests
# from ..serializers import LoginSerializer

# class LoginAPIView(APIView):
#     def post(self, request):
#         serializer = LoginSerializer(data=request.data)
#         if serializer.is_valid():
#             email = serializer.validated_data['email']
#             password = serializer.validated_data['password']

#             # Assign the full Firebase Auth REST endpoint URL, not just API key
#             # fire/base_url = "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=AIzaSyDuvhgsci4iEzb8IV6_DXQuQqKwO_LnJZU"
#             firebase_url = "https://identitytoolkit.googleapis.com/v1/accounts:signInWithPassword?key=AIzaSyDvuhgsci4iEzb8IV6_DXQu0qKwO_LnJZU"

#             data = {
#                 "email": email,
#                 "password": password,
#                 "returnSecureToken": True
#             }
#             firebase_response = requests.post(firebase_url, json=data)
#             result = firebase_response.json()

#             if "idToken" in result:
#                 return Response({
#                     "message": "Login successful",
#                     "idToken": result["idToken"],
#                     "refreshToken": result["refreshToken"]
#                 }, status=status.HTTP_200_OK)
#             else:
#                 return Response({
#                     "error": result.get("error", {})
#                 }, status=status.HTTP_400_BAD_REQUEST)
#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from ..firebase_helpers import db  # Firestore client
import hashlib
import jwt
from datetime import datetime, timedelta, timezone
from django.conf import settings
from ..serializers import LoginSerializer



class LoginAPIView(APIView):

    def _generate_tokens(self, uid: str, email: str, user_type: str | None) -> tuple[str, str]:
        now = datetime.now(timezone.utc)
        access_payload = {
            "sub": uid,
            "email": email,
            "user_type": user_type,
            "type": "access",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(minutes=15)).timestamp()),
        }
        refresh_payload = {
            "sub": uid,
            "email": email,
            "user_type": user_type,
            "type": "refresh",
            "iat": int(now.timestamp()),
            "exp": int((now + timedelta(days=7)).timestamp()),
        }
        access_token = jwt.encode(access_payload, settings.SECRET_KEY, algorithm="HS256")
        refresh_token = jwt.encode(refresh_payload, settings.SECRET_KEY, algorithm="HS256")
        return access_token, refresh_token
   
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email'].lower()
            password = serializer.validated_data['password']
            def hash_email(pwd):
                return hashlib.sha256(pwd.encode()).hexdigest()
            uid=hash_email(email) 
            print("Uid testing information",uid)

            # Use email directly as document ID (matches your Firestore structure)
            doc_ref = db.collection('User_DB').document(uid)
            print(f"Checking document: {doc_ref.path}")  # Debug log
            
            doc = doc_ref.get()
            if doc.exists:
                user_data = doc.to_dict()
                print(f"User data: {user_data}")  # Debug full document
                
                stored_password = user_data.get('password')
                def hash_password(pwd):
                    return hashlib.sha256(pwd.encode()).hexdigest()
                
                if stored_password == hash_password(password):
                    # Fixed: proper default dict
                    user_info = user_data.get('user_info', {})
                    user_type = user_info.get("user_type") or user_data.get("user_type")
                    access_token, refresh_token = self._generate_tokens(uid, email, user_type)
                    return Response({
                        "message": "Login successful",
                        "access_token": access_token,
                        "refresh_token": refresh_token,
                        # "user": {
                        #     "user_id": uid,
                        #     "full_name": user_info.get("full_name") or user_data.get("full_name"),
                        #     "email": user_data.get("email") or email,
                        #     "user_type": user_type,
                        # },
                        "user_info": user_info,
                        "uid": uid  # Use email as uid
                    }, status=status.HTTP_200_OK)
                else:
                    return Response({
                        "error": "Invalid password."
                    }, status=status.HTTP_401_UNAUTHORIZED)
            else:
                print(f"Document not found for email: {email}")
                return Response({
                    "error": "User does not exist."
                }, status=status.HTTP_404_NOT_FOUND)

        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
