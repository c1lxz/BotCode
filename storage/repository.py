from datetime import datetime, timedelta

from sqlalchemy import func, select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from domain.models import Request, User


async def upsert_user(session: AsyncSession, tg_id: int, username: str | None) -> User:
    user = await session.scalar(select(User).where(User.user_id == tg_id))
    if user:
        if username and user.username != username:
            user.username = username
            await session.commit()
        return user

    user = User(user_id=tg_id, username=username)
    session.add(user)
    await session.commit()
    await session.refresh(user)
    return user


async def add_request(
    session: AsyncSession,
    user_id: int,
    mode: str,
    code: str,
    response: str,
    language: str | None,
    tokens: int | None,
    latency_ms: int | None,
) -> Request:
    req = Request(
        user_id=user_id,
        mode=mode,
        code=code,
        response=response,
        language=language,
        code_len=len(code),
        response_len=len(response),
        tokens=tokens,
        latency_ms=latency_ms,
    )
    session.add(req)
    await session.commit()
    await session.refresh(req)
    return req


async def cleanup_history(session: AsyncSession, user_id: int, keep: int) -> None:
    subq = (
        select(Request.id)
        .where(Request.user_id == user_id)
        .order_by(Request.created_at.desc())
        .offset(keep)
    )
    await session.execute(delete(Request).where(Request.id.in_(subq)))
    await session.commit()


async def get_profile_stats(session: AsyncSession, user_id: int) -> dict:
    now = datetime.utcnow()
    day_ago = now - timedelta(days=1)
    week_ago = now - timedelta(days=7)

    total = await session.scalar(
        select(func.count()).where(Request.user_id == user_id)
    )
    last_24h = await session.scalar(
        select(func.count())
        .where(Request.user_id == user_id)
        .where(Request.created_at >= day_ago)
    )
    last_7d = await session.scalar(
        select(func.count())
        .where(Request.user_id == user_id)
        .where(Request.created_at >= week_ago)
    )
    avg_len = await session.scalar(
        select(func.avg(Request.code_len)).where(Request.user_id == user_id)
    )
    top_mode = await session.scalar(
        select(Request.mode)
        .where(Request.user_id == user_id)
        .group_by(Request.mode)
        .order_by(func.count().desc())
        .limit(1)
    )
    top_lang = await session.scalar(
        select(Request.language)
        .where(Request.user_id == user_id)
        .where(Request.language.is_not(None))
        .group_by(Request.language)
        .order_by(func.count().desc())
        .limit(1)
    )
    max_code = await session.scalar(
        select(func.max(Request.code_len)).where(Request.user_id == user_id)
    )
    avg_latency = await session.scalar(
        select(func.avg(Request.latency_ms)).where(Request.user_id == user_id)
    )

    return {
        "total": total or 0,
        "last_24h": last_24h or 0,
        "last_7d": last_7d or 0,
        "avg_len": int(avg_len) if avg_len else 0,
        "top_mode": top_mode or "—",
        "top_lang": top_lang or "—",
        "max_code": int(max_code) if max_code else 0,
        "avg_latency": int(avg_latency) if avg_latency else 0,
    }


async def get_history_page(session: AsyncSession, user_id: int, limit: int, offset: int) -> list[Request]:
    result = await session.scalars(
        select(Request)
        .where(Request.user_id == user_id)
        .order_by(Request.created_at.desc())
        .offset(offset)
        .limit(limit)
    )
    return list(result)


async def get_request_by_id(session: AsyncSession, user_id: int, req_id: int) -> Request | None:
    return await session.scalar(
        select(Request).where(Request.user_id == user_id, Request.id == req_id)
    )


async def get_history_count(session: AsyncSession, user_id: int) -> int:
    return await session.scalar(
        select(func.count()).where(Request.user_id == user_id)
    ) or 0
