import datetime
import os
import hashlib
import json
from pathlib import Path
from typing import List, Dict, Any, Optional
from dataclasses import dataclass
import zoneinfo
from supermemory import Client
from ..Views.newsrecommendationagent import NewsRecommendationAgent
from langchain_core.prompts import PromptTemplate
from langchain_classic.schema import Document, BaseRetriever
from langchain_classic.memory import ConversationBufferMemory
from langchain_classic.chains import ConversationalRetrievalChain
from langchain_chroma import Chroma
from langchain_openai import ChatOpenAI, OpenAIEmbeddings
from ..Views.prompts import recommendations_prompt ,pesonalization_prompt
from dotenv import load_dotenv
load_dotenv(override=True)
 
@dataclass(frozen=True)
class AppConfig:
    ollama_llm: str = "gpt-4.1"
    ollama_embeddings: str = "all-minilm"
    retriever_k: int = 3
    top_k: int = 6
 
 
   
 
class CombinedRetriever(BaseRetriever):
    # Combines multiple retriever results and deduplicates
    def __init__(self, retrievers: List[BaseRetriever], top_k: int = 6):
        super().__init__()
        self._retrievers = retrievers
        self._top_k = top_k
 
    def _get_relevant_documents(self, query: str, **kwargs: Any) -> List[Document]:
        aggregated: List[Document] = []
        for r in self._retrievers:
            try:
                results = r.get_relevant_documents(query)
            except Exception:
                results = []
            aggregated.extend(results)
        deduped = self._dedupe_docs(aggregated)
        return deduped[:self._top_k] if self._top_k else deduped
 
    def _dedupe_docs(self, docs: List[Document]) -> List[Document]:
        seen = set()
        unique = []
        for d in docs:
            source = (d.metadata or {}).get("source", "")
            key = hashlib.sha256((d.page_content + "|" + source).encode("utf-8")).hexdigest()
            if key not in seen:
                unique.append(d)
                seen.add(key)
        return unique
 
class ChatBot:
   
    def __init__(self, working_dir: Path, cfg: AppConfig, user_info: Optional[Dict[str, Any]] = None):
        self.working_dir = working_dir
        self.cfg = cfg
        self.user_info = user_info or {}
        self.memory: Optional[ConversationBufferMemory] = None

        # Supermemory client (for storing memories)
        self.api_client = Client(api_key=os.getenv("SUPERMEMORY_API_KEY"))
 
        # Vectorstores for RAG
        self.vectorstores = self._setup_vectorstores()
 
        # Dual LLM setup
        self.super_llm: Optional[ChatOpenAI] = None   # routed via Supermemory proxy (no tools)
        self.web_llm: Optional[ChatOpenAI] = None     # direct OpenAI, used with tools
        self.llm = None                               # kept for backwards compatibility; points to super_llm
 
        # Initialize models / chains
        self._setup_llms()
        self.chain = self._setup_chat_chain()
 
    # ------------------ LLM Setup ------------------ #
    def _setup_llms(self) -> None:
       
        """
        Create two LLMs:
        - super_llm: goes through Supermemory proxy, used for chat + personalization
        - web_llm: direct OpenAI, used with tools (web_search_preview)
        """
        # Supermemory-routed LLM (no tools!)
        print("User id test1",self.user_info)
        user_id = (
            self.user_info.get("user_id")
            or self.user_info.get("uid")
            or self.user_info.get("email")
        )
        print("User id test1",self.user_info)
        headers = {"x-supermemory-api-key": os.getenv("SUPERMEMORY_API_KEY")}
       
        if user_id:
            print("User id test",user_id)
            headers["x-sm-user-id"] = str(user_id)
       
 
           
 
        self.super_llm = ChatOpenAI(
            model=self.cfg.ollama_llm,  # e.g. "gpt-4o"
            temperature=0.7,
            base_url="https://api.supermemory.ai/v3/https://api.openai.com/v1/",
            default_headers=headers,
            # response_format={"type": "json_object"},
        )
 
        # Direct OpenAI LLM for tools / web search
        self.web_llm = ChatOpenAI(
            model=self.cfg.ollama_llm,  # same model, but direct
            temperature=0.7,
        )
 
        # For existing code that expects self.llm
        self.llm = self.super_llm
 
    def _ensure_llm(self) -> ChatOpenAI:
        if self.llm is None:
            self.llm = ChatOpenAI(model=self.cfg.ollama_llm, temperature=0.1)
        return self.llm
 
    def _embedding_model(self, model_name: str):
        # For production, don't use Streamlit cache
        return OpenAIEmbeddings(model=model_name)
 
    def _setup_vectorstores(self) -> List[Chroma]:
        vector_db_dirs = ["vectordb_motivation_books_dir"]
        db_dirs = [self.working_dir / d for d in vector_db_dirs]
        embeddings = self._embedding_model(self.cfg.ollama_embeddings)
        vectorstores = []
        for db_dir in db_dirs:
            if db_dir.exists():
                vectorstores.append(
                    Chroma(
                        persist_directory=str(db_dir),
                        embedding_function=embeddings,
                    )
                )
        if not vectorstores:
            raise FileNotFoundError("No vector DB directories found.")
        return vectorstores
 
    def _setup_chat_chain(self) -> ConversationalRetrievalChain:
        llm = self._ensure_llm()
        memory = ConversationBufferMemory(
            memory_key="chat_history",
            output_key="answer",
            return_messages=True,
        )
        self.memory = memory
        retrievers = [vs.as_retriever(search_kwargs={"k": self.cfg.retriever_k}) for vs in self.vectorstores]
        combined_retriever = CombinedRetriever(retrievers=retrievers, top_k=self.cfg.top_k)
        prompt_template = PromptTemplate(
            input_variables=["context", "question"],
            template=(
                "Use the provided context to answer the question.\n\n"
                "Context:\n{context}\n\n"
                "Question: {question}\n"
                "Answer:"
            ),
        )
        chain = ConversationalRetrievalChain.from_llm(
            llm=llm,
            retriever=combined_retriever,
            memory=memory,
            combine_docs_chain_kwargs={"prompt": prompt_template},
            return_source_documents=False,
            verbose=False,
        )
       
        return chain
 
    def _format_user_profile(self) -> str:
        """
        Build a small text block from the stored user profile so the model can
        answer user-specific questions (e.g., goals, hobbies).
        """
        if not self.user_info:
            return ""
 
        field_labels = {
            "first_name": "First name",
            "last_name": "Last name",
            "goals": "Goals",
            "hobbies": "Hobbies",
            "interests": "Interests",
            "location": "Location",
            "mobile": "Mobile",
            "occupation": "Occupation",
            "tone": "Preferred tone",
            "timezone": "Timezone",
            "time_zone": "Timezone",
            "dob": "Date of birth",
        }
        lines = []
        for key, label in field_labels.items():
            value = self.user_info.get(key)
            if value:
                lines.append(f"{label}: {value}")
 
        return "\n".join(lines)

    def get_rag_response(self, question: str, history: Optional[List[Dict[str, str]]] = None) -> str:
        try:
            if not self.chain:
                return "RAG chain is not available."
            if history and self.memory:
                for message in history:
                    role = (message or {}).get("role")
                    content = (message or {}).get("content", "")
                    if not content:
                        continue
                    if role == "user":
                        self.memory.chat_memory.add_user_message(content)
                    elif role in {"assistant", "ai", "bot"}:
                        self.memory.chat_memory.add_ai_message(content)
            profile_block = self._format_user_profile()
            if profile_block:
                enriched_question = (
                    "If the user asks about their own details, answer using the "
                    "following profile data. If a piece of information is missing, "
                    "say it is not available.\n"
                    f"{profile_block}\n\n"
                    f"User question: {question}"
                )
            else:
                enriched_question = question
 
            response: Dict[str, Any] = self.chain({"question": enriched_question})
            return response.get("answer", "")
        except Exception as e:
            return f"Error: {e}"
 
    def get_time_from_timezone(self, timezone: str):
        return datetime.datetime.now(zoneinfo.ZoneInfo(timezone))
 
    def get_saarathi_time_context(self, current_dt: datetime.datetime) -> list:
        hour = current_dt.hour
 
        if hour < 12:
            greeting = "Good morning"
        elif hour < 17:
            greeting = "Good afternoon"
        else:
            greeting = "Good evening"
 
        plan_mode = "today" if hour < 21 else "tomorrow"
        current_time = current_dt.strftime("%H:%M")
 
        return [greeting,current_time,plan_mode]
 
 
    def _parse_json_content(self, message: Any) -> Any:
        """
        Attempt to coerce an LLM response into JSON-friendly Python types.
        Falls back to a stripped string if parsing fails.
        """
        if message is None:
            return {}
 
        # Prefer explicit .text when present
        if hasattr(message, "text") and getattr(message, "text"):
            content = message.text
        else:
            content = getattr(message, "content", message)
 
        # LangChain may return content as a list of text blocks
        if isinstance(content, list):
            joined_text = "".join(
                part.get("text", "") if isinstance(part, dict) else str(part)
                for part in content
            )
            content = joined_text or content
 
        if isinstance(content, (dict, list)) and not isinstance(content, str):
            return content
 
        if isinstance(content, str):
            stripped = content.strip()
            try:
                return json.loads(stripped)
            except Exception:
                return stripped
 
        return content
 
   
    # -------------- Recommendations Engine ---------------
    def get_recommendations(self, news: bool = False, user_info: Optional[Dict[str, Any]] = None) -> Any:
        """
        - For news=True:
            Uses web_llm + web_search_preview directly (no Supermemory).
        - For news=False:
            1) Use web_llm + web_search_preview to build a draft plan.
            2) Send draft + user_info into Supermemory LLM to personalize.
        """
        if not self.super_llm or not self.web_llm:
            return "AI model is unavailable."
 
        try:
            profile = user_info or self.user_info
            timezone = profile.get("time_zone") or profile.get("timezone") or "UTC"
            current_dt = self.get_time_from_timezone(timezone)
            # date = current_dt.strftime("%d-%m-%Y")
            # time = current_dt.strftime("%H:%M")
            l=self.get_saarathi_time_context(current_dt)
 
            # Web-search capable LLM (Responses API, but direct – not via Supermemory)
            web_search_tool = {"type": "web_search_preview"}
            web_llm_with_tools = self.web_llm.bind_tools([web_search_tool])
 
            # ---------------------- NEWS MODE ---------------------- #
            if news:
                rec = NewsRecommendationAgent(profile)
                news_recommendation = rec.fetch_news()
                return news_recommendation
           
               
            # ------------------- RECOMMENDATION MODE ------------------- #
            # Step 1: Use web_llm + tools to build a draft (external info)
            draft_prompt = recommendations_prompt(profile,l[0],l[1],l[2])
            draft_resp = web_llm_with_tools.invoke(draft_prompt)
 
            if hasattr(draft_resp, "text") and draft_resp.text:
                draft_text = draft_resp.text.strip()
            elif isinstance(draft_resp.content, str):
                draft_text = draft_resp.content.strip()
            else:
                draft_text = str(draft_resp.content)
 
            # Step 2: Ask Supermemory LLM to personalize this draft using memories
            prompt = pesonalization_prompt(draft_text, profile)
 
            # Force JSON output for the final response
            json_llm = self.super_llm.bind(response_format={"type": "json_object"})
            final_resp = json_llm.invoke(prompt)
 
            return self._parse_json_content(final_resp)
 
        except Exception as e:
         
            return f" {e}: Unable to generate recommendations."
