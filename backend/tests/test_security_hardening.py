from pathlib import Path
from uuid import uuid4

import pytest
from pydantic import ValidationError

from app.core.config import settings
from app.core.security import mint_bearer_token
from app.main import app, lifespan
from app.schemas.factory import ChangeRequestSubmit
from app.services.git_service import GitServiceError, LocalGitService


@pytest.mark.parametrize("weak", ["", "dev-secret-change-me", "dev-change-me-in-production"])
async def test_weak_signing_key_is_refused(monkeypatch: pytest.MonkeyPatch, weak: str) -> None:
    monkeypatch.setattr(settings, "secret_key", weak)

    with pytest.raises(RuntimeError, match="FACTORY_SECRET_KEY"):
        mint_bearer_token(uuid4(), uuid4())
    with pytest.raises(RuntimeError, match="FACTORY_SECRET_KEY"):
        async with lifespan(app):
            pass


@pytest.mark.parametrize("field", ["base_sha", "head_sha"])
@pytest.mark.parametrize(
    "value", ["--output=PWNED", "HEAD~1^{tree}", "abcdef0\n", "main:README.md"]
)
def test_change_request_rejects_non_sha(field: str, value: str) -> None:
    body = {
        "title": "abc",
        "source_branch": "wo/1-x",
        "base_sha": "a" * 40,
        "head_sha": "b" * 40,
        field: value,
    }
    with pytest.raises(ValidationError):
        ChangeRequestSubmit(**body)


def test_compute_diff_never_passes_options_to_git(tmp_path: Path) -> None:
    """Rows stored before the schema check must not reach git as options either."""
    service = LocalGitService(tmp_path / "repos")
    tenant_id, repo_id = uuid4(), uuid4()
    bare = service.init_bare_repo(tenant_id, repo_id)

    with pytest.raises(GitServiceError, match="Not a commit SHA"):
        service.compute_diff(tenant_id, repo_id, "--output=PWNED", "abcdefa")

    assert list(bare.glob("PWNED*")) == []
