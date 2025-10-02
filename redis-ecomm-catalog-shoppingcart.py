import os
import redis
import json
import hashlib
import numpy as np
from openai import AzureOpenAI

from azure.identity import DefaultAzureCredential
from redis_entraid.cred_provider import create_from_default_azure_credential
from dotenv import load_dotenv
os.chdir(os.path.dirname(os.path.abspath(__file__)))
load_dotenv(override=True)

# ---------- Azure Redis Setup ----------
redis_host = os.getenv("AZURE_REDIS_HOST")
redis_port = int(os.getenv("AZURE_REDIS_PORT", "10000"))

credential_provider = create_from_default_azure_credential(
    ("https://redis.azure.com/.default",),
)

redis_client = redis.Redis(
    host=redis_host,
    port=redis_port,
    ssl=True,
    decode_responses=True,
    credential_provider=credential_provider,
)

 
# ---------- Product Catalog Setup ----------
def seed_products():
    products = {
        1: {"name": "Laptop", "price": 999.99, "stock": 10},
        2: {"name": "Phone", "price": 599.99, "stock": 25},
        3: {"name": "Headphones", "price": 199.99, "stock": 50},
        4: {"name": "Keyboard", "price": 49.99, "stock": 100},
    }
    for pid, data in products.items():
        redis_client.hset(f"product:{pid}", mapping=data)
    print("Seeded products.")

def list_products():
    keys = redis_client.keys("product:*")
    catalog = []
    for k in keys:
        data = redis_client.hgetall(k)
        pid = k.split(":")[1]
        catalog.append({"id": pid, **data})
    return catalog

# ---------- Cart Operations ----------
def add_to_cart(user_id, product_id, quantity):
    stock = int(redis_client.hget(f"product:{product_id}", "stock"))
    if stock < quantity:
        print("Not enough stock available!")
        return
    redis_client.hincrby(f"cart:{user_id}", product_id, quantity)
    print(f"Added {quantity} of product {product_id} to cart {user_id}.")

def view_cart(user_id):
    cart_key = f"cart:{user_id}"
    items = redis_client.hgetall(cart_key)
    if not items:
        return {"items": [], "total": 0.0}
    total = 0.0
    details = []
    for pid, qty in items.items():
        prod = redis_client.hgetall(f"product:{pid}")
        price = float(prod["price"])
        subtotal = price * int(qty)
        total += subtotal
        details.append({
            "id": pid,
            "name": prod["name"],
            "qty": int(qty),
            "price": price,
            "subtotal": subtotal
        })
    return {"items": details, "total": total}

def checkout(user_id):
    cart_key = f"cart:{user_id}"
    items = redis_client.hgetall(cart_key)
    if not items:
        print("Cart is empty. Nothing to checkout.")
        return
    for pid, qty in items.items():
        qty = int(qty)
        redis_client.hincrby(f"product:{pid}", "stock", -qty)
    redis_client.delete(cart_key)
    print(f"Checkout complete for user {user_id}.")

# ---------- Menu Simulation ----------
def shopping_menu():
    user = "user123"
    seed_products()

    while True:
        print("\n--- Shopping Menu ---")
        print("1. List Catalog")
        print("2. Add to Cart")
        print("3. View Cart")
        print("4. Checkout")
        print("5. Exit")

        choice = input("Choose an option: ")

        if choice == "1":
            catalog = list_products()
            print("\nAvailable Products:")
            for p in catalog:
                print(f"ID: {p['id']} | {p['name']} | ${p['price']} | Stock: {p['stock']}")

        elif choice == "2":
            pid = input("Enter Product ID: ")
            qty = int(input("Enter quantity: "))
            add_to_cart(user, pid, qty)

        elif choice == "3":
            cart = view_cart(user)
            print("\nYour Cart:")
            if not cart["items"]:
                print("Cart is empty.")
            else:
                for item in cart["items"]:
                    print(f"{item['qty']}x {item['name']} @ ${item['price']} = ${item['subtotal']}")
                print(f"Total: ${cart['total']}")

        elif choice == "4":
            checkout(user)

        elif choice == "5":
            print("Goodbye!")
            break
        else:
            print("Invalid choice. Try again.")

# ---------- Run Demo ----------
if __name__ == "__main__":
    shopping_menu()
