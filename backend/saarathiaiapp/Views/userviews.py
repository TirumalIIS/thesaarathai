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
import hashlib
from django.core.cache import cache
from ..serializers.userdetailsseralizers import (
    userdetailsserializers,
    UserDetailsUpdateSerializer,
)
from ..firebase_helpers import db

class UserProfileAPIView(APIView):
    def _resolve_uid(self, uid: str | None, email: str | None) -> str | None:
        uid = (uid or "").strip()
        email = (email or "").strip().lower()
        if uid:
            return uid
        if email:
            return hashlib.sha256(email.encode()).hexdigest()
        return None
    
    def _resolve_uid_from_request(self, request) -> str | None:
        uid = request.data.get("uid") or request.query_params.get("uid")
        email = request.data.get("email") or request.query_params.get("email")

        if not uid and "" in request.query_params:
            uid = request.query_params.get("")

        return self._resolve_uid(uid, email)

    def get(self, request):
        uid = (request.query_params.get("uid") or "").strip()
        email = (request.query_params.get("email") or "").strip().lower()
 
        if not uid and not email:
            return Response(
                {"error": "Send a uid or email in query params to fetch a profile"},
                status=status.HTTP_400_BAD_REQUEST,
            )
 
        try:
            doc = None
            if uid:
                doc = db.collection("User_DB").document(uid).get()
 
            if (not doc or not doc.exists) and email:
                hashed_uid = hashlib.sha256(email.encode()).hexdigest()
                doc = db.collection("User_DB").document(hashed_uid).get()
 
                if not doc.exists:
                    matches = (
                        db.collection("User_DB").where("uid", "==", uid).get()
                    )
                    if matches:
                        doc = matches[0]
 
            if doc and doc.exists:
                stored = doc.to_dict() or {}
                user_info = (stored.get("user_info") or {}).copy()
 
                if not user_info:
                    user_info = {
                        k: v for k, v in stored.items() if k not in {"password", "user_info"}
                    }
 
                return Response(
                    {"uid": doc.id, "email": stored.get("email"), "user_info": user_info},
                    status=status.HTTP_200_OK,
                )
 
            return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)
        except Exception as exc:
            return Response(
                {"error": f"Failed to fetch user profile: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )



    def post(self, request):
        uid = self._resolve_uid_from_request(request)
        if not uid:
            return Response(
                {"error": "Send a uid or email in request body"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = userdetailsserializers(data=request.data)
    
        if serializer.is_valid():
            try:
                data = serializer.validated_data.copy() 
                data = dict(data)
                # Handle DOB conversion 
                dob = data.get('dob')
                if dob and not isinstance(dob, str):
                    data['dob'] = dob.isoformat()

                data.pop("uid", None)
                data.pop("email", None)

                doc_ref = db.collection("User_DB").document(uid)
                if not doc_ref.get().exists:
                    return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

                update_map = {f"user_info.{k}": v for k, v in data.items()}
                doc_ref.update(update_map)
                cache.delete(f"recommendations_{uid}")

                return Response({"message": "Profile updated successfully", "uid": uid}, 
                              status=status.HTTP_200_OK)
            except Exception as e:
                return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
        
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    def put(self, request):
        uid = self._resolve_uid_from_request(request)
        if not uid:
            return Response(
                {"error": "Send a uid or email in request body"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = userdetailsserializers(data=request.data)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        try:
            doc_ref = db.collection("User_DB").document(uid)
            if not doc_ref.get().exists:
                return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

            data = dict(serializer.validated_data)
            data.pop("uid", None)
            data.pop("email", None)

            dob = data.get("dob")
            if dob and not isinstance(dob, str):
                data["dob"] = dob.isoformat()

            update_map = {f"user_info.{k}": v for k, v in data.items()}
            doc_ref.update(update_map)
            cache.delete(f"recommendations_{uid}")
            return Response(
                {"message": "Profile updated successfully", "uid": uid},
                status=status.HTTP_200_OK,
            )
        except Exception as exc:
            return Response(
                {"error": f"Failed to update profile: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    def patch(self, request):
        uid = self._resolve_uid_from_request(request)
        if not uid:
            return Response(
                {"error": "Send a uid or email in request body"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        serializer = UserDetailsUpdateSerializer(data=request.data, partial=True)
        if not serializer.is_valid():
            return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

        update_fields = dict(serializer.validated_data)
        update_fields.pop("uid", None)
        update_fields.pop("email", None)
        if not update_fields:
            return Response(
                {"error": "No profile fields provided to update"},
                status=status.HTTP_400_BAD_REQUEST,
            )

        try:
            doc_ref = db.collection("User_DB").document(uid)
            if not doc_ref.get().exists:
                return Response({"error": "User not found"}, status=status.HTTP_404_NOT_FOUND)

            dob = update_fields.get("dob")
            if dob and not isinstance(dob, str):
                update_fields["dob"] = dob.isoformat()

            update_map = {f"user_info.{k}": v for k, v in update_fields.items()}
            doc_ref.update(update_map)
            cache.delete(f"recommendations_{uid}")
            return Response(
                {"message": "Profile updated successfully", "uid": uid},
                status=status.HTTP_200_OK,
            )
        except Exception as exc:
            return Response(
                {"error": f"Failed to update profile: {exc}"},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

    
    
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
# htt://localhost:8000/api/profile/edit/?=60b7750a8ee074c6a8b1a2e8178e4da4c5cffc5309b5236a12355b7b21a985d6
