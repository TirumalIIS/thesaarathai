from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from firebase_admin import auth
from ..serializers import RegisterSerializer

# class RegisterAPIView(APIView):
#     def post(self, request):
#         serializer = RegisterSerializer(data=request.data)
#         if serializer.is_valid():
#             email = serializer.validated_data['email']
#             password = serializer.validated_data['password']
#             confirm_Password = serializer.validated_data.get('confirm_Password', '')

#             try:
#                 user = auth.create_user(
#                     email=email,
#                     password=password,
#                     display_name=confirm_Password
#                 )
#                 return Response({'message': 'User registered successfully', 'uid': user.uid}, status=status.HTTP_201_CREATED)
#             except Exception as e:
#                 return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)

#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


# from firebase_admin import firestore

# class RegisterAPIView(APIView):
#     def post(self, request):
#         serializer = RegisterSerializer(data=request.data)
#         if serializer.is_valid():
#             email = serializer.validated_data['email']
#             password = serializer.validated_data['password'] 
#             # confirm_Password= serializer.validated_data['confirm_Password']
#             # display_name = serializer.validated_data.get('display_name', '')

#             try:
#                 user = auth.create_user(
#                     email=email,
#                     password=password,
#                     # confirm_Password=confirm_Password
#                 )

#                 # Save additional user data to Firestore explicitly
#                 db = firestore.client()
#                 db.collection('User_DB').document(user.email).set({
#                     'uid': user.uid,
#                     'email': user.email,
#                     # 'confirm_Password': user.confirm_Password,
#                     # Add other fields if needed
#                 })

#                 return Response({
#                     'message': 'User registered successfully',
#                     'uid': user.uid
#                 }, status=status.HTTP_201_CREATED)

#             except Exception as e:
#                 return Response({
#                     'error': str(e)
#                 }, status=status.HTTP_400_BAD_REQUEST)

#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)


from firebase_admin import firestore, auth
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from ..serializers import RegisterSerializer
import hashlib

from firebase_admin import firestore, auth
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from ..serializers import RegisterSerializer
import hashlib

class RegisterAPIView(APIView):
    def post(self, request):
        serializer = RegisterSerializer(data=request.data)
        if serializer.is_valid():
            email = serializer.validated_data['email']
            password = serializer.validated_data['password']
            
            try:
                user = auth.create_user(
                    email=email,
                    password=password
                )

                # Store user data in Firestore
                db = firestore.client() 
                uid = hashlib.sha256(email.encode()).hexdigest()
                hashed_pwd = hashlib.sha256(password.encode()).hexdigest()
                db.collection('User_DB').document(uid).set({
                    'email': user.email,
                    'password': hashed_pwd,
                })

                return Response({
                    'message': 'User registered successfully',
                    'uid': uid
                }, status=status.HTTP_201_CREATED)

            except Exception as e:
                return Response({'error': str(e)}, status=status.HTTP_400_BAD_REQUEST)
        else:
            # Return serializer validation errors (like password mismatch)
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

