from django.urls import path
from .Views.registerviews import RegisterAPIView 
from .Views.LoginViews import LoginAPIView
from .Views.userviews import UserProfileAPIView 
from .Views.Recommendations import ChatBotAPIView, NewsRecommendationAPIView
from .Views.summarized import SummarizeAPIView
from .Views.chat import PostChatView
from .Views.chathistory import ChatHistoryView
from .Views.attachements import ChatAttachmentAPIView 
from .Views.voice_to_text import VoiceToTextAPIView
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
    path("chat/attachments/", ChatAttachmentAPIView.as_view(), name="chat-attachments"),
    path("chat/history/", ChatHistoryView.as_view(), name="chat-history"),
    path("voice-to-text/", VoiceToTextAPIView.as_view(), name="voice-to-text"),
    # path('chat/', UserProfileAPIView.as_view(), name='profile'),
]

# http://localhost:8000/api/chat/?email=nandini5@gmail.com  
