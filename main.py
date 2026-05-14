import requests
from fastapi import FastAPI
from pydantic import BaseModel
from typing import List, Optional

app = FastAPI()

# --- 1. Load the SHL Catalog at Startup ---
# Using the verified link provided in the assignment resources
CATALOG_URL = "https://tcp-us-prod-rnd.shl.com/voiceRater/shl-ai-hiring/shl_product_catalog.json"
# --- 1. Load the SHL Catalog at Startup ---
CATALOG_URL = "https://tcp-us-prod-rnd.shl.com/voiceRater/shl-ai-hiring/shl_product_catalog.json"
try:
    response = requests.get(CATALOG_URL)
    response.raise_for_status()
    # Using 'strict=False' helps ignore those pesky control characters in the JSON
    import json
    catalog_data = json.loads(response.text, strict=False)
    print(f"SHL Catalog loaded successfully with {len(catalog_data)} items!")
except Exception as e:
    print(f"Error loading catalog: {e}")
    catalog_data = []

# --- 2. Required JSON Schemas (Non-Negotiable) ---
class Message(BaseModel):
    role: str
    content: str

class ChatRequest(BaseModel):
    messages: List[Message]

class Recommendation(BaseModel):
    name: str
    url: str
    test_type: str

class ChatResponse(BaseModel):
    reply: str
    recommendations: List[Recommendation]
    end_of_conversation: bool

# --- 3. Health Check Endpoint ---
@app.get("/health")
def health_check():
    return {"status": "ok"}

# --- 4. Chat Endpoint ---
@app.post("/chat", response_model=ChatResponse)
async def chat(request: ChatRequest):
    history = request.messages
    # Every call carries the full history; the API remains stateless
    user_query = history[-1].content.lower()

    # BEHAVIOR 1: Clarify vague queries
    # If the user hasn't specified seniority or role yet, ask for details.
    if len(history) < 2:
        return ChatResponse(
            reply="I'd be happy to help you find an assessment. Could you please specify the role or seniority level (e.g., Junior, Mid-level) you are hiring for?",
            recommendations=[],
            end_of_conversation=False
        )

    # BEHAVIOR 2: Recommend from Catalog
    # Filter catalog_data based on keywords in the history to find relevant matches.
   # Combine all user messages to catch refinements like "add personality tests"
    full_context = " ".join([m.content.lower() for m in history if m.role == "user"])
    
    recs = []
    for item in catalog_data:
        name = item.get('name', '').lower()
        desc = item.get('description', '').lower()
        
        # Check if the catalog item matches the gathered context
        if any(keyword in name or keyword in desc for keyword in full_context.split()):
            recs.append(Recommendation(
                name=item['name'],
                url=item['url'],
                test_type=item.get('test_type', 'K')
            ))

    # BEHAVIOR 3: Staying in Scope
    # If no matches are found or query is off-topic, provide a helpful refusal.
    if not recs:
        return ChatResponse(
            reply="I'm sorry, I couldn't find a direct match in the SHL catalog for those specific criteria. I only discuss SHL assessments. Could you refine your requirements?",
            recommendations=[],
            end_of_conversation=False
        )

    # BEHAVIOR 4: Final Shortlist (1-10 items)
    return ChatResponse(
        reply=f"Based on your requirements, I've identified {len(recs[:10])} assessments that would fit your hiring process.",
        recommendations=recs[:10],
        end_of_conversation=True
    ) 