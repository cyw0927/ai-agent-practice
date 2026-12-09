import unittest
from lesson17_rag_bridge import FIXTURE_ROWS, build_chain, fixture_search, to_document


class BridgeTests(unittest.TestCase):
    def test_metadata_preserved(self):
        doc = to_document(FIXTURE_ROWS[1])
        self.assertEqual(doc.metadata["document_id"], "aaaa")
        self.assertEqual(doc.metadata["chunk_id"], "aaaa:2:0")
        self.assertEqual((doc.metadata["page_start"], doc.metadata["page_end"]), (2, 2))
        self.assertEqual(doc.metadata["source"], "synthetic.pdf")

    def test_chain_keeps_docs_and_cites_chunk(self):
        out = build_chain(fixture_search).invoke({"question": "안전대 필요 수량"})
        self.assertEqual([d.metadata["chunk_id"] for d in out["docs"]], ["aaaa:1:0", "aaaa:2:0"])
        self.assertIn("aaaa:1:0", out["answer"])

    def test_no_rows_abstains(self):
        out = build_chain(lambda q: []).invoke({"question": "날씨"})
        self.assertEqual(out["docs"], [])
        self.assertEqual(out["answer"], "근거 부족으로 보류")

    def test_malformed_rows_rejected(self):
        for bad in ({"id": "x", "source": "s", "page": 1, "content": "c"},
                    {"id": "a:b:c", "source": "s", "page": "1", "content": "c"},
                    {"id": "a:b:c", "source": "s", "page": True, "content": "c"},
                    {"id": "a::0", "source": "s", "page": 1, "content": "c"},
                    {"source": "s", "page": 1, "content": "c"}, None):
            with self.assertRaises(ValueError):
                to_document(bad)

    def test_batch_order(self):
        outs = build_chain(fixture_search).batch([{"question": "a"}, {"question": "b"}])
        self.assertEqual(len(outs), 2)


if __name__ == "__main__":
    unittest.main()
