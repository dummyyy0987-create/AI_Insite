from rank_bm25 import BM25Okapi

documents = [
    "Azure VPN connection failed repeatedly",
    "Python code for machine learning",
    "Fix VPN connectivity issues in Azure cloud"
]

# Tokenize docs
tokenized_docs = [doc.lower().split() for doc in documents]

# Create BM25 model
bm25 = BM25Okapi(tokenized_docs)

query = "VPN Azure"
tokenized_query = query.lower().split()

scores = bm25.get_scores(tokenized_query)

for doc, score in zip(documents, scores):
    print(f"Score: {score:.2f} -> {doc}")