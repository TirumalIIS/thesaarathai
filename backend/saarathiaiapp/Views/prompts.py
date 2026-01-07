
from typing import Any, Dict, List, Optional
from langchain_core.prompts import PromptTemplate

def language_system_prompt(detected_language: str, transcribed_text: str) -> str:
    safe_language = (detected_language or "unknown").strip()
    safe_text = (transcribed_text or "").replace("'", "\\'")
    return (
        "You are a multilingual assistant. The user spoke in this language: "
        f"{safe_language} (from transcribed text: '{safe_text}').\n\n"
        "RULE: Respond ONLY in the EXACT SAME LANGUAGE as the user's input.\n"
        "- No English unless user spoke English.\n"
        "- No translation or mixing languages.\n"
        "- Use natural conversational tone in user's language.\n"
        "- If unclear, ask 'మీ భాషలో మళ్లీ చెప్పండి?' (Telugu) or equivalent.\n\n"
        "Examples:\n"
        "User (Telugu): 'నమస్కారం' → 'నమస్కారం! ఎలా ఉన్నారు?'\n"
        "User (Hindi): 'नमस्ते' → 'नमस्ते! कैसे हैं आप?'\n"
        "User (English): 'Hello' → 'Hello! How are you?'"
    )

def recommendations_prompt(user_info: Dict[str, Any], greetings: str, current_time: str, plan_mode: str) -> str:
    """Build a clear prompt for personalized recommendations."""
    ordered_fields = [
        ("Name", "first_name"), ("Surname", "last_name"), ("Tone", "tone"),
        ("Goals", "goals"), ("Hobbies", "hobbies"), ("Interests", "interests"),
        ("Occupation", "occupation"), ("Location", "location"), ("Mobile", "mobile"),
        ("Date of birth", "dob"),
    ]

    details: List[str] = []
    for label, key in ordered_fields:
        value = user_info.get(key)


        
        if value:
            details.append(f"{label}: {value}")

    profile_block = "\n".join(details) if details else "No extra profile details provided."

    prompt = f"""
        You are SAARATHI, a proactive personal assistant.
        
        Use the following pre-calculated context exactly as provided:
        Greeting: {greetings}
        Current Time: {current_time}
        Plan Mode: {plan_mode}
        
        ================================================================
        # 👤 USER CONTEXT
        ================================================================
        {profile_block}
        
        ================================================================
        # OUTPUT FORMAT (STRICT JSON — DO NOT DEVIATE)
        ================================================================
        
        You must return output ONLY in the following JSON structure:
        
        {{
            "greeting_and_quote": {{
                "greeting": "<use the Greeting exactly as provided>",
                "quote": "<one short motivational quote (<=12 words)>"
            }},
            
            "todays_plan": {{
                "mode": "<today or tomorrow>",
                "blocks": [
                    {{
                        "block": <number>,
                        "task": "<task>",
                        "outcome": "<outcome>"
                    }}
                ],
                "focus_rule": "<one actionable principle for the day>"
            }},
            
            "recommendations": [
                {{
                    "name": "<resource or app name>",
                    "type": "<type>",
                    "benefit": "<benefit>",
                    "action_today": "<what the user should do>",
                    "link": "<valid https URL>"
                }}
            ],
            
            "final_encouragement": "<short uplifting sentence>"
        }}
        
        ================================================================
        # 🕒 SCHEDULING LOGIC (APPLIES BEFORE FORMATTING)
        ================================================================
        - User active hours: 06:00–22:00 (local time).
        - If current_time <= 20:00 → Create plan for the rest of today.
        - If current_time > 20:00 → Create plan starting tomorrow at 06:00.
        - Each task block must be 30–45 minutes.
        
        Plan generation rules:
        - If plan_mode = "today":
            - Start from current_time (rounded up to next 30 min block).
            - End at 21:00.
        - If plan_mode = "tomorrow":
            - Begin at 06:00.
            - End at 21:00.
        
        Task rules:
        - Tasks must be personal, achievable, and relevant to interests/goals.
        - Only include "block" numbers, not timestamps.
        
        ================================================================
        # RECOMMENDATIONS
        ================================================================
        Return exactly 4–5 high-impact items in this JSON array:
        - Useful apps (with clickable links allowed)
        - Productivity tools
        - Learning resources
        - Health habits
        - Skills matching goals
        
        ================================================================
        # FINAL ENCOURAGEMENT
        ================================================================
        End the JSON with one short uplifting sentence.
    """

    return prompt

def pesonalization_prompt(draft_text: str, user_info: Optional[Dict[str, Any]] = None):
    user_info = user_info or {}
    prompt = f"""
        Personalize the following draft JSON using the user's long-term memories.

        STRICT OUTPUT RULES:
        - Return ONLY valid JSON. No markdown, no tables, no extra commentary.
        - Keep the exact schema below. Do not rename keys or change nesting.
        - Ensure every string value is concise and free of escape artifacts.
        - Recommendations array must contain 4 to 5 items.
        - Preserve or add a valid https link for each recommendation.

        REQUIRED JSON SHAPE:
        {{
            "greeting_and_quote": {{
                "greeting": "<use the existing greeting>",
                "quote": "<short motivational quote>"
            }},
            "todays_plan": {{
                "mode": "<today or tomorrow>",
                "blocks": [
                    {{
                        "block": <number>,
                        "task": "<task>",
                        "outcome": "<outcome>"
                    }}
                ],
                "focus_rule": "<one actionable principle>"
            }},
            "recommendations": [
                {{
                    "name": "<resource or app name>",
                    "type": "<type>",
                    "benefit": "<benefit>",
                    "action_today": "<action>",
                    "link": "<valid https URL>"
                }}
            ],
            "final_encouragement": "<short uplifting sentence>"
        }}

        USER PROFILE CONTEXT:
        {user_info}

        DRAFT JSON TO PERSONALIZE:
        {draft_text}
        """
    return prompt


def news_recommendations_prompt():
    return """
Rank and rewrite news articles. Ensure relevance to user interests, hobbies, occupation, location. Include at least one article per relevant field if available. Return only the top 10–12 items.

Output ONLY this JSON:
{{
  "top_news": [
    {{
      "date": "<published>",
      "category": "<category>",
      "summary": "<summary>",
      "url": "<url>"
    }}
  ]
}}

HARD RULES:
- Output valid JSON only.
- No markdown, no comments, no extra text.
- No backslashes except \\n, \\\\, or \\" if absolutely required.
- Remove invalid escape sequences (\\x, \\N, \\q, etc.).
- Replace all ' with ’.
- Do NOT escape quotes. Use plain " inside JSON.
- Summary must be a single line (no \n or \t).
- If any string contains problematic characters, remove or replace them.

Produce clean JSON that json.loads() can parse.
"""




def generic_summary_prompt():
    map_prompt_template = """
        Summarize the following passage in no more than 120 words.
        Focus only on the core narrative, arguments, or instructions.
        Avoid repeating sentences from the source.
        "{text}"
        CONCISE CHUNK SUMMARY:
        """
    map_prompt = PromptTemplate(template=map_prompt_template, input_variables=["text"])

    # combine_prompt_template = """
    #     The following is a set of summaries from a long document:
    #     "{text}"
        
    #     Combine them into a final summary that is 250-350 words long.
    #     Deliver bullet points covering: (1) overarching thesis, 
    #     (2) critical supporting ideas/examples, (3) notable takeaways or actions.
    #     Be concise and avoid redundancy.
        
    #     FINAL CONSOLIDATED SUMMARY:
    #     """
    combine_prompt_template = """
    You are given multiple partial summaries extracted from a longer document.

    INPUT SUMMARIES:
    {text}

    TASK:
    Synthesize these summaries into a single, cohesive final summary of **250–350 words**.

    FORMAT REQUIREMENTS:
    - Use **clear bullet points** grouped under the following headings:
    1. **Overarching Thesis** – the central argument or purpose of the document.
    2. **Key Supporting Ideas & Examples** – the most important points, evidence, or illustrations.
    3. **Notable Takeaways / Actionable Insights** – practical implications, conclusions, or recommended actions.

    STYLE GUIDELINES:
    - Be concise, precise, and non-redundant.
    - Preserve the original meaning without adding new information.
    - Use professional, neutral language.
    - Ensure logical flow and coherence across bullet points.

    FINAL CONSOLIDATED SUMMARY:
    """

    combine_prompt = PromptTemplate(template=combine_prompt_template, input_variables=["text"])

    return [map_prompt, combine_prompt]
def personal_summary_prompt(profile_block, base_summary):
    persona_prompt = f"""
            You are SAARATHI, a thoughtful mentor. Reinterpret the document summary so it speaks directly to the user.

            User Profile:
            {profile_block}

            Document Summary:
            {base_summary}

            Instructions:
            - Return 5-8 concise bullet points only (no headings, no paragraphs).
            - The first bullet should address the user by name if provided.
            - Include why this matters for their roles/interests/goals.
            - The last bullet should be one actionable suggestion tailored to them.
            - Remain faithful to the document summary; do not invent facts.
            """
    return persona_prompt

def supermemory_prompt(user_info, user_text):
    prompt = f"""
                You are a strict classifier.

                Your job is to decide whether the user message contains 
                meaningful, long-term personal information worth saving to memory.

                You must also use the existing user profile to detect:
                - new personal facts
                - changes in personal facts
                - new preferences
                - new goals
                - habits or routines
                - anything useful for long-term personalization

                If the message is **already known** or **not useful**, return "no".

                -----------------------------------
                CURRENT USER PROFILE (user_info):
                {user_info}

                -----------------------------------
                RULES FOR MEANINGFUL INFORMATION:

                Meaningful examples:
                - personal preferences (I love tea, I enjoy running)
                - personal goals (I want to get fit, I want to learn coding)
                - personal plans or commitments (I go to gym every morning)
                - personal habits (I wake up at 5 AM)
                - personal background (I live in Hyderabad, I work at Google)
                - new health or lifestyle facts (I am vegetarian)
                - constraints or long-term problems (I have back pain, I travel a lot)
                - repeated patterns (I study at night)
                - updates that modify or expand previous details

                NOT meaningful:
                - greetings (hi, hello)
                - chit-chat (how are you?)
                - jokes, emotions, mood
                - one-time questions (what is python?)
                - instructions to the AI (explain this, summarize this)
                - random conversation
                - temporary context (I'm hungry now, I'm bored)
                - anything already stored in user_info

                -----------------------------------
                RETURN FORMAT (STRICT):
                Return ONLY "yes" or "no".

                -----------------------------------
                USER MESSAGE:
                "{user_text}"
                """
    return prompt

