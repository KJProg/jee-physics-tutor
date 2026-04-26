# rag_pipeline.py
# ─────────────────────────────────────────────────────────────
# PURPOSE: Turn the extracted text into a searchable knowledge base
#          and retrieve the most relevant content for each question.
#
# WHY HYBRID RETRIEVAL?
#   Basic RAG only uses semantic (meaning-based) search.
#   Problem: If student asks "what is Coulomb's constant value?",
#   semantic search might miss it because "constant" is generic.
#   
#   BM25 = keyword search (like Google used to work)
#   ChromaDB = semantic/meaning search (understands context)
#   
#   Combining both = you catch exact matches AND related concepts.
#   This is called Reciprocal Rank Fusion (RRF).
#
# CHUNKING STRATEGY:
#   We don't just split at 500 chars. We split smartly:
#   - Respect paragraph boundaries
#   - Keep formulas with their explanation
#   - Overlap between chunks so context isn't lost at edges
# ─────────────────────────────────────────────────────────────

import re
import chromadb
from chromadb.utils import embedding_functions
from rank_bm25 import BM25Okapi


# ── STEP 1: Smart Chunking ────────────────────────────────────

def smart_chunk(text: str, chunk_size: int = 600, overlap: int = 100) -> list[str]:
    """
    Splits text into overlapping chunks that respect natural boundaries.
    
    chunk_size = 600 tokens ≈ ~400 words (good for JEE Physics content)
    overlap = 100 chars — ensures a formula mentioned at end of one chunk
              also appears at start of next chunk (prevents context loss)
    
    Priority order for split points:
    1. Double newline (paragraph break) — best split point
    2. Single newline — acceptable
    3. Period (sentence end) — fallback
    4. Hard cut at chunk_size — last resort
    """
    # Clean up excessive whitespace
    text = re.sub(r'\n{3,}', '\n\n', text.strip())

    chunks = []
    start = 0

    while start < len(text):
        end = start + chunk_size

        if end >= len(text):
            # Last chunk — take everything remaining
            chunks.append(text[start:].strip())
            break

        # Try to find a natural break point (going backwards from end)
        split_at = end

        # Priority 1: Paragraph break
        para_break = text.rfind('\n\n', start, end)
        if para_break > start + overlap:
            split_at = para_break

        # Priority 2: Line break
        elif text.rfind('\n', start, end) > start + overlap:
            split_at = text.rfind('\n', start, end)

        # Priority 3: Sentence end
        elif text.rfind('. ', start, end) > start + overlap:
            split_at = text.rfind('. ', start, end) + 1

        chunk = text[start:split_at].strip()
        if chunk:
            chunks.append(chunk)

        # Move start forward but overlap with previous chunk
        start = split_at - overlap

    return chunks


# ── STEP 2: Build the Knowledge Base ─────────────────────────

class PhysicsKnowledgeBase:
    """
    Stores all chunks from the uploaded document.
    Supports two search modes:
      - semantic_search()  → ChromaDB (understands meaning)
      - keyword_search()   → BM25 (finds exact terms/formulas)
      - hybrid_search()    → combines both (best results)
    
    Uses in-memory ChromaDB so no external DB setup needed.
    Everything lives in RAM during the session.
    """

    def __init__(self, collection_name: str = "jee_physics"):
        # In-memory ChromaDB — no files, no setup, resets each session
        self.client = chromadb.Client()

        # Embedding function — converts text to vectors for semantic search
        # Using sentence-transformers locally (no API call needed)
        self.ef = embedding_functions.SentenceTransformerEmbeddingFunction(
            model_name="all-MiniLM-L6-v2"  # small, fast, good quality
        )

        # Delete collection if exists (fresh start on each upload)
        try:
            self.client.delete_collection(collection_name)
        except Exception:
            pass

        self.collection = self.client.create_collection(
            name=collection_name,
            embedding_function=self.ef,
            metadata={"hnsw:space": "cosine"}  # cosine similarity
        )

        self.chunks = []       # raw text chunks (for BM25)
        self.bm25 = None       # BM25 index (built after adding docs)

    def add_document(self, text: str):
        """
        Main method to call after extracting text from a file.
        1. Splits into smart chunks
        2. Adds to ChromaDB (for semantic search)
        3. Builds BM25 index (for keyword search)
        """
        self.chunks = smart_chunk(text)

        if not self.chunks:
            raise ValueError("No content could be extracted from the document.")

        # Add to ChromaDB in batches
        # IDs must be unique strings — we use "chunk_0", "chunk_1" etc.
        batch_size = 50
        for i in range(0, len(self.chunks), batch_size):
            batch = self.chunks[i:i + batch_size]
            self.collection.add(
                documents=batch,
                ids=[f"chunk_{i + j}" for j in range(len(batch))],
                metadatas=[{"chunk_index": i + j} for j in range(len(batch))]
            )

        # Build BM25 index
        # BM25 works on tokenized text — split by whitespace
        tokenized = [chunk.lower().split() for chunk in self.chunks]
        self.bm25 = BM25Okapi(tokenized)

        print(f"✅ Knowledge base built: {len(self.chunks)} chunks indexed")

    def semantic_search(self, query: str, n: int = 4) -> list[str]:
        """ChromaDB semantic search — finds conceptually related chunks"""
        results = self.collection.query(
            query_texts=[query],
            n_results=min(n, len(self.chunks))
        )
        return results["documents"][0]  # list of matching chunks

    def keyword_search(self, query: str, n: int = 4) -> list[str]:
        """BM25 keyword search — finds exact term matches"""
        if not self.bm25:
            return []

        tokenized_query = query.lower().split()
        scores = self.bm25.get_scores(tokenized_query)

        # Get top-n chunk indices sorted by score
        top_indices = sorted(
            range(len(scores)),
            key=lambda i: scores[i],
            reverse=True
        )[:n]

        return [self.chunks[i] for i in top_indices]

    def hybrid_search(self, query: str, n: int = 5) -> str:
        """
        Reciprocal Rank Fusion — combines semantic + keyword results.
        
        How RRF works:
        - Each search returns ranked results (rank 1 = best)
        - Score for each chunk = 1/(rank + 60) from each search
        - Add scores across both searches
        - Chunks appearing in both get highest combined score
        
        k=60 is a standard constant that prevents top ranks from 
        dominating too much.
        """
        semantic_results = self.semantic_search(query, n=n)
        keyword_results = self.keyword_search(query, n=n)

        # Build score map using RRF formula
        scores = {}
        k = 60

        for rank, chunk in enumerate(semantic_results):
            scores[chunk] = scores.get(chunk, 0) + 1 / (rank + k)

        for rank, chunk in enumerate(keyword_results):
            scores[chunk] = scores.get(chunk, 0) + 1 / (rank + k)

        # Sort by combined score and deduplicate
        ranked = sorted(scores.keys(), key=lambda c: scores[c], reverse=True)
        top_chunks = ranked[:n]

        # Return as single context string for the LLM
        return "\n\n---\n\n".join(top_chunks)


# ── STEP 3: Generate Chapter Summary ─────────────────────────
# This runs ONCE when a file is uploaded.
# The summary is injected into EVERY conversation turn so the LLM
# always knows the big picture of the chapter.

def generate_chapter_summary(text: str, groq_client) -> str:
    """
    Generates a concise chapter summary + learning roadmap.
    Called once at upload time, stored in session state.
    """
    # Use first 4000 chars — usually covers the full chapter intro
    sample = text[:4000]

    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "system",
                "content": "You are a JEE Physics expert creating a study guide."
            },
            {
                "role": "user",
                "content": f"""Analyze this JEE Physics chapter content and provide:

1. CHAPTER TITLE (if identifiable)
2. CORE TOPICS (list the 5-7 main concepts covered)
3. KEY FORMULAS (list the important formulas with variable meanings)
4. LEARNING ROADMAP (ordered sequence of concepts to master, from basic to advanced)
5. JEE IMPORTANCE (which topics appear most in JEE Mains/Advanced)

Content:
{sample}

Be specific and concise. Focus on what a JEE student needs to know."""
            }
        ],
        max_tokens=1000,
        temperature=0.3  # lower temperature = more factual, consistent
    )

    return response.choices[0].message.content


# ── STEP 4: Generate Suggested Next Questions ─────────────────
def generate_suggestions(
    chapter_summary: str,
    covered_topics: list[str],
    last_question: str,
    groq_client
) -> list[str]:
    """
    After each answer, generate 3 smart follow-up questions.
    These show as clickable chips in the UI.
    
    The suggestions are guided by:
    - What the chapter contains
    - What the student already asked (don't repeat)
    - A progression: consolidate → extend → challenge
    """
    covered_str = "\n".join(covered_topics[-5:]) if covered_topics else "Nothing yet"

    response = groq_client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[
            {
                "role": "user",
                "content": f"""Based on a JEE Physics tutoring session:

Chapter Summary:
{chapter_summary}

Questions already asked:
{covered_str}

Last question asked:
{last_question}

Suggest exactly 3 natural next questions a JEE student should ask.
Rules:
- Question 1: Consolidates or deepens the current concept
- Question 2: Bridges to the next concept in the chapter
- Question 3: A JEE-style numerical or application problem

Return ONLY the 3 questions as a numbered list. No explanation.
1. ...
2. ...
3. ..."""
            }
        ],
        max_tokens=300,
        temperature=0.7
    )

    raw = response.choices[0].message.content
    lines = [l.strip() for l in raw.split('\n') if l.strip()]

    # Parse numbered lines
    questions = []
    for line in lines:
        # Remove "1. ", "2. " etc.
        cleaned = re.sub(r'^\d+[\.\)]\s*', '', line)
        if cleaned and len(cleaned) > 10:
            questions.append(cleaned)

    return questions[:3]