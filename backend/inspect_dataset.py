import json
from pathlib import Path

#locate the project and dataset folders
project_root=Path(__file__).resolve().parents[1]
data_folder=project_root/'data'

#function to load json files
def load_json(filename):
    file_path=data_folder/filename
    
    with open(file_path,"r",encoding="utf-8") as file:
        return json.load(file)
    
#load datasets
restaurants=load_json("restaurants.json")
dishes=load_json("dishes.json")
intents=load_json("intents.json")

#display dataset
print("------------TWIGGY GENIE DATASET-------------")
print("total restaurants:",len(restaurants))
print("total dishes:",len(dishes))
print("total samle intents:",len(intents))

#display available cities
cities=sorted(set(restaurant["city"] for restaurant in restaurants))
print("\navailable cities:")
for city in cities:
    print("-",city)
    
#check restaurants ids
restaurant_ids={restaurant["id"] for restaurant in restaurants}

#find dishes with invalid restaurants ids
invalid_dishes=[
    dish for dish in dishes
    if dish["restaurant_id"] not in restaurant_ids
]    

print("\nDATA VALIDATION")
print("dishes with invalid restaurants ids:",len(invalid_dishes))

#display sample records
print("\nfirst restaurants:")
print(restaurants[0])

print("\nfirst dish:")
print(dishes[0])

print("\nDATASET INSPECTION COMPLETED")
