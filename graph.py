import re
from typing import TypedDict, Optional
from langgraph.graph import StateGraph
import mysql.connector
from langchain_community.chat_models import ChatOllama

import State_store
from State_store import matched_ids_store


llm = ChatOllama(model="llama3")


class State(TypedDict):
        input_question: str
        generated_sql: str
        sql_result: str
        error: str
        match:list[int]
        last_category:str
        max_price:Optional[int]




def detect_intent(state: State):
    question = state['input_question'].lower()
    # print("Detect")

    # if any(word in State_store.blip_text for word in ["t - shirt","jeans","yellow","shirt"]):
    #     print("in Blip")
    #     return{"next":"find_blip"}

    if any(word in question for word in ["matching", "with",]):
        return {"next": "find_matching_products"}


    if any(word in question for word in ["accessories","accessory",]):
        return {"next":"find_accessories"}

    match = re.search(r"(?:below|under|less than)\s*(\d+)", question)
    if match:
        # print("In-Match")
        price_limit=int(match.group(1))
        # print(f"price_limit:{price_limit}")

        return {"next":"generate_sql","max_price":price_limit}



    else:
        return {"next": "generate_sql"}



# def find_blip(state:State):
#     sql=f"SELECT * FROM PRODUCTS WHERE CATEGORY='tshirt' LIMIT 3"
#     print(sql)
#     return {"generated_sql":sql}




def store_matches(state:State) -> State:
    matched_ids=matched_ids_store
    state["match"] = matched_ids
    # print(state["match"])
    return {"match": matched_ids }

def fetch_category(state:State):
    ids=state["match"]
    if not ids:
        return {"last_category": None}

    placeholders=",".join(["%s"]*len(ids))
    sql=f"SELECT DISTINCT category FROM products WHERE id IN ({placeholders})"

    conn = mysql.connector.connect(
        host="localhost",
        user="root",
        password="Root12#",
        database="lang"
    )
    curr = conn.cursor()
    curr.execute(sql, tuple(ids))
    result = curr.fetchone()
    curr.close()
    conn.close()

    state["last_category"]=result[0]
    print(f"category is {state["last_category"]}")

    return {"last_category": result[0] if result else None}

def find_matching_products(state:State):
    # print("In Finding")
    category_map={
        "tshirt":"jeans",
        "jeans":"tshirt"
    }

    match_cat=category_map.get(state.get("last_category",""),"")
    sql = f"SELECT * FROM products WHERE category='{match_cat}' LIMIT 2"
    # print(f"Matching_sql:{sql}")
    return {"generated_sql": sql}

def find_accessories(state:State):
    sql=f"SELECT * FROM PRODUCTS WHERE CATEGORY='accessories' LIMIT 3"
    return {"generated_sql":sql}

# Sql Agents
def generate_sql(state:dict):

    prompt=(
    f"You are a SQL generator. "
    f"From this request: '{state['input_question']}', output only the MySQL query. "
    f"Do not add any explanations or formatting. Just return valid SQL only."


    )
    query="SELECT * FROM products WHERE "
    max_price=state.get('max_price')
    # print(max_price)

    if max_price:
        # print(f"In-{max_price}")
        query+=f" price <={max_price}"
        return {"generated_sql":query}


    categories = ["jeans", "tshirt", "shoes",]  # expand as needed
    question = state["input_question"].lower()
    for cat in categories:
        if cat in question:
            State_store.store_cat=cat
            # print(State_store.store_cat)
            sql = f"SELECT * FROM products WHERE category='{cat}'"
            return {"generated_sql": sql}

    if "all products" in question:
        sql = "SELECT * FROM products"
        return {"generated_sql": sql}







    sql=llm.invoke(prompt)
    # print(sql.content)
    return {"generated_sql": sql.content.strip()}


def execute_sql(state:State):
    sql=state["generated_sql"]
    print(f"Sql Query:{sql}")
    try:
        conn=mysql.connector.connect(
            host="localhost",
            user="root",
            password="Root12#",
            database="lang"

        )
        curr=conn.cursor()
        curr.execute(sql)
        columns=[desc[0] for desc in curr.description]
        # print(f"Columns={columns}")
        rows=curr.fetchall()
        curr.close()
        # print(f"in rows: {rows}")

        # print(f"in results= {results}")
        results=[]
        for row in rows:
            product=dict(zip(columns,row))
            product["image_url"]=f"http://localhost:8000/images/{product['image_url']}"
            results.append(product)



        return {"sql_result": results}
    except Exception as e:
        return {"sql_result": [], "error": str(e)}


def format_result(state: State):
    result = state["sql_result"]
    # print(f"Before formatting: {result}")
    if not result:
        return {"response":[]}
    # formatted = "\n".join(str(row) for row in result)
    return {"response": state["sql_result"]}



def build_graph():

    builder=StateGraph(State)

    builder.add_node("detect_intent", detect_intent)
    # builder.add_node("find_blip", find_blip)
    builder.add_node("find_accessories",find_accessories)
    builder.add_node("store_matches", store_matches)
    builder.add_node("fetch_category", fetch_category)
    builder.add_node("find_matching_products", find_matching_products)
    builder.add_node("generate_sql", generate_sql)
    builder.add_node("execute_sql", execute_sql)
    builder.add_node("format_result", format_result)

    builder.set_entry_point("detect_intent")

    # print("Routing state:", State)

    builder.add_conditional_edges(
        "detect_intent",  # From node
        lambda s: s["next"],  # Function that returns the next node key
        {  # Mapping possible outputs to destinations
            "find_matching_products": "store_matches",
            "generate_sql":"generate_sql",
            "find_accessories":"find_accessories",

        }
    )

    builder.add_edge("store_matches", "fetch_category")
    builder.add_edge("fetch_category", "find_matching_products")
    builder.add_edge("find_matching_products", "execute_sql")

    # builder.add_edge("find_blip", "execute_sql")
    builder.add_edge("find_accessories","execute_sql")

    builder.add_edge("generate_sql", "execute_sql")
    builder.add_edge("execute_sql", "format_result")
    builder.set_finish_point("format_result")

    graph = builder.compile()

    return graph

