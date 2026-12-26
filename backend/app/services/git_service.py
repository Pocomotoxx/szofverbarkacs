import re
import shutil
import subprocess
from pathlib import Path
from uuid import UUID

SAFE_BRANCH_RE = re.compile(r"^[a-zA-Z0-9._/-]+$")
COMMIT_SHA_PATTERN = r"^[0-9a-fA-F]{7,64}$"


class GitServiceError(RuntimeError):
    """Raised when a local Git operation fails or violates path safety."""


class BranchMovedError(GitServiceError):
    """Raised when the branch tip differs from the reviewed commit."""


class UnreviewedRangeError(GitServiceError):
    """Raised when merging would bring in commits outside the reviewed range."""


class LocalGitService:
    """Manages tenant-isolated bare Git repositories, worktrees, diffs, and merges."""

    def __init__(self, repos_root: Path) -> None:
        self.repos_root = repos_root.resolve()
        self.repos_root.mkdir(parents=True, exist_ok=True)

    def repo_path(self, tenant_id: UUID, repo_id: UUID) -> Path:
        """Return the resolved bare repository path, enforcing tenant directory containment."""
        candidate = (self.repos_root / str(tenant_id) / f"{repo_id}.git").resolve()
        if not candidate.is_relative_to(self.repos_root):
            raise GitServiceError("Repository path escapes repos_root")
        return candidate

    def _run_git(self, args: list[str], cwd: Path | None = None) -> str:
        proc = subprocess.run(
            ["git", *args],
            cwd=cwd,
            capture_output=True,
            text=True,
            encoding="utf-8",
            check=False,
        )
        if proc.returncode != 0:
            raise GitServiceError(proc.stderr.strip() or f"git {' '.join(args)} failed")
        return proc.stdout.strip()

    @staticmethod
    def _validate_branch(branch: str) -> None:
        if not SAFE_BRANCH_RE.match(branch) or ".." in branch or branch.startswith("-"):
            raise GitServiceError(f"Unsafe branch name: {branch}")

    def init_bare_repo(self, tenant_id: UUID, repo_id: UUID, default_branch: str = "main") -> Path:
        """Initialize a tenant-scoped bare repo with an initial root commit on default_branch."""
        self._validate_branch(default_branch)
        bare = self.repo_path(tenant_id, repo_id)
        if bare.exists():
            return bare

        bare.parent.mkdir(parents=True, exist_ok=True)
        self._run_git(["init", "--bare", f"--initial-branch={default_branch}", str(bare)])

        seed_dir = bare.parent / f"_seed_{repo_id}"
        try:
            self._run_git(["clone", str(bare), str(seed_dir)])
            self._run_git(["config", "user.name", "Factory System"], cwd=seed_dir)
            self._run_git(["config", "user.email", "factory@local"], cwd=seed_dir)
            (seed_dir / "README.md").write_text("# Repository\n", encoding="utf-8")
            self._run_git(["add", "README.md"], cwd=seed_dir)
            self._run_git(["commit", "-m", "chore: Initialize repository"], cwd=seed_dir)
            self._run_git(["push", "origin", default_branch], cwd=seed_dir)
        finally:
            shutil.rmtree(seed_dir, ignore_errors=True)
        return bare

    def create_worktree(
        self,
        tenant_id: UUID,
        repo_id: UUID,
        branch: str,
        worktree_dir: Path,
        base_branch: str = "main",
    ) -> tuple[Path, str]:
        """Create an isolated working clone/branch from the tenant bare repo and return base SHA."""
        self._validate_branch(branch)
        self._validate_branch(base_branch)
        bare = self.repo_path(tenant_id, repo_id)
        if not bare.exists():
            raise GitServiceError("Bare repository not found")

        resolved_wt = worktree_dir.resolve()
        if resolved_wt.exists():
            shutil.rmtree(resolved_wt)
        self._run_git(["clone", "--branch", base_branch, str(bare), str(resolved_wt)])
        base_sha = self._run_git(["rev-parse", "HEAD"], cwd=resolved_wt)
        self._run_git(["checkout", "-b", branch], cwd=resolved_wt)
        return resolved_wt, base_sha

    def compute_diff(self, tenant_id: UUID, repo_id: UUID, base_sha: str, head_sha: str) -> str:
        """Compute unified diff between two commits inside the tenant's bare repo."""
        bare = self.repo_path(tenant_id, repo_id)
        for sha in (base_sha, head_sha):
            if not re.fullmatch(COMMIT_SHA_PATTERN, sha):
                raise GitServiceError(f"Not a commit SHA: {sha!r}")
        return self._run_git(
            ["diff", "--end-of-options", f"{base_sha}..{head_sha}", "--"], cwd=bare
        )

    def check_mergeable(
        self, tenant_id: UUID, repo_id: UUID, source_branch: str, target_branch: str = "main"
    ) -> bool:
        """Check cleanly whether source_branch merges into target_branch without conflicts."""
        self._validate_branch(source_branch)
        self._validate_branch(target_branch)
        bare = self.repo_path(tenant_id, repo_id)
        proc = subprocess.run(
            ["git", "merge-tree", "--write-tree", target_branch, source_branch],
            cwd=bare,
            capture_output=True,
            text=True,
            check=False,
        )
        return proc.returncode == 0

    def _ensure_range_covers(self, bare: Path, base: str, target_branch: str, tip: str) -> None:
        if not re.fullmatch(COMMIT_SHA_PATTERN, base):
            raise GitServiceError(f"Not a commit SHA: {base!r}")
        branch_point = self._run_git(["merge-base", f"refs/heads/{target_branch}", tip], cwd=bare)
        try:
            self._run_git(
                ["merge-base", "--is-ancestor", "--end-of-options", base, branch_point], cwd=bare
            )
        except GitServiceError as exc:
            raise UnreviewedRangeError(f"{base} is after the branch point") from exc

    def merge_branch(
        self,
        tenant_id: UUID,
        repo_id: UUID,
        source_branch: str,
        expected_sha: str,
        target_branch: str = "main",
        message: str = "Merge Change Request",
        reviewed_base: str | None = None,
    ) -> str:
        """Merge the reviewed commit of source_branch into target_branch and push to bare.

        Raises BranchMovedError if the branch tip is no longer `expected_sha`, and
        UnreviewedRangeError if `reviewed_base` is not at or before the branch point.
        """
        self._validate_branch(source_branch)
        self._validate_branch(target_branch)
        bare = self.repo_path(tenant_id, repo_id)
        tip = self._run_git(
            ["rev-parse", "--verify", "--end-of-options", f"refs/heads/{source_branch}^{{commit}}"],
            cwd=bare,
        )
        if not re.fullmatch(COMMIT_SHA_PATTERN, expected_sha) or not tip.startswith(
            expected_sha.lower()
        ):
            raise BranchMovedError(f"{source_branch} is at {tip}, reviewed {expected_sha}")
        if reviewed_base is not None:
            self._ensure_range_covers(bare, reviewed_base, target_branch, tip)
        merge_dir = bare.parent / f"_merge_{repo_id}_{source_branch.replace('/', '_')}"
        try:
            self._run_git(["clone", "--branch", target_branch, str(bare), str(merge_dir)])
            self._run_git(["config", "user.name", "Factory Merge"], cwd=merge_dir)
            self._run_git(["config", "user.email", "merge@local"], cwd=merge_dir)
            self._run_git(
                ["merge", "--no-ff", tip, "-m", message],
                cwd=merge_dir,
            )
            merged_sha = self._run_git(["rev-parse", "HEAD"], cwd=merge_dir)
            self._run_git(["push", "origin", target_branch], cwd=merge_dir)
            return merged_sha
        finally:
            shutil.rmtree(merge_dir, ignore_errors=True)
