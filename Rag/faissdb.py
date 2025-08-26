import numpy as np
from Rag.embeddings  import image_vectors
import faiss
import pickle



vectors = np.array([vec for _, vec in image_vectors], dtype="float32")

index=faiss.IndexFlatL2(vectors.shape[1])
index.add(vectors)

faiss.write_index(index,"product_images.index")
#pickel file is storing ids of original MYSQLDB
ids=[ id for id,_ in image_vectors]
# print(ids)
with open("id_map.pkl","wb") as f:
     pickle.dump(ids,f)
