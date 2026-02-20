from explain_my_code.models import FileDoc
from explain_my_code.retriever import retrieve, tokenize


def _doc(path: str, symbols: list[str], keywords: list[str], line_count: int = 40) -> FileDoc:
    return FileDoc(
        path=path,
        bytes_size=100,
        line_count=line_count,
        modified_epoch=0.0,
        content_hash="abc",
        content="sample",
        symbols=symbols,
        keywords=keywords,
    )


def test_tokenize_lowercases():
    assert tokenize("AuthService handles JWT_Token") == [
        "authservice",
        "handles",
        "jwt_token",
    ]


def test_retrieve_prefers_overlap():
    files = [
        _doc("src/auth/service.py", ["AuthService"], ["auth", "token", "login", "service"]),
        _doc("src/ui/home.tsx", ["HomePage"], ["react", "component", "home"]),
    ]
    results = retrieve("How is login token validated in auth service?", files, top_k=2)
    assert results
    assert results[0].file.path == "src/auth/service.py"

