import pickle
from typing import Optional

import mysql
import torch
import faiss
from langchain_community.chat_models import ChatOllama
from sympy.integrals.meijerint_doc import category

import State_store
from PIL import Image
from fastapi import FastAPI
from pydantic import BaseModel
from starlette.responses import FileResponse
from fastapi.middleware.cors import CORSMiddleware
from fastapi import File, UploadFile
from Rag.embeddings import preprocess, device, model
from State_store import matched_ids_store, uploaded_image_path, blip_text
from assistant_graph import app_graph
from graph import build_graph, State

import os
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"
UPLOAD_FOLDER = "uploads"
os.makedirs(UPLOAD_FOLDER, exist_ok=True)

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
index_path = os.path.join(BASE_DIR,"Rag", "product_images.index")
idmap_path = os.path.join(BASE_DIR, "Rag", "id_map.pkl")

index = faiss.read_index(index_path)


app=FastAPI()
graph=build_graph()

origins = [
    "http://localhost:3000",  # React local dev
    "http://127.0.0.1:3000",  # Alternate local
    "https://your-frontend-domain.com",  # Production frontend
]
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,          # Which origins are allowed
    allow_credentials=True,         # Cookies / Auth headers
    allow_methods=["*"],             # GET, POST, PUT, DELETE, etc.
    allow_headers=["*"],             # All headers
)


class QueryInput(BaseModel):
    question:str

conn = mysql.connector.connect(
    host="localhost",
    user="root",
    password="Root12#",
    database="lang"
)

@app.get("/images/{filename}")
def get_image(filename: str):
    file_path = f"C:/Users/tilak/Downloads/{filename}"
    return FileResponse(file_path)

@app.post("/ask")
async def ask_query(data:QueryInput):
    final_state=graph.invoke({
        "input_question":data.question
    })
    return {"result" : final_state["sql_result"]}



@app.get("/image/{image_id}")
async def get_image(image_id:int):
    cursor=conn.cursor()
    cursor.execute("SELECT image_url FROM products WHERE id=%s",(image_id,))
    row=cursor.fetchone()


    image_path=row[0]
    #print(image_path)


    return FileResponse(f"C:/Users/tilak/Downloads/{image_path}")


@app.post("/search_by_image")
async def search_similar(upload_img:UploadFile=File(...)):
    img=Image.open(upload_img.file).convert("RGB")
    # print(img)
    # text=blip(upload_img)
    # State_store.blip_text=text
    # print(text)
    # final_state = graph.invoke({
    #     "input_question": text
    # })
    #
    #
    # return{"matched_ids"}

    img_tensor=preprocess(img).unsqueeze(0).to(device)
    with torch.no_grad():
        query_vec = model.encode_image(img_tensor)
        query_vec = query_vec / query_vec.norm(dim=-1, keepdim=True)

    index=faiss.read_index(index_path)
    with open(idmap_path, "rb") as f:
        ids = pickle.load(f)

    D, I = index.search(query_vec.cpu().numpy().astype("float32"), k=2)
    matched_ids = []
    threshold=0.8
    for idx,score in zip(I[0],D[0]):

        if score <= threshold:
            matched_ids.append(ids[idx])

    print(f"matched ids:{matched_ids}")
    matched_ids_store.clear()
    matched_ids_store.extend(matched_ids)

    if not matched_ids:
        return{"matched_ids":[],
               "message":"No matches"}



    return {"matched_ids": matched_ids}


User_Memory={}

@app.get("/assistant")
def fashion_assistant(query:str,user_id:str='1'):

    if user_id not in User_Memory:
        User_Memory[user_id]={"chat_history":[]}




    category_fashion=State_store.store_cat
    initial_state={
        "chat_history":User_Memory[user_id]["chat_history"],
        "query": query,
        "category": category_fashion,
        "response": ""
    }
    result=app_graph.invoke(initial_state)
    User_Memory[user_id]["chat_history"] = result["chat_history"]

    return {

        "assistant": result["response"],
        "chat_history": result["chat_history"]
    }