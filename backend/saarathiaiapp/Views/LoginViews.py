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
from ..serializers import LoginSerializer

# class LoginAPIView(APIView):
#     def post(self, request):
#         serializer = LoginSerializer(data=request.data)
#         if serializer.is_valid():
#             email = serializer.validated_data['email'].lower()
#             password = serializer.validated_data['password']

#             # Hash password
#             def hash_password(pwd):
#                 return hashlib.sha256(pwd.encode()).hexdigest()
#             uid=hash_password(email)
#             doc_ref = db.collection('User_DB').document(uid)
#             print("document reference",doc_ref.get().exists)
#             doc = doc_ref.get()
#             if doc.exists:
#                 user_data = doc.to_dict()
#                 stored_password = user_data.get('password')
#                 if stored_password == hash_password(password):
#                     # Authentication success
#                     user_info = user_data.get('user_info',) 
#                     request.session["user_info"]=user_info
#                     return Response({
#                         "message": "Login successful",
#                         "user_info": user_info,
#                         "uid":uid
#                     }, status=status.HTTP_200_OK)
#                 else:
#                     return Response({
#                         "error": "Invalid password."
#                     }, status=status.HTTP_401_UNAUTHORIZED)
#             else:
#                 return Response({
#                     "error": "User does not exist."
#                 }, status=status.HTTP_404_NOT_FOUND)

#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from ..firebase_helpers import db
import hashlib
from ..serializers import LoginSerializer


class LoginAPIView(APIView):
   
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
                    return Response({
                        "message": "Login successful",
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
