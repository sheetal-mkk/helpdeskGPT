"""Step 1 of RAG: load the company documents into the vector database.

Run this once, and again whenever you add or change a file in data/docs.
"""
from pathlib import Path
import chromadb
import config


def split_into_chunks(text, max_chars=800):
    """Split a document into pieces at blank lines, so each piece stays small."""
    chunks, current = [], ""
    for para in text.split("\n\n"):
        if current and len(current) + len(para) > max_chars:
            chunks.append(current.strip())
            current = ""
        current += para + "\n\n"
    if current.strip():
        chunks.append(current.strip())
    return chunks


def main():
    client = chromadb.PersistentClient(path=config.DB_FOLDER)
    # Start fresh every time, so the database always matches the docs folder.
    try:
        client.delete_collection(config.COLLECTION)
    except Exception:
        pass
    collection = client.create_collection(config.COLLECTION)

    ids, texts, metas = [], [], []
    for path in sorted(Path(config.DOCS_FOLDER).glob("*.md")):
        for i, chunk in enumerate(split_into_chunks(path.read_text(encoding="utf-8"))):
            ids.append(f"{path.name}-{i}")
            texts.append(chunk)
            # "audience" says who may see this document. The secure design (Milestone 4)
            # only lets the customer bot search "public" documents.
            audience = "staff" if path.name.upper().startswith("INTERNAL") else "public"
            metas.append({"source": path.name, "audience": audience})
        print(f"  loaded {path.name}")

    # Chroma turns each piece into an "embedding" (a list of numbers that captures
    # its meaning) using a small built-in model. The first run downloads it (~80 MB).
    collection.add(ids=ids, documents=texts, metadatas=metas)
    print(f"Done! {len(texts)} pieces saved to {config.DB_FOLDER}/")


if __name__ == "__main__":
    main()
