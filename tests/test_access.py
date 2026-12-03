import base64
import json

from fastapi.testclient import TestClient

from conftest import FakeClient
from vaultwise.access import add_user
from vaultwise.api import create_app
from vaultwise.llm import Embedder
from vaultwise.pipeline import RAGPipeline


def authorization(username, password):
    value = base64.b64encode(f"{username}:{password}".encode()).decode()
    return {"Authorization": f"Basic {value}"}


def test_users_cannot_read_or_search_each_others_documents(cfg, monkeypatch, tmp_path):
    users_file = tmp_path / "users.json"
    add_user(users_file, "alice", "alice-password-long")
    add_user(users_file, "bob", "bob-password-long")
    add_user(users_file, "admin", "admin-password-long", admin=True)
    monkeypatch.setenv("VAULTWISE_USERS_FILE", str(users_file))
    monkeypatch.setenv("VAULTWISE_ADMIN_KEY", "legacy-key")
    cfg["private_dir"] = str(tmp_path)
    fake = FakeClient("Answer [user-alice-file].")
    pipeline = RAGPipeline(cfg, client=fake, embedder=Embedder(fake, "fake"), log=lambda *_: None)
    app = TestClient(create_app(pipeline))
    alice = authorization("alice", "alice-password-long")
    bob = authorization("bob", "bob-password-long")
    assert app.get("/documents").status_code == 401
    uploaded = app.post("/documents/upload", data={"title": "Alice file", "text": "Private project budget is 42."},
                        headers=alice)
    assert uploaded.status_code == 200
    doc_id = uploaded.json()["doc_id"]
    assert app.get(f"/documents/{doc_id}", headers=bob).status_code == 404
    assert app.post("/ask", json={"question": "What is the private budget?", "doc_ids": [doc_id]},
                    headers=bob).status_code == 404
    assert doc_id not in [doc["doc_id"] for doc in app.get("/documents", headers=bob).json()]
    assert app.post(f"/documents/{doc_id}/summary", headers=bob).status_code == 404
    assert app.delete(f"/documents/{doc_id}", headers=bob).status_code == 404
    assert app.post(f"/documents/{doc_id}/versions", data={"text": "Changed"}, headers=bob).status_code == 404
    assert doc_id in [doc["doc_id"] for doc in app.get("/documents", headers=alice).json()]
    assert app.post(f"/documents/{doc_id}/versions", data={"text": "Updated project budget is 43."},
                    headers=alice).status_code == 200
    assert "42" in app.get(f"/documents/{doc_id}/versions/1", headers=alice).json()["text"]
    assert app.get(f"/documents/{doc_id}/versions/1", headers=bob).status_code == 404
    answer = app.post("/ask", json={"question": "What is the private budget?", "mode": "bm25"}, headers=bob)
    assert answer.status_code == 200
    assert doc_id not in [source["doc_id"] for source in answer.json()["sources"]]
    assert app.post("/admin/reindex", headers=bob).status_code == 403
    assert app.get(f"/documents/{doc_id}", headers=authorization("admin", "admin-password-long")).status_code == 200
    assert json.loads((tmp_path / "owners.json").read_text())[doc_id] == "alice"
