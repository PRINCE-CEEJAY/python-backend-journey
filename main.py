from fastapi import Depends, FastAPI, HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from fastapi_swagger_ui_theme import setup_swagger_ui_theme

from database import Base, engine, get_db
from models import ItemModel
from pydantic import BaseModel


# Pydantic Schemas for Request/Response Validation
class ItemCreate(BaseModel):
    name: str
    price: float
    description: str | None = None


class ItemResponse(ItemCreate):
    id: int

    class Config:
        from_attributes = True


app = FastAPI(title="FastAPI with PostgreSQL", docs_url=None)
setup_swagger_ui_theme(app, docs_path="/docs")


# For learning purposes, we auto-create tables on startup.
# (In a real production app, you would use Alembic migrations instead).
@app.on_event("startup")
async def startup():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)


# CREATE: Save an item to PostgreSQL
@app.post(
    "/items/",
    response_model=ItemResponse,
    status_code=status.HTTP_201_CREATED,
)
async def create_item(item: ItemCreate, db: AsyncSession = Depends(get_db)):
    # Convert Pydantic data into an SQLALchemy Database Model Instance
    db_item = ItemModel(**item.model_dump())

    db.add(db_item)
    await db.commit()
    await db.refresh(db_item)  # Fetches the auto-generated database ID

    return db_item


# READ: Fetch an item from PostgreSQL by ID
@app.get("/items/{item_id}", response_model=ItemResponse)
async def get_item(item_id: int, db: AsyncSession = Depends(get_db)):
    # Construct an async SQL query: SELECT * FROM items WHERE id = item_id
    query = select(ItemModel).where(ItemModel.id == item_id)
    result = await db.execute(query)
    db_item = result.scalar_one_or_none()

    if not db_item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Item not found"
        )

    return db_item
