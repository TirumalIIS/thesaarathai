from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from pathlib import Path
from ..serializers.userdetailsseralizers import userdetailsserializers
from ..firebase_helpers import db
from .main import ChatBot, AppConfig, recommendations_prompt  # Update the import path as needed
from django.core.cache import cache


def _resolve_user_profile(payload):
    """
    Normalize, fetch (if needed), and validate a user profile payload.
    Returns (profile_dict, error_response).
    """
    user_info = payload.get("user_info") or payload.get("profile")
    if not user_info:
        user_info = {
            k: v
            for k, v in payload.items()
            if k not in ["email", "user_info", "profile", "user_id", "uid"]
        }
    email = (payload.get("email") or "").lower().strip()
    user_id = (payload.get("user_id") or payload.get("uid") or "").strip()
    resolved_uid = None

    if not user_info and not email and not user_id:
        return None, Response(
            {"error": "Provide user details or supply an email/user_id to load a saved profile."},
            status=status.HTTP_400_BAD_REQUEST,
        )

    if not user_info and (email or user_id):
        doc = None
        doc_id = email or user_id
        if doc_id: 
            doc = db.collection("User_DB").document(doc_id).get()
            stored = doc.to_dict() 
            print("user profile",stored)

        if (not doc or not doc.exists) and user_id:
            matches = db.collection("User_DB").where("uid", "==", user_id).get()
            if matches:
                doc = matches[0]

        if not doc or not doc.exists:
            
            return None, Response({"error": "No profile found for that user."}, status=status.HTTP_404_NOT_FOUND)
      
        stored = doc.to_dict() or {}
        resolved_uid = stored.get("uid") or doc.id or user_id
        user_info = stored.get("user_info") or stored
        user_info.pop("password", None)
    else:
        resolved_uid = (user_info or {}).get("uid") or user_id

    allowed_fields = set(userdetailsserializers().get_fields().keys())
    filtered_profile = {k: v for k, v in (user_info or {}).items() if k in allowed_fields}
    if resolved_uid and "uid" in allowed_fields and not filtered_profile.get("uid"):
        filtered_profile["uid"] = resolved_uid
    if user_info and not filtered_profile:
        return None, Response({"error": "No recognized profile fields supplied."}, status=status.HTTP_400_BAD_REQUEST)

    serializer = userdetailsserializers(data=filtered_profile, partial=True)
    if not serializer.is_valid():
        return None, Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

    return serializer.validated_data, None


# personal chat API 

# class ChatBotAPIView(APIView):
#     def get(self, request):
#         # Support both JSON body (mobile apps) and query params (browser)
#         payload = request.data or request.query_params

#         try:
#             cleaned_profile, error_response = _resolve_user_profile(payload)
#             if error_response:
#                 return error_response

#             config = AppConfig()
#             working_dir = Path(__file__).resolve().parent  # Base dir for vector DBs/tools

#             # Recommendations do not need RAG vectorstores, so skip requiring them
#             bot = ChatBot(working_dir, config, cleaned_profile)

#             # Create a prompt for recommendations using validated user details
#             # prompt = recommendations_prompt(cleaned_profile)

#             # recommendations = bot.get_recommendations(prompt, user_info=cleaned_profile)
#             recommendations = bot.get_recommendations(user_info=cleaned_profile)

#             # Return the recommendations in the API response
#             return Response(
#                 {
#                     "recommendations": recommendations,
#                     "user": cleaned_profile.get("first_name")
#                  }, status=status.HTTP_200_OK
#                 )
#         except Exception as e:
#             return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)
# store 

# class ChatBotAPIView(APIView):
#     def get(self, request):
#         # Support both JSON body (mobile apps) and query params (browser)
#         payload = request.data or request.query_params

#         try:
#             if(request.session.get('recommendations')):
#                 return Response(
#                 {
#                     "recommendations": request.session.get('recommendations'),
#                     "user": cleaned_profile.get("first_name")
#                  }, status=status.HTTP_200_OK
#                 )
            
#             cleaned_profile, error_response = _resolve_user_profile(payload)
#             if error_response:
#                 return error_response

#             config = AppConfig()
#             working_dir = Path(__file__).resolve().parent  # Base dir for vector DBs/tools

#             # Recommendations do not need RAG vectorstores, so skip requiring them
#             bot = ChatBot(working_dir, config, cleaned_profile)

#             # Create a prompt for recommendations using validated user details
#             # prompt = recommendations_prompt(cleaned_profile)

#             # recommendations = bot.get_recommendations(prompt, user_info=cleaned_profile)
#             recommendations = bot.get_recommendations(user_info=cleaned_profile)
#             request.session["recommendations"]=recommendations
#             # Return the recommendations in the API response
#             return Response(
#                 {
#                     "recommendations": recommendations,
#                     "user": cleaned_profile.get("first_name")
#                  }, status=status.HTTP_200_OK
#                 )
#         except Exception as e:
#             return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)


from django.core.cache import cache
from pathlib import Path
from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status

class ChatBotAPIView(APIView):
    def get(self, request):
        payload = request.query_params or request.data

        try:
            cleaned_profile, error_response = _resolve_user_profile(payload)
            if error_response:
                return error_response

            cache_key = f"recommendations_{cleaned_profile.get('uid', 'anon')}"
            refresh = request.query_params.get("refresh") == "true"
            if refresh:
                cache.delete(cache_key)
            cached_data = cache.get(cache_key)
            if cached_data:
                return Response(
                    {
                        "recommendations": cached_data,
                        "user": cleaned_profile.get("first_name"),
                        "source": "cache",
                    },
                    status=status.HTTP_200_OK,
                )

            # 🐢 SLOW PATH (AI COMPUTE)
            config = AppConfig()
            working_dir = Path(__file__).resolve().parent
            bot = ChatBot(working_dir, config, cleaned_profile)

            recommendations = bot.get_recommendations(user_info=cleaned_profile)

            # 🔥 STORE IN CACHE (1 hour)
            cache.set(cache_key, recommendations, timeout=3600)

            return Response(
                {
                    "recommendations": recommendations,
                    "user": cleaned_profile.get("first_name"),
                    "source": "generated",
                },
                status=status.HTTP_200_OK,
            )

        except Exception as e:
            return Response(
                {"error": str(e)},
                status=status.HTTP_500_INTERNAL_SERVER_ERROR,
            )

class NewsRecommendationAPIView(APIView):
    def get(self, request):
        payload = request.data or request.query_params

        try:
            cleaned_profile, error_response = _resolve_user_profile(payload)
            if error_response:
                return error_response

            config = AppConfig()
            working_dir = Path(__file__).resolve().parent
            bot = ChatBot(working_dir, config, cleaned_profile)
            news_recommendations = bot.get_recommendations(news=True, user_info=cleaned_profile)
            return Response({"news_recommendations": news_recommendations}, status=status.HTTP_200_OK)
        except Exception as e:
            return Response({"error": str(e)}, status=status.HTTP_500_INTERNAL_SERVER_ERROR)



# from pathlib import Path
# from django.core.cache import cache
# from rest_framework.views import APIView
# from rest_framework.response import Response
# from rest_framework import status

# class NewsRecommendationAPIView(APIView):
#     def get(self, request):
#         payload = request.query_params or request.data

#         try:
#             cleaned_profile, error_response = _resolve_user_profile(payload)
#             if error_response:
#                 return error_response

#             cache_key = f"news_recommendations_{cleaned_profile.get('id', 'anon')}"

#             # ✅ CLEAR CACHE ONLY IF USER ASKS
#             refresh = request.query_params.get("refresh") == "true"
#             if refresh:
#                 cache.delete(cache_key)

#             # 🚀 FAST PATH
#             cached_news = cache.get(cache_key) 
#             print("cache news",cached_news)
#             if cached_news:
#                 return Response(
#                     {
#                         "news_recommendations": cached_news,
#                         "source": "cache",
#                     },
#                     status=status.HTTP_200_OK,
#                 )

#             # 🐢 SLOW PATH
#             config = AppConfig()
#             working_dir = Path(__file__).resolve().parent
#             bot = ChatBot(working_dir, config, cleaned_profile)

#             news_recommendations = bot.get_recommendations(
#                 news=True,
#                 user_info=cleaned_profile
#             )

#             cache.set(cache_key, news_recommendations, timeout=1800)

#             return Response(
#                 {
#                     "news_recommendations": news_recommendations,
#                     "source": "generated",
#                 },
#                 status=status.HTTP_200_OK,
#             )

#         except Exception as e:
#             return Response(
#                 {"error": str(e)},
#                 status=status.HTTP_500_INTERNAL_SERVER_ERROR,
#             )

# http://localhost:8000/api/chat/?email=nandini5@gmail.com
