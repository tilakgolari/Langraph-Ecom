# import io
# from fastapi import UploadFile, File
# from transformers import AutoProcessor,Blip2ForConditionalGeneration
# import torch
# from PIL import Image
# import tracemalloc
# tracemalloc.start()
#
# blip_processor=AutoProcessor.from_pretrained("Salesforce/blip2-opt-2.7b",)
#
# model=Blip2ForConditionalGeneration.from_pretrained(
#     "Salesforce/blip2-opt-2.7b",
#     torch_dtype= torch.float16
# )
#
# device = "cuda" if torch.cuda.is_available() else "cpu"
# model.to(device)
#
#
#
# def blip(uploaded:UploadFile):
#
#     # image = Image.open(uploaded.file).convert("RGB")
#
#     contents = uploaded.file.read()
#     image = Image.open(io.BytesIO(contents)).convert("RGB")
#
#     inputs=blip_processor(image,return_tensors="pt").to(device,torch.float16)
#     generated_ids = model.generate(**inputs, max_new_tokens=20)
#     generated_text=blip_processor.batch_decode(
#         generated_ids,skip_special_tokens=True
#         )
#     generated_text=generated_text[0].strip()
#     # print(generated_text)
#     return generated_text
#
#
#
#
#
