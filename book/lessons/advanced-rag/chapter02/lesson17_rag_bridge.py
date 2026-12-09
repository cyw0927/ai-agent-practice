"""Lesson 17 + personal RAG bridge.

Connects retrieved chunks (rows shaped like the Starter Kit's `poc_chunks`: id, source, page, content)
to the Lesson 17 Runnable chain and checks that document_id / chunk_id / page_start / page_end survive.

Modes (the last line always states what actually ran):
  fixture  synthetic rows, synthetic model            -> no DB, no API
  db-rows  real rows of the PERSONAL schema (SELECT), -> DB read only, no embedding, no model API
           synthetic model
  live     real vector search (one embedding request) -> paid API call, needs --live and an explicit opt-in
           over the personal schema, synthetic model     (the model stays synthetic; no chat API call)
"""
import argparse
import json
import os
import sys
from pathlib import Path
from typing import Callable

from langchain_core.documents import Document
from langchain_core.messages import AIMessage
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnableLambda, RunnablePassthrough

KIT = Path(__file__).resolve().parents[4] / "practice" / "advanced-rag" / "instructor-starter-kit"
REQUIRED = ("id", "source", "page", "content")

FIXTURE_ROWS = [
    {"id": "aaaa:1:0", "source": "synthetic.pdf", "page": 1, "content": "안전대 실제 수량은 8개다.", "similarity": 0.91},
    {"id": "aaaa:2:0", "source": "synthetic.pdf", "page": 2, "content": "안전대 필요 수량은 10개다.", "similarity": 0.84},
]

PROMPT = ChatPromptTemplate.from_messages([
    ("system", "제공된 근거만 사용하고 chunk_id를 표시한다. 근거가 없으면 보류한다."),
    ("human", "질문: {question}\n근거:\n{context}"),
])


def to_document(row: dict) -> Document:
    """Row -> Document. Fails closed on a malformed row instead of guessing metadata."""
    if not isinstance(row, dict) or any(k not in row for k in REQUIRED):
        raise ValueError("malformed retrieval row")
    chunk_id, page = row["id"], row["page"]
    parts = chunk_id.split(":") if isinstance(chunk_id, str) else []
    if len(parts) != 3 or not all(parts) or isinstance(page, bool) or not isinstance(page, int):
        raise ValueError("malformed chunk id or page")
    meta = {"document_id": parts[0], "chunk_id": chunk_id, "source": row["source"],
            # A chunk never spans pages in this kit (id = sha256:page:offset), so start == end.
            "page_start": page, "page_end": page}
    if row.get("similarity") is not None:
        meta["similarity"] = row["similarity"]
    return Document(page_content=row["content"], metadata=meta)


def make_retriever(search: Callable[[str], list]) -> RunnableLambda:
    return RunnableLambda(lambda question: [to_document(r) for r in search(question)])


def format_context(docs: list) -> str:
    return "\n".join(f"[{d.metadata['chunk_id']}] (p.{d.metadata['page_start']}) {d.page_content}" for d in docs)


def synthetic_model(value) -> AIMessage:
    """Stands in for the chat model: cites the first chunk id it was given, or abstains."""
    text = value.to_messages()[-1].content
    ids = [line[1:line.index("]")] for line in text.splitlines() if line.startswith("[") and "]" in line]
    return AIMessage(content=f"근거 [{ids[0]}] 기준 답변(합성)" if ids else "근거 부족으로 보류")


def build_chain(search: Callable[[str], list]):
    """question -> retrieve -> {question, context, docs} -> prompt -> model -> text; docs ride along unchanged."""
    retriever = make_retriever(search)
    prepare = RunnableLambda(lambda d: {"question": d["question"], "context": format_context(d["docs"])})
    answer = prepare | PROMPT | RunnableLambda(synthetic_model) | StrOutputParser()
    return (RunnablePassthrough.assign(docs=lambda d: retriever.invoke(d["question"]))
            | RunnablePassthrough.assign(answer=answer))


# ---- search backends -------------------------------------------------------------------------------------------

def fixture_search(_question: str) -> list:
    return list(FIXTURE_ROWS)


def _kit_env():
    sys.path.insert(0, str(KIT))
    from dotenv import load_dotenv
    load_dotenv(KIT / ".env")


def db_rows_search(_question: str) -> list:
    """Real personal-schema rows, read only. No embedding, so this does NOT test vector ranking."""
    _kit_env()
    from psycopg import sql
    from scripts import personal_db as p
    conn = p.connect()
    try:
        with conn.cursor() as cur:
            cur.execute(sql.SQL("SELECT id, source, page, content FROM {} ORDER BY id LIMIT 6").format(p._table()))
            return [dict(zip(REQUIRED, r)) for r in cur.fetchall()]
    finally:
        conn.close()


def live_search(question: str) -> list:
    """One embedding request (paid) + vector search in the personal schema (read only)."""
    _kit_env()
    from langchain_openai import OpenAIEmbeddings
    from scripts.personal_db import PersonalDb
    vector = OpenAIEmbeddings(model="text-embedding-3-small", max_retries=0,
                              check_embedding_ctx_length=False).embed_query(question)
    return PersonalDb().rpc("poc_match_chunks", {"query_embedding": vector, "match_count": 3}).execute().data


MODES = {"fixture": fixture_search, "db-rows": db_rows_search, "live": live_search}


def main():
    p = argparse.ArgumentParser()
    p.add_argument("mode", choices=list(MODES))
    p.add_argument("--question", default="안전대 필요 수량")
    p.add_argument("--confirm-live", action="store_true", help="required for mode=live (one paid embedding request)")
    args = p.parse_args()
    if args.mode == "live" and not args.confirm_live:
        sys.exit("mode=live needs --confirm-live (one paid embedding request)")
    out = build_chain(MODES[args.mode]).invoke({"question": args.question})
    for d in out["docs"]:
        print(json.dumps(d.metadata, ensure_ascii=False))
    print("answer:", out["answer"])
    calls = {"fixture": "db=0 embedding=0 chat=0", "db-rows": "db_select=1 embedding=0 chat=0",
             "live": "db_select=1 embedding=1 chat=0"}[args.mode]
    print(f"mode={args.mode.upper()} model=SYNTHETIC {calls}")


if __name__ == "__main__":
    main()
