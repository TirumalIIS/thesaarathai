# from rest_framework.views import APIView
# from rest_framework.response import Response
# from rest_framework import status, permissions
# from ..serializers.userdetailsseralizers import userdetailsserializers
# from ..firebase_helpers import db

# class UserProfileAPIView(APIView):
#     # permission_classes = [permissions.IsAuthenticated] 

#     def post(self, request):
#         serializer = userdetailsserializers(data=request.data)
#         if serializer.is_valid():
#             uid = getattr(request.user, 'email', None) or request.data.get('uid')
#             if not uid:
#                 return Response({"error": "Authenticated user email not found"}, status=status.HTTP_400_BAD_REQUEST)
#             try:
#                 data = serializer.validated_data.copy()
#                 # Safely convert dob to string, if present and is a date
#                 dob = data.get('dob')
#                 if isinstance(dob, (str,)):
#                     pass
#                 elif dob:
#                     data['dob'] = dob.isoformat()  # Converts to "YYYY-MM-DD"
#                 doc_ref = db.collection("User_DB").document(uid)
#                 doc_ref.set(data, merge=True)
#                 return Response({"message": "Profile updated"}, status=status.HTTP_200_OK)
#             except Exception as e:
#                 return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)

#         return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)
    
    
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from ..serializers.userdetailsseralizers import userdetailsserializers
from ..firebase_helpers import db

class UserProfileAPIView(APIView):
    def post(self, request):
        uid = request.data.get('uid')  # Required: send in request body
        if not uid:
            return Response({"error": "UID is required in request body"}, 
                          status=status.HTTP_400_BAD_REQUEST)
        
        serializer = userdetailsserializers(data=request.data)
    
        if serializer.is_valid():
            try:
                data = serializer.validated_data.copy() 
                data=dict(data)
                # Handle DOB conversion 
                print("test data",data)
                dob = data.get('dob')
                if dob and not isinstance(dob, str):
                    data['dob'] = dob.isoformat()
                
                # Remove UID from data before saving (already used as doc ID)
                # data.pop('uid', None)
                
                doc_ref = db.collection("User_DB").document(uid)
                doc_ref.update({"user_info":data}) 

                return Response({"message": "Profile updated successfully", "uid": uid}, 
                              status=status.HTTP_200_OK)
            except Exception as e:
                return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    # http://localhost:8000/api/profile/
# {
#    "uid": "nandini123456@gmail.com",
#   "first_name": "John",
#   "last_name": "Doe",
#   "dob": "1990-01-01",
#   "goals": "Become a software architect",
#   "hobbies": "Reading, hiking",
#   "interests": "Technology, AI",
#   "location": "San Francisco",
#   "mobile": "1234567890",
#   "occupation": "Developer",
#   "tone": "Friendly"
# }
