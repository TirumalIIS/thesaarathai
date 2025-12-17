import json
import re
from ..Views.tools import fetch_dynamic_news
from ..Views.prompts import news_recommendations_prompt
from langchain_openai import ChatOpenAI
from langchain_classic.prompts import ChatPromptTemplate
from langchain_classic.agents import create_openai_functions_agent, AgentExecutor
from dotenv import load_dotenv

load_dotenv(override=True)


# ---------------------------------------------------
# 🔧 JSON SANITIZER (CRITICAL FOR STABILITY)
# ---------------------------------------------------
def fix_llm_json(raw: str) -> str:
    """Clean LLM JSON output so json.loads() cannot fail."""

    # Flatten whitespace
    raw = raw.replace("\n", " ").replace("\t", " ")

    # Remove agent logs, "Action:", "Observation:", etc.
    raw = re.sub(r"(Action|Observation|Thought|Final Answer).*", "", raw, flags=re.DOTALL)

    # Find the JSON block
    start = raw.find("{")
    end = raw.rfind("}")

    if start == -1 or end == -1:
        return raw.strip()

    raw = raw[start:end + 1]

    # Fix bad escapes like \x, \N, \Q, \’, \‘ etc.
    raw = re.sub(r"\\(?![\"\\/bfnrtu])", "", raw)

    # Fix escaped single quotes like \'
    raw = raw.replace("\\'", "’")

    # Replace raw single quotes ’ correctly
    raw = raw.replace("'", "’")

    # Double-check no stray backslashes left
    raw = raw.replace("\\ ", " ")

    return raw.strip()


# ---------------------------------------------------
# 🔥 MAIN AGENT CLASS
# ---------------------------------------------------
class NewsRecommendationAgent:
    def __init__(self, user_info):
        self.llm = ChatOpenAI(model="gpt-4o-mini")
        self.tools = [fetch_dynamic_news]
        self.user_info = user_info

    def fetch_news(self):
        # Ensure lists for consistency
        self.user_info["hobbies"] = [x.strip() for x in self.user_info.get("hobbies", "").split(",")]
        self.user_info["interests"] = [x.strip() for x in self.user_info.get("interests", "").split(",")]
        self.user_info["goals"] = [x.strip() for x in self.user_info.get("goals", "").split(",")]

        # System prompt
        system_prompt = news_recommendations_prompt()

        # Build chat prompt
        prompt = ChatPromptTemplate.from_messages([
            ("system", system_prompt),
            ("human", "{input}"),
            ("human", "User info:\n{user_info}"),
            ("ai", "{agent_scratchpad}")
        ])

        # Create the agent
        agent = create_openai_functions_agent(
            llm=self.llm,
            tools=self.tools,
            prompt=prompt
        )

        agent_executor = AgentExecutor(
            agent=agent,
            tools=self.tools,
            verbose=True,
            return_intermediate_steps=False
        )

        # Execute the agent
        result = agent_executor.invoke({
            "input": "Fetch personalized news.",
            "user_info": self.user_info
        })

        raw_output = result.get("output", "")
        print("raw_output:",raw_output)
        # Sanitize LLM JSON reliably
        cleaned = fix_llm_json(raw_output)
        print("cleaned:",cleaned,type(cleaned))

        # Parse JSON safely
        try:
            parsed = json.loads(cleaned)
        except Exception as e:
            print("❌ JSON PARSE ERROR:", e)
            print("🔎 CLEANED RAW JSON:", cleaned)
            return {"top_news": []}

        return parsed
