"""API error localisation (English canonical, Hungarian translation).

Handlers raise `ApiError(status, code, **params)`. The response carries a stable
machine-readable `code` and a `detail` message in the language negotiated from the
`Accept-Language` header (English when absent or unsupported).
"""

from __future__ import annotations

from collections.abc import Mapping

from fastapi import HTTPException, Request
from fastapi.responses import JSONResponse

DEFAULT_LANGUAGE = "en"
SUPPORTED_LANGUAGES = ("en", "hu")

MESSAGES: dict[str, dict[str, str]] = {
    "en": {
        "token_invalid_format": "Invalid token format",
        "token_invalid_signature": "Invalid token signature",
        "token_expired": "Token expired",
        "token_malformed": "Malformed token payload",
        "auth_header_missing": "Missing or invalid Authorization header",
        "role_cannot_write": "This role cannot perform write operations",
        "branch_name_invalid": "The source branch must be named wo/{number}-<slug>",
        "self_merge_forbidden": "You cannot merge a Change Request you submitted",
        "self_audit_forbidden": "You cannot audit a Change Request you submitted",
        "audit_requires_auditor": "Only an auditor token can record an audit report",
        "audit_stale": "The audit report is for another commit than the Change Request head",
        "audit_missing": "The Change Request has no audit report for its current head",
        "audit_blocking": "The audit report blocks this Change Request",
        "audit_range_incomplete": "The branch has commits outside the audited base..head range",
        "repo_not_found": "Repository not found",
        "work_order_not_found": "Work order not found",
        "change_request_not_found": "Change request not found",
        "change_request_not_open": "CR is not open",
        "merge_requires_human": "Human approval is required to merge Change Requests",
        "invalid_transition": "Invalid transition {from_state} -> {to_state}",
        "invalid_close_result": "Result '{result}' is not valid when closing from '{from_state}'",
        "lock_held": "Branch lock already held by {holder_kind}:{holder_id}",
        "lock_release_forbidden": "Cannot release a branch lock owned by another holder",
        "merge_invalid_state": "A Change Request cannot be merged while the work order is {state}",
        "branch_moved": "The branch changed after it was submitted; submit it again for review",
        "git_error": "{message}",
    },
    "hu": {
        "token_invalid_format": "Érvénytelen tokenformátum",
        "token_invalid_signature": "Érvénytelen tokenaláírás",
        "token_expired": "A token lejárt",
        "token_malformed": "Hibás tokentartalom",
        "auth_header_missing": "Hiányzó vagy érvénytelen Authorization fejléc",
        "role_cannot_write": "Ezzel a szerepkörrel nem lehet írási műveletet végezni",
        "branch_name_invalid": "A forráság neve wo/{number}-<slug> alakú legyen",
        "self_merge_forbidden": "Az általad beadott Change Requestet nem egyesítheted",
        "self_audit_forbidden": "Az általad beadott Change Requestet nem auditálhatod",
        "audit_requires_auditor": "Auditjelentést csak auditor token rögzíthet",
        "audit_stale": "Az auditjelentés nem a Change Request aktuális commitjára vonatkozik",
        "audit_missing": "A Change Request aktuális commitjához nincs auditjelentés",
        "audit_blocking": "Az auditjelentés blokkolja ezt a Change Requestet",
        "audit_range_incomplete": "Az ágon az auditált base..head tartományon kívüli commit van",
        "repo_not_found": "A tároló nem található",
        "work_order_not_found": "A munkarend nem található",
        "change_request_not_found": "A Change Request nem található",
        "change_request_not_open": "A Change Request nem nyitott",
        "merge_requires_human": "A Change Request egyesítéséhez emberi jóváhagyás szükséges",
        "invalid_transition": "Érvénytelen állapotváltás: {from_state} -> {to_state}",
        "invalid_close_result": (
            "A(z) '{result}' eredmény nem érvényes '{from_state}' állapotból történő lezáráskor"
        ),
        "lock_held": "Az ágzárat már {holder_kind}:{holder_id} birtokolja",
        "lock_release_forbidden": "Másik birtokos ágzára nem oldható fel",
        "merge_invalid_state": (
            "A Change Request nem egyesíthető, amíg a munkarend állapota: {state}"
        ),
        "branch_moved": "Az ág megváltozott a beadás óta; add be újra átvizsgálásra",
        "git_error": "{message}",
    },
}


def negotiate_language(accept_language: str | None) -> str:
    """Pick the best supported language from an Accept-Language header (q-values honoured)."""
    if not accept_language:
        return DEFAULT_LANGUAGE
    candidates: list[tuple[float, int, str]] = []
    for index, part in enumerate(accept_language.split(",")):
        tag, *params = (piece.strip() for piece in part.split(";"))
        quality = 1.0
        for param in params:
            if param.startswith("q="):
                try:
                    quality = float(param[2:])
                except ValueError:
                    quality = 0.0
        base = tag.lower().split("-")[0]
        if base in SUPPORTED_LANGUAGES and quality > 0:
            candidates.append((-quality, index, base))
    return min(candidates)[2] if candidates else DEFAULT_LANGUAGE


def translate(
    code: str, language: str = DEFAULT_LANGUAGE, params: Mapping[str, object] | None = None
) -> str:
    template = MESSAGES.get(language, MESSAGES[DEFAULT_LANGUAGE]).get(
        code, MESSAGES[DEFAULT_LANGUAGE][code]
    )
    return template.format(**(params or {}))


class ApiError(HTTPException):
    """HTTPException with a stable error code; the message is localised at response time."""

    def __init__(self, status_code: int, code: str, **params: object) -> None:
        super().__init__(status_code=status_code, detail=translate(code, params=params))
        self.code = code
        self.params = params


async def api_error_handler(request: Request, exc: Exception) -> JSONResponse:
    assert isinstance(exc, ApiError)
    language = negotiate_language(request.headers.get("accept-language"))
    return JSONResponse(
        status_code=exc.status_code,
        content={"detail": translate(exc.code, language, exc.params), "code": exc.code},
        headers={"Content-Language": language},
    )
