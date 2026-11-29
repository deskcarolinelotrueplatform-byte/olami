from datetime import datetime, timezone
from sqlalchemy import select, func
from database import session_scope
from models import SupportEnquiry, User


async def create_enquiry(telegram_user, message: str) -> str:
    async with session_scope() as session:
        enquiry = SupportEnquiry(
            user_telegram_id=telegram_user.id,
            username=telegram_user.username,
            customer_name=" ".join(part for part in [telegram_user.first_name, telegram_user.last_name] if part) or None,
            message=message.strip(),
        )
        session.add(enquiry)
        await session.flush()
        enquiry.reference = f"OL-{datetime.now(timezone.utc):%Y}-{enquiry.id:06d}"
        return enquiry.reference


async def get_enquiry(reference: str) -> SupportEnquiry | None:
    async with session_scope() as session:
        return await session.scalar(select(SupportEnquiry).where(SupportEnquiry.reference == reference))


async def mark_enquiry_replied(reference: str, reply: str) -> int | None:
    async with session_scope() as session:
        enquiry = await session.scalar(select(SupportEnquiry).where(SupportEnquiry.reference == reference))
        if enquiry is None:
            return None
        enquiry.status = "replied"
        enquiry.admin_reply = reply
        enquiry.replied_at = datetime.now(timezone.utc)
        return enquiry.user_telegram_id


async def get_basic_stats() -> dict[str, int]:
    async with session_scope() as session:
        users = int(await session.scalar(select(func.count()).select_from(User)) or 0)
        enquiries = int(await session.scalar(select(func.count()).select_from(SupportEnquiry)) or 0)
        pending = int(await session.scalar(select(func.count()).select_from(SupportEnquiry).where(SupportEnquiry.status == "pending")) or 0)
        return {"users": users, "enquiries": enquiries, "pending": pending}


async def get_all_user_ids() -> list[int]:
    async with session_scope() as session:
        result = await session.scalars(select(User.telegram_id).where(User.is_active.is_(True)))
        return list(result)
