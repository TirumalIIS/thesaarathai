from django.urls import path
from .Views.registerviews import RegisterAPIView 
from .Views.LoginViews import LoginAPIView
from .Views.userviews import UserProfileAPIView 
from .Views.Recommendations import ChatBotAPIView, NewsRecommendationAPIView
from .Views.summarized import SummarizeAPIView
from .Views.chat import PostChatView
from .Views.chathistory import ChatHistoryView
urlpatterns = [
    path('register/', RegisterAPIView.as_view(), name='register'), 
    path('login/', LoginAPIView.as_view(), name='login'), 
    #  path('profile/', UserProfileAPIView.as_view(), name='login'),  
    path('profile/', UserProfileAPIView.as_view(), name='profile'),
    path('profile/edit/', UserProfileAPIView.as_view(), name='profile-edit'),
    #   path('profiles/', UserProfileAPIView.as_view(), name='profile'), 
    path("chat/", ChatBotAPIView.as_view(), name='chat recommendations'),
    path("news/", NewsRecommendationAPIView.as_view(), name="news recommendations"),
    path("summarize/", SummarizeAPIView.as_view(), name="summarize"),
    path("chatpost/", PostChatView.as_view(), name="chatpost"),
    path("chat/history/", ChatHistoryView.as_view(), name="chat-history"),
    # path('chat/', UserProfileAPIView.as_view(), name='profile'),
]

# http://localhost:8000/api/chat/?email=nandini5@gmail.com  
