"""Quick test: can our code read settings and talk to Ollama?"""

from langchain_ollama import ChatOllama, OllamaEmbeddings

from app.config import settings

print("Environment:", settings.app_env)
print("Chat model :", settings.chat_model)
print("Embed model:", settings.embed_model)

# Test 1: the embedding model turns a sentence into a list of numbers
embedder = OllamaEmbeddings(
    model=settings.embed_model, base_url=settings.ollama_base_url
)
numbers = embedder.embed_query("hello")
print("Embedding OK. Numbers per sentence:", len(numbers))

# Test 2: the chat model writes a short reply
llm = ChatOllama(
    model=settings.chat_model, base_url=settings.ollama_base_url, temperature=0
)
reply = llm.invoke("Say hello in five words.")
print("Chat OK. The model said:", reply.content)