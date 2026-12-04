class BookshelfError(Exception):
    """Napaka, ki jo orodje vrne agentu kot besedilo."""


API_EXPLANATIONS = {
    "already_owned": (
        "You already own this edition. Call add_to_library again with "
        "confirm_duplicate=true to add another copy."
    ),
    "not_reading": (
        "Progress can only be updated while the book has status 'reading' with an open "
        "reading session. Use set_reading_status first."
    ),
    "not_registered": (
        "The agent user is not registered in BookShelf. Sign in once in the frontend "
        "with the agent account and choose a username."
    ),
    "not_read": "Rating and review need the book to have status 'read'.",
    "already_loaned": "This copy is already loaned out.",
}

LOGIN_FAILED = (
    "Agent login failed: check BOOKSHELF_AGENT_EMAIL and BOOKSHELF_AGENT_PASSWORD."
)

FIREBASE_MESSAGES = {
    "EMAIL_NOT_FOUND": LOGIN_FAILED,
    "INVALID_PASSWORD": LOGIN_FAILED,
    "INVALID_LOGIN_CREDENTIALS": LOGIN_FAILED,
    "INVALID_EMAIL": LOGIN_FAILED,
    "USER_DISABLED": "Agent login failed: the agent account is disabled in Firebase.",
    "TOO_MANY_ATTEMPTS_TRY_LATER": (
        "Agent login failed: too many attempts. Try again later."
    ),
    "API_KEY_INVALID": "Agent login failed: BOOKSHELF_FIREBASE_API_KEY is not valid.",
}


def _validation_item(item: object) -> str:
    """Ena napaka Pydantic: polje brez predpone (body, query, path) in sporocilo."""
    if not isinstance(item, dict):
        return str(item)
    loc = [str(part) for part in item.get("loc", [])]
    field = ".".join(loc[1:] or loc)
    message = item.get("msg", "invalid value")
    return f"{field}: {message}" if field else message


def translate(status: int, body: object, reason: str = "") -> str:
    """Sporocilo za odgovor backenda z napako (body je JSON ali None)."""
    prefix = f"BookShelf API error {status}: "
    detail = body.get("detail") if isinstance(body, dict) else None
    if isinstance(detail, str):
        return prefix + API_EXPLANATIONS.get(detail, detail)
    if isinstance(detail, list) and detail:
        return prefix + "; ".join(_validation_item(item) for item in detail)
    return prefix + (reason or "Unexpected response")


def _firebase_code(body: object) -> str:
    error = body.get("error") if isinstance(body, dict) else None
    if isinstance(error, str):
        return error.upper()
    if not isinstance(error, dict):
        return ""
    for detail in error.get("details") or []:
        if isinstance(detail, dict) and detail.get("reason") == "API_KEY_INVALID":
            return "API_KEY_INVALID"
    message = str(error.get("message") or "")
    if message.startswith("API key not valid"):
        return "API_KEY_INVALID"
    return message.split(" ", 1)[0]


def translate_firebase(body: object) -> str:
    """Sporocilo za neuspelo prijavo ali osvezitev v Firebase."""
    code = _firebase_code(body)
    if code in FIREBASE_MESSAGES:
        return FIREBASE_MESSAGES[code]
    return f"Agent login failed: {code or 'unexpected response from Firebase'}."


def connection_error(api_url: str) -> str:
    return f"BookShelf API is not reachable at {api_url}. Is `docker compose up` running?"
