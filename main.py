# def trashed():
#     from fastapi import FastAPI
#     from pydantic import BaseModel
#     from fastapi_swagger_ui_theme import setup_swagger_ui_theme
#     import requests


#     def fetch_products():
#         try:
#             response = requests.get("https://fakestoreapi.com/products")
#             return response.json()
#         except requests.exceptions.RequestException as e:
#             print(f"Error while fetching data {e}")


#     # setup dark theme
#     app = FastAPI(title="My first FASTAPI Project", docs_url=None)
#     setup_swagger_ui_theme(app, docs_path="/docs")


#     class Item(BaseModel):
#         name: str
#         price: float
#         description: str | None = None


#     # Fakestore api products type hints
#     class TypedRating(BaseModel):
#         rate: float
#         count: int


#     class Product(BaseModel):
#         id: int
#         title: str
#         price: float
#         description: str
#         category: str
#         image: str
#         rating: TypedRating


#     api_products: list[Product] = fetch_products()

#     data = {
#         0: {
#             "name": "Standing Fan",
#             "price": 300,
#             "description": "This is a description of the item",
#         },
#         1: {
#             "name": "Radio",
#             "price": 500,
#             "description": "Listen to how Tinubu is rulling us",
#         },
#         2: {"name": "TV", "price": 6200, "description": "Watch any program live"},
#     }


#     @app.get("/")
#     async def home():
#         return {"message": "Welcome to my API homepage"}


#     @app.get("/item/{item_id}")
#     async def get_item(item_id: int):
#         if item_id in data.keys():
#             item = data[item_id]
#             return {"status": "success", "data": item}
#         return {"status": "Invalid id"}


#     @app.post("/item/")
#     async def create_item(item: Item):
#         return {"status": "success", "data": item}


#     # FAKSTORE API ROUTES
#     @app.get("/products/")
#     async def get_products():
#         return {"data": api_products}


#     @app.get("/products/{id}")
#     async def get_product_by_id(id: int):
#         try:
#             requested = api_products[id - 1]
#             if requested:
#                 return {"data": requested}
#         except IndexError:
#             return {"data": "product with the given id does not exist"}
from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, status
from fastapi_swagger_ui_theme import setup_swagger_ui_theme
import httpx
from pydantic import BaseModel


# --- 1. Pydantic Schemas ---
class Item(BaseModel):
    name: str
    price: float
    description: str | None = None


class TypedRating(BaseModel):
    rate: float
    count: int


class Product(BaseModel):
    id: int
    title: str
    price: float
    description: str
    category: str
    image: str
    rating: TypedRating


# --- 2. State & Lifespan Management ---
# We store global in-memory state in a dictionary or inside app.state
db_state = {
    "api_products": [],
    "local_items": {
        0: {
            "name": "Standing Fan",
            "price": 300,
            "description": "This is a description",
        },
        1: {"name": "Radio", "price": 500, "description": "Listen to the news"},
        2: {"name": "TV", "price": 6200, "description": "Watch any program live"},
    },
}


# The correct way to handle data fetching on application startup asynchronously
@asynccontextmanager
async def lifespan(app: FastAPI):
    # This runs when the server starts
    async with httpx.AsyncClient() as client:
        try:
            response = await client.get("https://fakestoreapi.com/products")
            response.raise_for_status()
            # Parse directly into Pydantic models for type safety
            db_state["api_products"] = [Product(**p) for p in response.json()]
        except Exception as e:
            print(f"Failed to bootstrap data on startup: {e}")
            db_state["api_products"] = []
    yield
    # Code here runs when the server shuts down (e.g., closing DB connections)


# --- 3. App Initialization ---
app = FastAPI(title="My First FastAPI Project", docs_url=None, lifespan=lifespan)
setup_swagger_ui_theme(app, docs_path="/docs")


# --- 4. Endpoints ---
@app.get("/")
async def home():
    return {"message": "Welcome to my API homepage"}


@app.get("/items/{item_id}")
async def get_item(item_id: int):
    # Use explicit 404 HTTP exceptions instead of custom "Invalid id" strings
    item = db_state["local_items"].get(item_id)
    if not item:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND, detail="Item not found"
        )
    return {"status": "success", "data": item}


@app.post("/items/", status_code=status.HTTP_201_CREATED)
async def create_item(item: Item):
    # Dynamically append to local state
    new_id = max(db_state["local_items"].keys()) + 1
    db_state["local_items"][new_id] = item.model_dump()
    return {"status": "success", "id": new_id, "data": item}


@app.get("/products/", response_model=list[Product])
async def get_products():
    return db_state["api_products"]


@app.get("/products/{product_id}", response_model=Product)
async def get_product_by_id(product_id: int):
    # Search correctly by matching ID field, not array index
    product = next((p for p in db_state["api_products"] if p.id == product_id), None)
    if not product:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Product with id {product_id} does not exist",
        )
    return product
