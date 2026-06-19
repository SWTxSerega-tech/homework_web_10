import os
import json
from pymongo import MongoClient
from dotenv import load_dotenv

load_dotenv()

def run_mongo_migration():
    client = MongoClient("mongodb://localhost:27017/")
    db = client["mongo_quotes_db"]
    authors_col = db["authors"]
    quotes_col = db["quotes"]

    print("Початок міграції MongoDB...")

    authors_file = "authors.json"
    if os.path.exists(authors_file):
        with open(authors_file, "r", encoding="utf-8") as f:
            authors_data = json.load(f)
            for author in authors_data:
                authors_col.update_one(
                    {"fullname": author["fullname"]},
                    {"$set": author},
                    upsert=True
                )
        print("Успішно мігровано авторів.")
    else:
        print(f"Помилка: Файл {authors_file} не знайдено в корені проєкту!")

    quotes_file = "qoutes.json"
    if os.path.exists(quotes_file):
        with open(quotes_file, "r", encoding="utf-8") as f:
            quotes_data = json.load(f)
            for q in quotes_data:
                author_doc = authors_col.find_one({"fullname": q["author"]})
                if author_doc:
                    author_reference = author_doc["_id"]
                else:
                    author_reference = q["author"]

                quotes_col.update_one(
                    {"quote": q["quote"]},
                    {"$set": {
                        "quote": q["quote"],
                        "tags": q["tags"],
                        "author": author_reference
                    }},
                    upsert=True
                )
        print("Успішно мігровано цитати з прив'язкою до ID авторів.")
    else:
        print(f"Помилка: Файл {quotes_file} не знайдено в корені проєкту!")

    print("Міграція MongoDB завершена успішно!")

if __name__ == "__main__":
    run_mongo_migration()