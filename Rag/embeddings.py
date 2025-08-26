import clip
import torch

from Rag.preprocess import images

device="cuda" if torch.cuda.is_available() else "cpu"
model,preprocess=clip.load("ViT-B/32",device=device)

image_vectors=[]

for id,img in images:
    img_tensor=preprocess(img).unsqueeze(0).to(device)
    with torch.no_grad():
        vector=model.encode_image(img_tensor)
        # print(vector.shape)
        vector = vector / vector.norm(dim=-1, keepdim=True)

    image_vectors.append((id,vector.cpu().numpy().flatten()))
    # print(image_vectors)

