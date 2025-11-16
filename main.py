from fastapi import FastAPI
from pydantic import BaseModel
import requests
import os

# This is our main application
app = FastAPI()

# This defines the data we EXPECT to receive from Salesforce
class Lead(BaseModel):
    FirstName: str | None = None
    LastName: str | None = None
    Company: str | None = None
    Email: str | None = None
    Description: str | None = None

# This is the URL for a FREE, open-source AI model
# We are using a model from Hugging Face for summarization
API_URL = "https://api-inference.huggingface.co/models/facebook/bart-large-cnn"
# Get your Hugging Face token from: https://huggingface.co/settings/tokens
# You will add this as a secret in Vercel later
HF_TOKEN = os.environ.get("HF_TOKEN")

def call_free_ai(lead_data: str):
    """
    Calls the free Hugging Face API to summarize the lead data.
    """
    if not HF_TOKEN:
        # This is a fallback if the token is missing
        return {
            "summary": "AI is offline. Please add HF_TOKEN secret.",
            "score": 0,
            "recommendation": "Contact admin. AI token is not set up."
        }

    headers = {"Authorization": f"Bearer {HF_TOKEN}"}
    payload = {
        "inputs": lead_data,
        "parameters": {"min_length": 10, "max_length": 50}  # Short summary
    }
    
    try:
        response = requests.post(API_URL, headers=headers, json=payload, timeout=15)
        response.raise_for_status()  # Raise an error for bad responses
        result = response.json()
        
        # The AI returns a list, we take the first item's summary
        summary = result[0]['summary_text']
        
        # --- Simple Agentic Logic ---
        # This is where your agent "thinks". We can make this smarter later.
        
        score = 50  # Start at a neutral score
        recommendation = "Follow up with a standard introductory email."

        if "ceo" in lead_data.lower() or "cto" in lead_data.lower():
            score += 25
            recommendation = "High priority. Call this lead directly within 24 hours."
        
        if "student" in lead_data.lower() or "test" in lead_data.lower():
            score = 10
            recommendation = "Low priority. Add to a marketing newsletter."
            
        if not lead_data or len(lead_data) < 10:
            score = 0
            summary = "Not enough data provided."
            recommendation = "Junk lead. No action needed."

        return {
            "summary": summary,
            "score": score,
            "recommendation": recommendation
        }

    except Exception as e:
        # Handle errors gracefully
        return {
            "summary": f"AI Error: {str(e)}",
            "score": 0,
            "recommendation": "Error analyzing lead. Please review manually."
        }

@app.post("/score_lead")
async def score_lead(lead: Lead):
    """
    This is the main API endpoint that Salesforce will call.
    """
    # Combine all lead info into a single text block for the AI
    lead_data = (
        f"Lead: {lead.FirstName} {lead.LastName}\n"
        f"Company: {lead.Company}\n"
        f"Email: {lead.Email}\n"
        f"Details: {lead.Description}"
    )
    
    # Call our AI function
    ai_response = call_free_ai(lead_data)
    
    # Return the JSON response that Salesforce expects
    return {
        "AI_Lead_Score__c": ai_response["score"],
        "AI_Summary__c": ai_response["summary"],
        "AI_Recommendation__c": ai_response["recommendation"]
    }

@app.get("/")
def read_root():
    """
    A simple root endpoint to check if the API is running.
    """
    return {"status": "AI Lead Scorer API is running."}
