import subprocess
from pathlib import Path
from uuid import uuid4

import pytest

from app.services.git_service import GitServiceError, LocalGitService


def test_git_service_worktree_diff_and_merge(tmp_path: Path) -> None:
    svc = LocalGitService(tmp_path / "repos")
    tenant_id = uuid4()
    repo_id = uuid4()

    svc.init_bare_repo(tenant_id, repo_id)
    wt_dir, base_sha = svc.create_worktree(tenant_id, repo_id, "wo/1-add-health", tmp_path / "wt1")

    (wt_dir / "hello.txt").write_text("hello factory\n", encoding="utf-8")
    subprocess.run(["git", "config", "user.name", "Test Agent"], cwd=wt_dir, check=True)
    subprocess.run(["git", "config", "user.email", "agent@local"], cwd=wt_dir, check=True)
    subprocess.run(["git", "add", "hello.txt"], cwd=wt_dir, check=True)
    subprocess.run(["git", "commit", "-m", "feat: Add hello file"], cwd=wt_dir, check=True)
    head_sha = subprocess.run(
        ["git", "rev-parse", "HEAD"], cwd=wt_dir, capture_output=True, text=True, check=True
    ).stdout.strip()
    subprocess.run(["git", "push", "origin", "wo/1-add-health"], cwd=wt_dir, check=True)

    diff = svc.compute_diff(tenant_id, repo_id, base_sha, head_sha)
    assert "hello factory" in diff
    assert svc.check_mergeable(tenant_id, repo_id, "wo/1-add-health", "main") is True

    merged_sha = svc.merge_branch(
        tenant_id, repo_id, "wo/1-add-health", head_sha, "main", "Merge WO-1"
    )
    assert len(merged_sha) == 40


def test_git_service_rejects_unsafe_branch_names(tmp_path: Path) -> None:
    svc = LocalGitService(tmp_path / "repos")
    with pytest.raises(GitServiceError):
        svc.init_bare_repo(uuid4(), uuid4(), default_branch="../evil")
