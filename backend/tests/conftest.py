"""Shared pytest fixtures using SQLite in-memory."""
import asyncio
import pytest
import pytest_asyncio
from datetime import datetime, timezone, timedelta
from httpx import AsyncClient, ASGITransport
from sqlalchemy.ext.asyncio import create_async_engine, AsyncSession, async_sessionmaker

from app.main import app
from app.db import Base, get_db
from app.models import User, Order, Ticket, Message, Refund, UserRole, OrderStatus, RefundStatus
from app.security import hash_password

TEST_DB_URL = "sqlite+aiosqlite:///:memory:"
engine = create_async_engine(TEST_DB_URL, connect_args={"check_same_thread": False})
TestSession = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)


async def override_get_db():
    async with TestSession() as session:
        yield session


app.dependency_overrides[get_db] = override_get_db


@pytest_asyncio.fixture(scope="function", autouse=True)
async def setup_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)
    yield


@pytest_asyncio.fixture
async def db_session():
    async with TestSession() as session:
        yield session


@pytest_asyncio.fixture
async def client():
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as c:
        yield c


NOW = datetime.now(timezone.utc)


async def _create_user(db, name, email, password, role=UserRole.customer):
    u = User(name=name, email=email, password_hash=hash_password(password), role=role)
    db.add(u)
    await db.commit()
    await db.refresh(u)
    return u


async def _login(client, email, password):
    r = await client.post("/auth/login", json={"email": email, "password": password})
    return r.json()["access_token"]


async def _create_order(db, customer_id, status=OrderStatus.delivered,
                        delivery_date=None, total_amount=1000.0, category="Electronics"):
    if delivery_date is None and status == OrderStatus.delivered:
        delivery_date = NOW - timedelta(days=2)
    o = Order(
        customer_id=customer_id, status=status, delivery_date=delivery_date,
        total_amount=total_amount, category=category, items=[]
    )
    db.add(o)
    await db.commit()
    await db.refresh(o)
    return o


async def _create_ticket(db, customer_id, order_id=None):
    t = Ticket(
        customer_id=customer_id, order_id=order_id,
        subject="Test issue", description="Test description", category="Electronics"
    )
    db.add(t)
    await db.commit()
    await db.refresh(t)
    return t
