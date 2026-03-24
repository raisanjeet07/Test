"""
Discussion room engine.

Manages multi-turn discussions where expert personas ask probing questions
about the user's topic/decision, building on previous conversation context.
"""

import json
import os
import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import Enum

from openai import AsyncOpenAI

from personas import Persona, get_all_personas, get_persona


class MessageRole(str, Enum):
    USER = "user"
    EXPERT = "expert"
    SYSTEM = "system"


@dataclass
class Message:
    id: str
    role: MessageRole
    content: str
    persona_id: str | None = None
    persona_name: str | None = None
    persona_avatar: str | None = None
    persona_color: str | None = None
    timestamp: str = ""

    def __post_init__(self):
        if not self.timestamp:
            self.timestamp = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "role": self.role.value,
            "content": self.content,
            "persona_id": self.persona_id,
            "persona_name": self.persona_name,
            "persona_avatar": self.persona_avatar,
            "persona_color": self.persona_color,
            "timestamp": self.timestamp,
        }


@dataclass
class Discussion:
    id: str
    topic: str
    messages: list[Message] = field(default_factory=list)
    active_personas: list[str] = field(default_factory=list)
    created_at: str = ""
    round_number: int = 0

    def __post_init__(self):
        if not self.created_at:
            self.created_at = datetime.now(timezone.utc).isoformat()

    def to_dict(self) -> dict:
        return {
            "id": self.id,
            "topic": self.topic,
            "messages": [m.to_dict() for m in self.messages],
            "active_personas": self.active_personas,
            "created_at": self.created_at,
            "round_number": self.round_number,
        }


discussions: dict[str, Discussion] = {}


def _build_conversation_history(discussion: Discussion, persona: Persona) -> list[dict]:
    """Build the OpenAI messages array for a persona, including full conversation context."""
    messages = [{"role": "system", "content": persona.system_prompt}]

    topic_context = (
        f"DISCUSSION TOPIC: {discussion.topic}\n\n"
        f"You are in a discussion room with these other experts: "
        f"{', '.join(p.name + ' (' + p.role + ')' for pid in discussion.active_personas if (p := get_persona(pid)) and p.id != persona.id)}\n"
        f"This is round {discussion.round_number} of the discussion.\n"
    )
    messages.append({"role": "system", "content": topic_context})

    for msg in discussion.messages:
        if msg.role == MessageRole.USER:
            messages.append({"role": "user", "content": msg.content})
        elif msg.role == MessageRole.EXPERT:
            if msg.persona_id == persona.id:
                messages.append({"role": "assistant", "content": msg.content})
            else:
                messages.append({
                    "role": "user",
                    "content": f"[{msg.persona_name} ({get_persona(msg.persona_id).role if get_persona(msg.persona_id) else 'Expert'})]: {msg.content}",
                })

    return messages


async def create_discussion(topic: str, persona_ids: list[str] | None = None) -> Discussion:
    """Start a new discussion with selected expert personas."""
    discussion_id = str(uuid.uuid4())

    if persona_ids:
        active = [pid for pid in persona_ids if get_persona(pid)]
    else:
        active = [p.id for p in get_all_personas()]

    discussion = Discussion(
        id=discussion_id,
        topic=topic,
        active_personas=active,
    )

    topic_msg = Message(
        id=str(uuid.uuid4()),
        role=MessageRole.USER,
        content=topic,
    )
    discussion.messages.append(topic_msg)
    discussions[discussion_id] = discussion

    return discussion


async def generate_expert_questions(
    discussion_id: str,
    responding_persona_ids: list[str] | None = None,
) -> list[Message]:
    """
    Have experts generate their next round of questions.
    Each expert sees the full conversation history and produces 1-2 probing questions.
    """
    discussion = discussions.get(discussion_id)
    if not discussion:
        raise ValueError(f"Discussion {discussion_id} not found")

    discussion.round_number += 1

    persona_ids = responding_persona_ids or discussion.active_personas
    client = AsyncOpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    new_messages: list[Message] = []

    import asyncio

    async def _generate_for_persona(persona_id: str) -> Message | None:
        persona = get_persona(persona_id)
        if not persona:
            return None

        conversation = _build_conversation_history(discussion, persona)

        round_instruction = ""
        if discussion.round_number == 1:
            round_instruction = (
                "This is the opening round. The user just presented their topic/decision. "
                "Ask your FIRST probing question — pick the most critical concern in your domain. "
                "Be specific to what they described. Do NOT give a generic question."
            )
        else:
            round_instruction = (
                f"This is round {discussion.round_number}. Review what's been discussed so far. "
                "Either: (a) dig deeper into something the user just answered, or "
                "(b) raise a NEW concern that hasn't been covered yet. "
                "Do NOT repeat any question already asked. Be specific and build on the conversation."
            )

        conversation.append({"role": "user", "content": f"[MODERATOR]: {round_instruction}"})

        try:
            response = await client.chat.completions.create(
                model=os.getenv("OPENAI_MODEL", "gpt-4o-mini"),
                messages=conversation,
                temperature=0.8,
                max_tokens=300,
            )

            content = response.choices[0].message.content or ""

            msg = Message(
                id=str(uuid.uuid4()),
                role=MessageRole.EXPERT,
                content=content.strip(),
                persona_id=persona.id,
                persona_name=persona.name,
                persona_avatar=persona.avatar,
                persona_color=persona.color,
            )
            return msg
        except Exception as e:
            msg = Message(
                id=str(uuid.uuid4()),
                role=MessageRole.EXPERT,
                content=f"[Unable to generate response: {str(e)}]",
                persona_id=persona.id,
                persona_name=persona.name,
                persona_avatar=persona.avatar,
                persona_color=persona.color,
            )
            return msg

    tasks = [_generate_for_persona(pid) for pid in persona_ids]
    results = await asyncio.gather(*tasks)

    for result in results:
        if result:
            new_messages.append(result)
            discussion.messages.append(result)

    return new_messages


async def add_user_response(discussion_id: str, content: str) -> Message:
    """Add the user's response to expert questions."""
    discussion = discussions.get(discussion_id)
    if not discussion:
        raise ValueError(f"Discussion {discussion_id} not found")

    msg = Message(
        id=str(uuid.uuid4()),
        role=MessageRole.USER,
        content=content,
    )
    discussion.messages.append(msg)
    return msg


def get_discussion(discussion_id: str) -> Discussion | None:
    return discussions.get(discussion_id)


def list_discussions() -> list[dict]:
    return [
        {"id": d.id, "topic": d.topic, "created_at": d.created_at, "rounds": d.round_number}
        for d in discussions.values()
    ]
