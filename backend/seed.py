"""Seed script: idempotent, safe to re-run."""
import asyncio
from datetime import datetime, timezone, timedelta
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine, async_sessionmaker
from sqlalchemy import select
import sys, os

sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from app.models import Base, User, Order, UserRole, OrderStatus
from app.security import hash_password
from app.config import get_settings

settings = get_settings()
engine = create_async_engine(settings.DATABASE_URL, echo=False)
Session = async_sessionmaker(engine, class_=AsyncSession, expire_on_commit=False)

NOW = datetime.now(timezone.utc).replace(tzinfo=None)

USERS = [
    {"name": "Admin User", "email": "admin@support.com", "password": "Admin@123", "role": UserRole.admin},
    {"name": "Agent Alice", "email": "agent@support.com", "password": "Agent@123", "role": UserRole.agent},
    {"name": "Customer One", "email": "customer1@example.com", "password": "Cust@1234", "role": UserRole.customer},
    {"name": "Customer Two", "email": "customer2@example.com", "password": "Cust@1234", "role": UserRole.customer},
    {"name": "Customer Three", "email": "customer3@example.com", "password": "Cust@1234", "role": UserRole.customer},
]


async def seed():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    async with Session() as db:
        user_map = {}
        for u in USERS:
            res = await db.execute(select(User).where(User.email == u["email"]))
            existing = res.scalar_one_or_none()
            if existing:
                user_map[u["email"]] = existing
            else:
                obj = User(name=u["name"], email=u["email"], password_hash=hash_password(u["password"]), role=u["role"])
                db.add(obj)
                await db.flush()
                user_map[u["email"]] = obj
        await db.commit()

        c1 = user_map["customer1@example.com"]
        c2 = user_map["customer2@example.com"]
        c3 = user_map["customer3@example.com"]

        ORDERS = [
            # delivered within window, amount < 5000
            {"customer_id": c1.id, "status": OrderStatus.delivered, "delivery_date": NOW - timedelta(days=3),
             "total_amount": 1500.0, "category": "Electronics", "items": [{"name": "USB Cable", "qty": 1}]},
            # delivered within window, amount > 5000
            {"customer_id": c1.id, "status": OrderStatus.delivered, "delivery_date": NOW - timedelta(days=2),
             "total_amount": 8000.0, "category": "Electronics", "items": [{"name": "Headphones", "qty": 1}]},
            # delivered outside window (expired)
            {"customer_id": c1.id, "status": OrderStatus.delivered, "delivery_date": NOW - timedelta(days=15),
             "total_amount": 2000.0, "category": "Clothing", "items": [{"name": "T-Shirt", "qty": 2}]},
            # not yet delivered
            {"customer_id": c1.id, "status": OrderStatus.shipped, "delivery_date": None,
             "total_amount": 3000.0, "category": "Books", "items": [{"name": "Python Cookbook", "qty": 1}]},
            # already refunded (will get refund record)
            {"customer_id": c1.id, "status": OrderStatus.delivered, "delivery_date": NOW - timedelta(days=1),
             "total_amount": 500.0, "category": "Accessories", "items": [{"name": "Phone Cover", "qty": 1}]},
            # belongs to customer2 (access control)
            {"customer_id": c2.id, "status": OrderStatus.delivered, "delivery_date": NOW - timedelta(days=1),
             "total_amount": 1200.0, "category": "Electronics", "items": [{"name": "Keyboard", "qty": 1}]},
            # more orders for c2 and c3
            {"customer_id": c2.id, "status": OrderStatus.pending, "delivery_date": None,
             "total_amount": 450.0, "category": "Food", "items": [{"name": "Spice Set", "qty": 3}]},
            {"customer_id": c2.id, "status": OrderStatus.delivered, "delivery_date": NOW - timedelta(days=5),
             "total_amount": 6500.0, "category": "Furniture", "items": [{"name": "Office Chair", "qty": 1}]},
            {"customer_id": c3.id, "status": OrderStatus.delivered, "delivery_date": NOW - timedelta(days=4),
             "total_amount": 999.0, "category": "Books", "items": [{"name": "Design Patterns", "qty": 1}]},
            {"customer_id": c3.id, "status": OrderStatus.cancelled, "delivery_date": None,
             "total_amount": 350.0, "category": "Accessories", "items": [{"name": "Watch Strap", "qty": 1}]},
            {"customer_id": c3.id, "status": OrderStatus.delivered, "delivery_date": NOW - timedelta(days=6),
             "total_amount": 2200.0, "category": "Clothing", "items": [{"name": "Winter Jacket", "qty": 1}]},
            {"customer_id": c1.id, "status": OrderStatus.delivered, "delivery_date": NOW - timedelta(days=1),
             "total_amount": 750.0, "category": "Electronics", "items": [{"name": "Power Bank", "qty": 1}]},
        ]

        order_objs = []
        res = await db.execute(select(Order).where(Order.customer_id.in_([c1.id, c2.id, c3.id])))
        if not res.scalars().all():
            for o in ORDERS:
                obj = Order(**o)
                db.add(obj)
                order_objs.append(obj)
            await db.commit()
            for o in order_objs:
                await db.refresh(o)

        print("Seed complete.")


if __name__ == "__main__":
    asyncio.run(seed())
