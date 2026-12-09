"""Build the ChromaDB cosine-similarity knowledge index.

Run from project root: python scripts/build_vector_index.py
"""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")

from f1_agent.rag import build_index

if __name__ == "__main__":
    print(build_index())
