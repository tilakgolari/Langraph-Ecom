import mysql.connector
from PIL import Image

conn=mysql.connector.connect(
    host="localhost",
    user="root",
    password="Root12#",
    database="lang"
)

cursor=conn.cursor()
cursor.execute("SELECT id,image_url FROM products")

images=[]
for id,img_url in cursor.fetchall():
    path=f"C:/Users/tilak/Downloads/{img_url}"
    images.append((id,Image.open(path).convert("RGB")))
    # print(images)

cursor.close()

conn.close()

print(f"Loaded {len(images)} images for embedding generation.")