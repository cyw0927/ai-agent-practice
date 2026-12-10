"""Offline LCEL source validation and abstention checks."""
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
import api.index as poc


def run_answer(monkeypatch, answer):
    import langchain_openai
    calls = []
    def model(**kwargs):
        def respond(prompt):
            calls.append(prompt)
            return AIMessage(content=answer)
        return RunnableLambda(respond)
    monkeypatch.setenv("CHAT_MODEL", "test")
    monkeypatch.setattr(langchain_openai, "ChatOpenAI", model)
    state = {"live": True, "question": "q", "route": "prevention",
             "evidence": [{"id": "doc:1:0", "source": "doc.pdf", "page": 1, "content": "fact"}]}
    return poc.specialist(state), calls


def test_lcel_valid_citation(monkeypatch):
    result, calls = run_answer(monkeypatch, "내용 [출처: doc:1:0]")
    assert result["answer"] == "내용 [출처: doc:1:0]"
    assert result["usage"]["citations_valid"] is True
    assert len(calls) == 1


def test_lcel_rejects_unknown_citation(monkeypatch):
    result, calls = run_answer(monkeypatch, "내용 [출처: other:1:0]")
    assert "보류" in result["answer"]
    assert result["usage"]["citations_valid"] is False
    assert len(calls) == 1


def test_lcel_rejects_missing_citation(monkeypatch):
    result, _ = run_answer(monkeypatch, "근거 없는 답변")
    assert "보류" in result["answer"]


def test_no_evidence_no_model(monkeypatch):
    import langchain_openai
    def fail(**kwargs):
        raise AssertionError("model must not be called")
    monkeypatch.setattr(langchain_openai, "ChatOpenAI", fail)
    result = poc.specialist({"live": True, "evidence": []})
    assert "보류" in result["answer"]


def test_citation_variants_and_unknown():
    evidence = [{"id": "doc:1:0"}, {"id": "doc:2:0"}]
    for text in ("내용 [doc:1:0]", "내용 [출처: `doc:1:0`]",
                 "내용 [source ID: doc:1:0] [출처：doc:2:0]"):
        assert poc.validate_citations(text, evidence)
    for text in ("내용 [출처: other:1:0]", "내용 [doc:1:0] [other:1:0]",
                 "내용 doc:1:0", "내용 [doc:1:0, other:1:0]"):
        assert not poc.validate_citations(text, evidence)
