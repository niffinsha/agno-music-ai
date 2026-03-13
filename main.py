import os
from fastapi import FastAPI, Depends, HTTPException
from pydantic import BaseModel
from sqlmodel import Session, select
from typing import List

# Internal imports (Ensure these files exist in your folder)
from config import settings
from database import engine, users, message

# Agno (formerly Phidata) imports
from agno.models.openrouter import OpenRouter
from agno.agent import Agent
from agno.team import Team
from agno.tools.spotify import SpotifyTools
from agno.tools.duckduckgo import DuckDuckGoTools

# 1. Setup Environment
os.environ['OPENROUTER_API_KEY'] = settings.OPENROUTER_API  # Agno usually looks for _KEY

app = FastAPI()

# 2. Configure Agno Agents
# Note: Spotify tokens expire every hour. Ensure yours is fresh!
spotify_access_token = "YOUR_SPOTIFY_ACCESS_TOKEN_HERE"

songs_agent = Agent(
    name='music',
    role='Expert Musician',
    description='You are a world-class musician. Find songs, search the web if missing, and provide lyrics.',
    model=OpenRouter(id='openrouter/free'),
    tools=[DuckDuckGoTools(), SpotifyTools(access_token=spotify_access_token)],
    instructions=['Always find the specific song referred to by the user.'],
    markdown=True
)

agent_team = Team(
    members=[songs_agent],
    model=OpenRouter(id='openrouter/free'),
    markdown=True
)

# 3. Database Dependency
def get_db():
    with Session(engine) as session:
        yield session

# 4. Pydantic Schemas
class UserSchema(BaseModel):
    username: str
    password: str

class ChatRequest(BaseModel):
    message: str

# 5. API Routes

@app.post("/register")
def register(user: UserSchema, db: Session = Depends(get_db)):
    existing_user = db.exec(select(users).where(users.username == user.username)).first()
    if existing_user:
        raise HTTPException(status_code=400, detail="Username already exists")
    
    new_user = users(username=user.username, password=user.password)
    db.add(new_user)
    db.commit()
    db.refresh(new_user)
    return {"message": "User registered successfully", "user_id": new_user.u_id}

@app.post("/{username}/chat")
def chat(username: str, request: ChatRequest, db: Session = Depends(get_db)):
    # A. Find User
    user = db.exec(select(users).where(users.username == username)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    # B. Load History from Database
    chat_history = db.exec(
        select(message)
        .where(message.u_id == user.u_id)
        .order_by(message.timestamp)
    ).all()
    
    # Format history for Agno (optional but recommended for context)
    # We use 'msg.content' from the database, NOT a non-existent 'response' variable
    formatted_history = []
    for msg in chat_history:
        formatted_history.append({"role": msg.role, "content": msg.content})

    # C. Get Response from Agno
    # We set stream=False because standard FastAPI JSON routes can't return generators easily
    # We pass the user message to the team
    run_response = agent_team.run(request.message, stream=False)
    
    # Extract the text content from the Agno RunResponse object
    ai_content = run_response.content

    # D. Save both messages to the Database
    # Save the human's message
    db.add(message(u_id=user.u_id, role="user", content=request.message))
    # Save the AI's actual answer (ai_content)
    db.add(message(u_id=user.u_id, role="assistant", content=ai_content))
    
    db.commit()

    return {"response": ai_content}