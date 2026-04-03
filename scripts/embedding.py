# Embedding utility for InsightForge (OpenAI example)
import openai
import os
from typing import List

def get_openai_embedding(text: str, model: str = "text-embedding-ada-002") -> List[float]:
    openai.api_key = os.getenv("OPENAI_API_KEY")
    response = openai.Embedding.create(input=[text], model=model)
    return response["data"][0]["embedding"]

if __name__ == "__main__":
    sample = "This is a test chunk."
    print(get_openai_embedding(sample))

