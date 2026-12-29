import unittest

from src.rag.retriever import (
    retrieve_knowledge,
    _compute_bm25_scores,
    _tokenize
)
from src.llm.token_optimizer import (
    optimize_context,
    estimate_tokens,
    MAX_CONTEXT_CHARS,
    MAX_CONTEXT_TOKENS,
    MAX_DOCUMENTS
)


class TestRagOptimization(unittest.TestCase):

    def test_bm25_keyword_scoring(self):
        docs = [
            ("kyc_0", "Update your KYC and verify bank identity immediately."),
            ("upi_0", "Enter your UPI PIN or scan QR code to receive money.")
        ]
        scores = _compute_bm25_scores(_tokenize("upi qr code", expand_synonyms=True), docs)
        self.assertGreater(scores["upi_0"], scores["kyc_0"])

    def test_hybrid_retrieval_returns_relevant_source(self):
        results = retrieve_knowledge(
            "My bank account will be blocked unless I update my KYC.",
            top_k=3
        )
        self.assertGreater(len(results), 0)
        self.assertEqual(results[0]["source"], "kyc_scams.txt")
        self.assertIn("rerank_score", results[0])
        self.assertIn("keyword_score", results[0])
        self.assertIn("semantic_score", results[0])

    def test_deduplication_removes_repeated_chunks(self):
        docs = [
            {"source": "a.txt", "content": "Never share your OTP with anyone."},
            {"source": "a.txt", "content": "Never   share your OTP   with anyone."},
            {"source": "b.txt", "content": "Beware of fake courier delivery fees."}
        ]
        optimized = optimize_context(docs)
        self.assertEqual(len(optimized), 2)

    def test_relevance_filtering_drops_unrelated_noise(self):
        results = retrieve_knowledge(
            "The cafeteria serves pasta and salad on Wednesdays.",
            top_k=3
        )
        self.assertEqual(results, [])

    def test_token_optimizer_respects_budget(self):
        docs = [
            {"source": f"doc_{i}.txt", "content": "Scam alert line.\n" * 100}
            for i in range(5)
        ]
        optimized = optimize_context(docs)
        self.assertLessEqual(len(optimized), MAX_DOCUMENTS)
        total_chars = sum(len(d["content"]) for d in optimized)
        total_tokens = sum(estimate_tokens(d["content"]) for d in optimized)
        self.assertLessEqual(total_chars, MAX_CONTEXT_CHARS)
        self.assertLessEqual(total_tokens, MAX_CONTEXT_TOKENS)


if __name__ == "__main__":
    unittest.main(verbosity=2)
