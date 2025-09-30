import os
from pymongo import MongoClient
from faker import Faker
from datetime import datetime, timedelta
import random

# --- Configuration ---
# IMPORTANT: Replace with your MongoDB Atlas connection string
# and the credentials you created in the Atlas UI.
MONGO_URI = "mongodb+srv://clofast:4yGdDilByRg48xYW@cluster0.fslscxb.mongodb.net/?retryWrites=true&w=majority&appName=Cluster0"
DB_NAME = "salesDB"
COLLECTION_NAME = "transactions"
NUM_RECORDS = 500  # Number of mock records to generate

# --- Initialize Faker for generating mock data ---
fake = Faker()

# --- Pre-defined lists for realistic data ---
product_categories = ["Electronics", "Clothing", "Home & Kitchen", "Books", "Toys & Games", "Sports & Outdoors"]
regions = ["North", "South", "East", "West"]
products = {
    "Electronics": ["Laptop", "Smartphone", "Headphones", "Smart Watch"],
    "Clothing": ["T-Shirt", "Jeans", "Jacket", "Sneakers"],
    "Home & Kitchen": ["Coffee Maker", "Blender", "Toaster", "Cookware Set"],
    "Books": ["Fiction Novel", "Science Journal", "Cookbook", "History Book"],
    "Toys & Games": ["Board Game", "Action Figure", "Lego Set", "Puzzle"],
    "Sports & Outdoors": ["Yoga Mat", "Dumbbells", "Hiking Backpack", "Tent"],
}


def generate_mock_sales_data(num_records):
    """Generates a list of mock sales transaction documents."""
    sales_data = []
    print(f"Generating {num_records} mock records...")
    for i in range(num_records):
        category = random.choice(product_categories)
        product_name = random.choice(products[category])
        quantity = random.randint(1, 5)
        price = round(random.uniform(15.50, 499.99), 2)
        
        transaction = {
            "transaction_id": fake.uuid4(),
            "product_name": product_name,
            "category": category,
            "quantity": quantity,
            "price_per_item": price,
            "total_sale": round(quantity * price, 2),
            "transaction_date": fake.date_time_between(start_date="-2y", end_date="now"),
            "region": random.choice(regions),
            "customer_id": fake.ean(length=8)
        }
        sales_data.append(transaction)
        # Simple progress indicator
        if (i + 1) % 100 == 0:
            print(f"  ...generated {i + 1}/{num_records}")
            
    return sales_data


def main():
    """Connects to MongoDB and inserts the generated mock data."""
    print("--- Mock Data Generation for MongoDB ---")
    
    # --- Input Validation ---
    if "<username>" in MONGO_URI or "<password>" in MONGO_URI:
        print("\nERROR: Please update the MONGO_URI in the script with your actual credentials.")
        return

    try:
        # --- Connect to the database ---
        print(f"Connecting to MongoDB Atlas...")
        client = MongoClient(MONGO_URI)
        db = client[DB_NAME]
        collection = db[COLLECTION_NAME]
        
        # --- Check if collection already has data ---
        if collection.count_documents({}) > 0:
            print(f"Collection '{COLLECTION_NAME}' already contains data. Deleting existing documents.")
            collection.delete_many({})

        # --- Generate and insert data ---
        mock_data = generate_mock_sales_data(NUM_RECORDS)
        print(f"Inserting {len(mock_data)} records into '{DB_NAME}.{COLLECTION_NAME}'...")
        collection.insert_many(mock_data)
        
        print("\nSUCCESS: Mock data has been successfully generated and inserted into MongoDB.")

    except Exception as e:
        print(f"\nAn error occurred: {e}")
    finally:
        if 'client' in locals():
            client.close()
            print("MongoDB connection closed.")


if __name__ == "__main__":
    main()
