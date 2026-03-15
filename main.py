from fastapi import FastAPI
from pydantic import BaseModel
import requests
import os

app = FastAPI()

class Lead(BaseModel):
    FirstName: str | None = None
    LastName: str | None = None
    Company: str | None = None
    Email: str | None = None
    Description: str | None = None


API_URL = "https://api-inference.huggingface.co/models/facebook/bart-large-cnn"

HF_TOKEN = os.environ.get("HF_TOKEN")

def call_free_ai(lead_data: str):
    """
    Calls the free Hugging Face API to summarize the lead data.
    """
    if not HF_TOKEN:
        return 
        {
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
        response.raise_for_status()
        result = response.json()
        
        summary = result[0]['summary_text']
        
             
        score = 50 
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
     
        return 
        {
            "summary": f"AI Error: {str(e)}",
            "score": 0,
            "recommendation": "Error analyzing lead. Please review manually."
        }

@app.post("/score_lead")
async def score_lead(lead: Lead):
    """
    This is the main API endpoint that Salesforce will call.
    """
    lead_data = (
        f"Lead: {lead.FirstName} {lead.LastName}\n"
        f"Company: {lead.Company}\n"
        f"Email: {lead.Email}\n"
        f"Details: {lead.Description}"
    )
    
    ai_response = call_free_ai(lead_data)
    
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
