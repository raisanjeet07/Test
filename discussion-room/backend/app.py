"""
Discussion Room API.

FastAPI application that powers the interactive expert discussion room
where AI personas ask probing, expert-level questions about user decisions.
"""

import os

from dotenv import load_dotenv
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel

from discussion import (
    add_user_response,
    create_discussion,
    generate_expert_questions,
    get_discussion,
    list_discussions,
)
from personas import get_all_personas, get_persona

load_dotenv()

app = FastAPI(title="Discussion Room", version="1.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class CreateDiscussionRequest(BaseModel):
    topic: str
    persona_ids: list[str] | None = None


class UserResponseRequest(BaseModel):
    content: str


class GenerateQuestionsRequest(BaseModel):
    persona_ids: list[str] | None = None


@app.get("/api/personas")
async def api_get_personas():
    personas = get_all_personas()
    return [
        {
            "id": p.id,
            "name": p.name,
            "role": p.role,
            "avatar": p.avatar,
            "color": p.color,
            "domains": p.domains,
            "follow_up_style": p.follow_up_style,
        }
        for p in personas
    ]


@app.post("/api/discussions")
async def api_create_discussion(req: CreateDiscussionRequest):
    if not req.topic.strip():
        raise HTTPException(status_code=400, detail="Topic cannot be empty")

    discussion = await create_discussion(req.topic, req.persona_ids)

    questions = await generate_expert_questions(discussion.id)

    return {
        "discussion": discussion.to_dict(),
        "initial_questions": [q.to_dict() for q in questions],
    }


@app.get("/api/discussions")
async def api_list_discussions():
    return list_discussions()


@app.get("/api/discussions/{discussion_id}")
async def api_get_discussion(discussion_id: str):
    discussion = get_discussion(discussion_id)
    if not discussion:
        raise HTTPException(status_code=404, detail="Discussion not found")
    return discussion.to_dict()


@app.post("/api/discussions/{discussion_id}/respond")
async def api_user_respond(discussion_id: str, req: UserResponseRequest):
    if not req.content.strip():
        raise HTTPException(status_code=400, detail="Response cannot be empty")

    discussion = get_discussion(discussion_id)
    if not discussion:
        raise HTTPException(status_code=404, detail="Discussion not found")

    user_msg = await add_user_response(discussion_id, req.content)

    expert_questions = await generate_expert_questions(discussion_id)

    return {
        "user_message": user_msg.to_dict(),
        "expert_questions": [q.to_dict() for q in expert_questions],
        "round_number": discussion.round_number,
    }


@app.post("/api/discussions/{discussion_id}/ask-specific")
async def api_ask_specific_expert(discussion_id: str, req: GenerateQuestionsRequest):
    """Ask specific experts to weigh in (useful for getting a particular persona's take)."""
    discussion = get_discussion(discussion_id)
    if not discussion:
        raise HTTPException(status_code=404, detail="Discussion not found")

    questions = await generate_expert_questions(discussion_id, req.persona_ids)

    return {
        "expert_questions": [q.to_dict() for q in questions],
        "round_number": discussion.round_number,
    }


FRONTEND_DIR = os.path.join(os.path.dirname(__file__), "..", "frontend")


@app.get("/")
async def serve_index():
    return FileResponse(os.path.join(FRONTEND_DIR, "index.html"))


app.mount("/static", StaticFiles(directory=FRONTEND_DIR), name="static")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(app, host="0.0.0.0", port=8000)
