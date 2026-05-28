# Import FastAPI framework
# FastAPI helps us create backend APIs easily
from fastapi import FastAPI
import json

# BaseModel is used for request body validation
# It ensures incoming data matches expected structure
from pydantic import BaseModel

# Runner executes the ADK agent
from google.adk.runners import Runner

# InMemorySessionService stores chat sessions temporarily in RAM
from google.adk.sessions import InMemorySessionService

# types.Content and types.Part help create properly formatted ADK messages
from google.genai import types

# CORS middleware allows frontend (React) to call backend APIs
from fastapi.middleware.cors import CORSMiddleware

# Importing our custom ADK agent from agent.py
from agent import agent


# Create FastAPI app instance
app = FastAPI()


# -----------------------------
# CORS CONFIGURATION
# -----------------------------
# This allows frontend applications
# (React running on another port like localhost:5173)
# to communicate with this backend

app.add_middleware(
    CORSMiddleware,

    # Allow all frontend origins
    # (good for development)
    allow_origins=["https://email-agent-frontend-olive.vercel.app"],

    # Allow cookies/auth headers
    allow_credentials=True,

    # Allow all HTTP methods
    # GET, POST, PUT, DELETE etc.
    allow_methods=["*"],

    # Allow all headers
    allow_headers=["*"],
)


# -----------------------------
# SESSION MANAGEMENT
# -----------------------------
# Creates in-memory session storage
# Used to maintain conversation history/context

session_service = InMemorySessionService()


# -----------------------------
# RUNNER SETUP
# -----------------------------
# Runner connects:
# FastAPI -> ADK Agent

runner = Runner(

    # Name of application
    app_name="email_agent",

    # Our imported agent
    agent=agent,

    # Session storage service
    session_service=session_service,
)


# -----------------------------
# REQUEST BODY SCHEMA
# -----------------------------
# This defines expected JSON body format

# Example expected request:
# {
#   "message": "write a leave email"
# }

class ChatRequest(BaseModel):

    # User message from frontend
    message: str


# -----------------------------
# CHAT API ENDPOINT
# -----------------------------
# POST API:
# http://127.0.0.1:8000/chat

@app.post("/chat")
async def chat(req: ChatRequest):


    # -----------------------------
    # CREATE CHAT SESSION
    # -----------------------------
    # Session stores conversation context/history

    session = session_service.create_session(

        # App name should match Runner app_name
        app_name="email_agent",

        # Unique user id
        # In real apps this comes from auth/login system
        user_id="user1",
    )


    # -----------------------------
    # SEND MESSAGE TO AGENT
    # -----------------------------
    # runner.run_async() starts agent execution

    events = runner.run_async(

        # Current user id
        user_id="user1",

        # Current chat session id
        session_id=session.id,

        # Message being sent to AI agent
        new_message=types.Content(

            # Message role
            role="user",

            # Message content
            parts=[

                # Actual user text
                types.Part(text=req.message)
            ]
        ),
    )


    # -----------------------------
    # STORE FINAL AI RESPONSE
    # -----------------------------
    final_response = ""


    # -----------------------------
    # READ STREAMING EVENTS
    # -----------------------------
    # ADK returns response as events/stream

    async for event in events:

        # Ensure response content exists
        if event.content and event.content.parts:

            # Extract generated text
            final_response += event.content.parts[0].text


    # -----------------------------
    # SEND RESPONSE BACK TO FRONTEND
    # -----------------------------
    return {

        # Frontend receives:
        # {
        #   "response": "AI generated text"
        # }

        "response": json.loads(final_response)   # sending parsed data 
    }