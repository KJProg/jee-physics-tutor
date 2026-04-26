# rag_pipeline.py - ChromaDB replaced with sklearn (Streamlit Cloud compatible)

import re
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from sentence_transformers import SentenceTransformer
from rank_bm25 import BM25Okapi

# ── Smart Chunking ────────────────────────────────────────────
def smart_chunk(text: str, chunk_size: int = 600, overlap: int = 100) -> list:
    text = re.sub(r'\n{3,}', '\n\n', text.strip())
    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size
        if end >= len(text):
            chunks.append(text[start:].strip())
            break

        split_at = end
        para_break = text.rfind('\n\n', start, end)
        if para_break > start + overlap:
            split_at = para_break
        elif text.rfind('\n', start, end) > start + overlap:
            split_at = text.rfind('\n', start, end)
        elif text.rfind('. ', start, end) > start + overlap:
            split_at = text.rfind('. ', start, end) + 1

        chunk = text[start:split_at].strip()
        if chunk:
            chunks.append(chunk)
        start = split_at - overlap

    return chunks


# ── Knowledge Base ────────────────────────────────────────────
class PhysicsKnowledgeBase:
    def __init__(self):
        self.model = SentenceTransformer("all-MiniLM-L6-v2")
        self.chunks = []
        self.embeddings = None
        self.bm25 = None

    def add_document(self, text: str):
        self.chunks = smart_chunk(text)
        if not self.chunks:
            raise ValueError("No content extracted from document.")

        # Generate embeddings for all chunks
        self.embeddings = self.model.encode(self.chunks, show_progress_bar=False)

        # Build BM25 index
        tokenized = [chunk.lower().split() for chunk in self.chunks]
        self.bm25 = BM25Okapi(tokenized)
        print(f"✅ Knowledge base built: {len(self.chunks)} chunks")

    def semantic_search(self, query: str, n: int = 4) -> list:
        query_embedding = self.model.encode([query])
        scores = cosine_similarity(query_embedding, self.embeddings)[0]
        top_indices = np.argsort(scores)[::-1][:n]
        return [self.chunks[i] for i in top_indices]

    def keyword_search(self, query: str, n: int = 4) -> list:
        if not self.bm25:
            return []
        scores = self.bm25.get_scores(query.lower().split())
        top_indices = sorted(range(len(scores)), key=lambda i: scores[i], reverse=True)[:n]
        return [self.chunks[i] for i in top_indices]

    def hybrid_search(self, query: str, n: int = 5) -> str:
        semantic = self.semantic_search(query, n=n)
        keyword = self.keyword_search(query, n=n)

        scores = {}
        k = 60
        for rank, chunk in enumerate(semantic):
            scores[chunk] = scores.get(chunk, 0) + 1 / (rank + k)
        for rank, chunk in enumerate(keyword):
            scores[chunk] = scores.get(chunk, 0) + 1 / (rank + k)

        ranked = sorted(scores.keys(), key=lambda c: scores[c], reverse=True)
        return "\n\n---\n\n".join(ranked[:n])


# ── Chapter Summary ───────────────────────────────────────────
def generate_chapter_summary(text: str, groq_client) -> str:
    sample = text[:4000]
    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "system", "content": "You are a JEE Physics expert."},
            {"role": "user", "content": f"""Analyze this JEE Physics content and provide:
1. CHAPTER TITLE
2. CORE TOPICS (5-7 main concepts)
3. KEY FORMULAS (with variable meanings)
4. LEARNING ROADMAP (basic to advanced)
5. JEE IMPORTANCE (most tested topics)

Content:
{sample}"""}
        ],
        max_tokens=1000,
        temperature=0.3
    )
    return response.choices[0].message.content


# ── Suggested Questions ───────────────────────────────────────
def generate_suggestions(chapter_summary, covered_topics, last_question, groq_client) -> list:
    covered_str = "\n".join(covered_topics[-5:]) if covered_topics else "None yet"
    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {"role": "user", "content": f"""JEE Physics tutoring session:

Chapter: {chapter_summary[:500]}
Already asked: {covered_str}
Last question: {last_question}

Suggest 3 next questions:
- Question 1: Consolidates current concept
- Question 2: Bridges to next concept  
- Question 3: JEE-style numerical

Return ONLY 3 numbered questions, nothing else.
1. ...
2. ...
3. ..."""}
        ],
        max_tokens=300,
        temperature=0.7
    )
    raw = response.choices[0].message.content
    lines = [l.strip() for l in raw.split('\n') if l.strip()]
    questions = []
    for line in lines:
        cleaned = re.sub(r'^\d+[\.\)]\s*', '', line)
        if cleaned and len(cleaned) > 10:
            questions.append(cleaned)
    return questions[:3]