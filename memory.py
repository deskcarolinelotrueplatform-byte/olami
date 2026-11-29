from sqlalchemy import select, delete, func
from database import session_scope
from models import User, ConversationMessage


async def save_user_message(telegram_user, role: str, content: str) -> None:
    async with session_scope() as session:
        user = await session.scalar(select(User).where(User.telegram_id == telegram_user.id))
        if user is None:
            user = User(
                telegram_id=telegram_user.id,
                username=telegram_user.username,
                first_name=telegram_user.first_name,
                last_name=telegram_user.last_name,
            )
            session.add(user)
            await session.flush()
        session.add(ConversationMessage(user_id=user.id, role=role, content=content))


async def get_conversation_history(telegram_id: int, limit: int) -> list[dict[str, str]]:
    async with session_scope() as session:
        user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
        if user is None:
            return []
        result = await session.scalars(
            select(ConversationMessage)
            .where(ConversationMessage.user_id == user.id)
            .order_by(ConversationMessage.created_at.desc(), ConversationMessage.id.desc())
            .limit(limit)
        )
        rows = list(result)
        rows.reverse()
        return [{"role": row.role, "content": row.content} for row in rows]


async def clear_conversation_history(telegram_id: int) -> int:
    async with session_scope() as session:
        user = await session.scalar(select(User).where(User.telegram_id == telegram_id))
        if user is None:
            return 0
        count = await session.scalar(
            select(func.count()).select_from(ConversationMessage).where(ConversationMessage.user_id == user.id)
        )
        await session.execute(delete(ConversationMessage).where(ConversationMessage.user_id == user.id))
        return int(count or 0)
