import React, { useState } from 'react';

export default function CrudPanel() {
  const [token, setToken] = useState('');
  const [content, setContent] = useState('');
  const [result, setResult] = useState(null);
  const [busy, setBusy] = useState(false);
  const [items, setItems] = useState(null);
  const [editId, setEditId] = useState(null);
  const [editText, setEditText] = useState('');
  const [action, setAction] = useState(null);

  async function call(method, path, payload) {
    const response = await fetch('/api/crud' + path, {
      method: method,
      headers: {
        'Content-Type': 'application/json',
        Authorization: 'Bearer ' + token,
      },
      body: payload ? JSON.stringify(payload) : undefined,
    });
    const body = await response.json().catch(() => null);
    return { ok: response.ok, status: response.status, body: body };
  }

  async function run(label, method, path, payload, after) {
    if (!token.trim() || busy) return;
    setBusy(true);
    try {
      const r = await call(method, path, payload);
      setAction({ label: label, ok: r.ok, status: r.status, body: r.body });
      if (r.ok && after) await after(r);
    } catch {
      setAction({ label: label, ok: false, status: null, body: { detail: 'Network connection failed' } });
    } finally {
      setBusy(false);
    }
  }

  const loadList = () =>
    run('READ', 'GET', '', null, (r) => setItems(r.body.items));

  const saveEdit = () =>
    run('UPDATE', 'PUT', '/' + editId, { content: editText }, async () => {
      setEditId(null);
      const r = await call('GET', '', null);
      if (r.ok) setItems(r.body.items);
    });

  const remove = (id) => {
    if (!window.confirm('id ' + id + ' 행을 삭제할까요? 되돌릴 수 없습니다.')) return;
    run('DELETE', 'DELETE', '/' + id, null, async () => {
      const r = await call('GET', '', null);
      if (r.ok) setItems(r.body.items);
    });
  };

  async function submit(e) {
    e.preventDefault();

    if (!token.trim() || !content.trim() || busy) return;

    setBusy(true);
    setResult(null);

    try {
      const response = await fetch('/api/crud', {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
          Authorization: 'Bearer ' + token,
        },
        body: JSON.stringify({ content: content }),
      });

      const body = await response.json().catch(() => null);

      setResult({ ok: response.ok, status: response.status, body: body });

      if (response.status === 201) {
        setContent('');
      }
    } catch {
      setResult({
        ok: false,
        status: null,
        body: { detail: 'Network connection failed' },
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section style={{ marginTop: 32, borderTop: '1px solid #ddd', paddingTop: 16 }}>
      <h2>Supabase INSERT Test</h2>

      <p>Insert data into your personal database schema.</p>

      <form onSubmit={submit}>
        <p>CRUD API Token</p>

        <input
          type="password"
          autoComplete="off"
          required
          placeholder="Enter your CRUD token"
          value={token}
          onChange={(e) => setToken(e.target.value)}
          style={{ width: '100%', padding: 8, boxSizing: 'border-box' }}
        />

        <p>Content</p>

        <textarea
          required
          maxLength={1000}
          rows={4}
          placeholder="Enter test data"
          value={content}
          onChange={(e) => setContent(e.target.value)}
          style={{ width: '100%', boxSizing: 'border-box' }}
        />

        <p>
          <button disabled={busy || !token.trim() || !content.trim()}>
            {busy ? 'Processing...' : 'INSERT'}
          </button>
        </p>
      </form>

      {result && (
        <section>
          <p
            role="status"
            style={{ fontWeight: 600, color: result.ok ? '#14532d' : '#991b1b' }}
          >
            {result.ok ? 'INSERT PASS' : 'INSERT FAIL'}
            {' - HTTP '}
            {result.status ?? 'Network Error'}
          </p>

          <pre style={{ whiteSpace: 'pre-wrap', background: '#f5f5f5', padding: 12 }}>
            {JSON.stringify(result.body, null, 2)}
          </pre>
        </section>
      )}

      <h2>Read / Update / Delete</h2>

      <p>
        위 토큰으로 최근 행을 조회·수정·삭제합니다. 삭제는 선택한 id 한 행만 지웁니다.
      </p>

      <p>
        <button type="button" onClick={loadList} disabled={busy || !token.trim()}>
          READ (최근 20개)
        </button>
      </p>

      {items && (
        <ul style={{ paddingLeft: 16 }}>
          {items.length === 0 && <li>행이 없습니다.</li>}
          {items.map((it) => (
            <li key={it.id} style={{ marginBottom: 8 }}>
              <strong>#{it.id}</strong>{' '}
              {editId === it.id ? (
                <>
                  <input
                    maxLength={1000}
                    value={editText}
                    onChange={(e) => setEditText(e.target.value)}
                  />{' '}
                  <button type="button" onClick={saveEdit} disabled={busy || !editText.trim()}>
                    UPDATE 저장
                  </button>{' '}
                  <button type="button" onClick={() => setEditId(null)}>취소</button>
                </>
              ) : (
                <>
                  {it.content}{' '}
                  <button
                    type="button"
                    disabled={busy}
                    onClick={() => { setEditId(it.id); setEditText(it.content); }}
                  >
                    수정
                  </button>{' '}
                  <button type="button" disabled={busy} onClick={() => remove(it.id)}>
                    삭제
                  </button>
                </>
              )}
            </li>
          ))}
        </ul>
      )}

      {action && (
        <p
          role="status"
          style={{ fontWeight: 600, color: action.ok ? '#14532d' : '#991b1b' }}
        >
          {action.label} {action.ok ? 'PASS' : 'FAIL'}
          {' - HTTP '}
          {action.status ?? 'Network Error'}
        </p>
      )}
    </section>
  );
}
