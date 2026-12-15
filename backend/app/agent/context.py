from __future__ import annotations

from langchain_core.messages import AIMessage, BaseMessage, HumanMessage, SystemMessage

from app.agent.prompts import SYSTEM_PROMPT


def build_messages(*, history: list[dict[str, str]], user_message: str, max_messages: int = 20) -> list[BaseMessage]:
    """
    Build a bounded message list for the agent.
    history items: {"role": "user"|"assistant", "content": "..."}
    """
    msgs: list[BaseMessage] = [SystemMessage(content=SYSTEM_PROMPT)]
    trimmed = history[-max_messages:] if max_messages > 0 else history
    for item in trimmed:
        role = item.get("role")
        content = item.get("content", "")
        if not content:
            continue
        if role == "user":
            msgs.append(HumanMessage(content=content))
        elif role == "assistant":
            msgs.append(AIMessage(content=content))
    msgs.append(HumanMessage(content=user_message))
    return msgs
