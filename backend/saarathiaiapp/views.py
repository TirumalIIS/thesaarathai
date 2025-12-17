from rest_framework.decorators import api_view
from rest_framework.response import Response
from firebase_admin import auth

# # Initialize ChatBot once to reuse
# WORKING_DIR = Path(os.path.dirname(os.path.abspath(__file__)))
# # CFG = AppConfig()
# # CHATBOT = ChatBot(WORKING_DIR, CFG)

# @api_view(['POST'])
# def chat_response(request):
#     """
#     Accepts JSON: {"question": "<user question>"}
#     Returns chatbot's RAG response as JSON.
#     """
#     question = request.data.get("question", "").strip()
#     if not question:
#         return Response({"error": "Question is required."}, status=400)

#     answer = CHATBOT.get_rag_response(question)
#     return Response({"answer": answer})

# @api_view(['POST'])
# def direct_response(request):
#     """
#     Accept JSON: {"prompt": "<prompt string>"}
#     Returns direct LLM agent response as JSON.
#     """
#     prompt_text = request.data.get("prompt", "").strip()
#     if not prompt_text:
#         return Response({"error": "Prompt text is required."}, status=400)

#     answer = CHATBOT.get_direct_response(prompt_text)
#     return Response({"answer": answer})

# @api_view(['POST'])
# def user_recommendations(request):
#     """
#     Accepts JSON: {"user_info": {...}, "location": "city, region, country"}
#     Returns personalized recommendations string.
#     """
#     user_info = request.data.get("user_info", {})
#     location = request.data.get("location", "")
#     current_date = datetime.datetime.now().strftime("%A, %B %d, %Y")
#     recommend_template = get_recommendations(user_info, location, current_date)
#     answer = CHATBOT.get_direct_response(recommend_template)

#     return Response({"recommendations": answer})



