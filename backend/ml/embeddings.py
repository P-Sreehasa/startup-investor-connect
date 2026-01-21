from sentence_transformers import SentenceTransformer

#model = SentenceTransformer("all-mpnet-base-v2")
model = SentenceTransformer("all-MiniLM-L6-v2")

def embed(text):
    if text is None:
        text = ""
    return model.encode(text)
