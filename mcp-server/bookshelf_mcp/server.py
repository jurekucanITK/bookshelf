import json
import logging
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Annotated, Any, Literal

from mcp.server.mcpserver import MCPServer
from mcp.server.mcpserver.exceptions import ResourceError, ToolError
from mcp.types import ToolAnnotations
from pydantic import Field

from bookshelf_mcp.client import BookshelfClient
from bookshelf_mcp.config import load_settings
from bookshelf_mcp.errors import BookshelfError

DATA_MODEL_PATH = Path(__file__).with_name("data_model.md")

INSTRUCTIONS = (
    "Tools for the BookShelf app (home library and reading tracker). All calls run as a "
    "separate agent user, never as a real user. Read bookshelf://data-model first: reading "
    "status, rating and progress belong to a work (work_id), ownership to an edition "
    "(edition_id)."
)

READ_ONLY = ToolAnnotations(read_only_hint=True, open_world_hint=False)
WRITE = ToolAnnotations(read_only_hint=False, destructive_hint=False, open_world_hint=False)

ReadingStatus = Literal["want_to_read", "reading", "read"]
WorkId = Annotated[int, Field(gt=0, description="Work id (BookDetail.id, SearchResult.work_id)")]
EditionId = Annotated[int, Field(gt=0, description="Edition id (BookDetail.editions[].id)")]


def create_server(client: BookshelfClient) -> MCPServer:
    server = MCPServer("bookshelf", instructions=INSTRUCTIONS)

    async def call(method: str, path: str, **kwargs: Any) -> Any:
        try:
            return await client.request(method, path, **kwargs)
        except BookshelfError as exc:
            raise ToolError(str(exc)) from None

    @server.tool(
        annotations=READ_ONLY,
        description=(
            "Search books by title, author or ISBN in the BookShelf catalog, completed with "
            "Open Library. Use it to find a work_id before any other tool. A result without "
            "work_id is not in the catalog yet: import it with import_book using its "
            "openlibrary_key. An ISBN search also returns edition_id of that exact edition."
        ),
    )
    async def search_books(
        query: Annotated[
            str,
            Field(min_length=4, max_length=200, description="Title, author or ISBN"),
        ],
    ) -> dict[str, Any]:
        result = await call("GET", "/books/search", params={"q": query})
        if result.get("openlibrary_error"):
            result["note"] = "Open Library unavailable, catalog results only"
        return result

    @server.tool(
        annotations=READ_ONLY,
        description=(
            "Get a work from the catalog with its approved editions (publisher, year, "
            "page_count, format). Use it to choose an edition_id for add_to_library or "
            "update_progress."
        ),
    )
    async def get_book(work_id: WorkId) -> dict[str, Any]:
        return await call("GET", f"/books/{work_id}")

    @server.tool(
        annotations=READ_ONLY,
        description=(
            "List the agent user's books that have a reading status, newest first, with "
            "reading sessions (dates, edition, current_page), rating and review. Optionally "
            "filter by one status."
        ),
    )
    async def list_reading(
        status: Annotated[
            ReadingStatus | None, Field(description="Only books with this status")
        ] = None,
    ) -> list[dict[str, Any]]:
        return await call("GET", "/reading", params={"status": status})

    @server.tool(
        annotations=WRITE,
        description=(
            "Save a work from Open Library into the BookShelf catalog (or return it if it is "
            "already there). Use it for a search_books result without work_id. Returns the "
            "work: id is the work_id, editions[].id are edition ids."
        ),
    )
    async def import_book(
        openlibrary_key: Annotated[
            str,
            Field(pattern=r"^/works/OL\d+W$", description="Open Library work key, /works/OL…W"),
        ],
    ) -> dict[str, Any]:
        return await call("POST", "/books/import", json={"openlibrary_key": openlibrary_key})

    @server.tool(
        annotations=WRITE,
        description=(
            "Add an edition the agent user owns to its library. Ownership is per edition, not "
            "per work. If the edition is already owned the call fails; repeat it with "
            "confirm_duplicate=true only to add another copy. Height and thickness are kept "
            "only for print editions."
        ),
    )
    async def add_to_library(
        edition_id: EditionId,
        location: Annotated[
            str | None, Field(max_length=200, description="E.g. 'living room, shelf 2'")
        ] = None,
        notes: Annotated[str | None, Field(max_length=2000, description="Private notes")] = None,
        height_mm: Annotated[int | None, Field(gt=0, le=1000, description="Height in mm")] = None,
        thickness_mm: Annotated[
            int | None, Field(gt=0, le=500, description="Spine thickness in mm")
        ] = None,
        confirm_duplicate: Annotated[
            bool, Field(description="Add another copy of an edition already owned")
        ] = False,
    ) -> dict[str, Any]:
        body = {
            "edition_id": edition_id,
            "location": location,
            "notes": notes,
            "height_mm": height_mm,
            "thickness_mm": thickness_mm,
            "confirm_duplicate": confirm_duplicate,
        }
        return await call("POST", "/library", json=body)

    @server.tool(
        annotations=WRITE,
        description=(
            "Set the reading status of a work (the book does not need to be in the library). "
            "'reading' starts a new reading session (a re-read keeps earlier ones) and "
            "preselects the owned edition; 'read' finishes the open session; 'want_to_read' "
            "drops the open session. day is the start date for 'reading' and the finish date "
            "for 'read' (default today) and cannot be in the future."
        ),
    )
    async def set_reading_status(
        work_id: WorkId,
        status: Annotated[ReadingStatus, Field(description="New reading status")],
        day: Annotated[date | None, Field(description="Start or finish date, YYYY-MM-DD")] = None,
    ) -> dict[str, Any]:
        body = {"status": status, "day": day.isoformat() if day else None}
        return await call("PUT", f"/reading/{work_id}", json=body)

    @server.tool(
        annotations=WRITE,
        description=(
            "Record how far the agent user is in a book it is currently reading (status "
            "'reading' with an open session). Send exactly one of page or percent; percent is "
            "converted to a page and needs an edition with a known page_count. Without "
            "edition_id the edition of the open session is kept; a different edition_id "
            "switches the edition (it must belong to the same work)."
        ),
    )
    async def update_progress(
        work_id: WorkId,
        page: Annotated[int | None, Field(ge=0, description="Current page")] = None,
        percent: Annotated[
            Decimal | None,
            Field(ge=0, le=100, decimal_places=2, description="Progress in percent, 0-100"),
        ] = None,
        edition_id: Annotated[
            int | None, Field(gt=0, description="Edition being read; default: keep current")
        ] = None,
    ) -> dict[str, Any]:
        if (page is None) == (percent is None):
            raise ToolError("Send exactly one of page or percent.")
        if edition_id is None:
            entry = await call("GET", f"/reading/{work_id}")
            sessions = entry.get("sessions", []) if entry else []
            current = next((s for s in sessions if s.get("finished_at") is None), None)
            edition_id = current.get("edition_id") if current else None

        body: dict[str, Any] = {"edition_id": edition_id}
        if page is not None:
            body["page"] = page
        else:
            body["percent"] = str(percent)
        return await call("PUT", f"/reading/{work_id}/progress", json=body)

    @server.resource(
        "bookshelf://data-model",
        name="data-model",
        description="BookShelf data model and rules that the API enforces",
        mime_type="text/markdown",
    )
    def data_model() -> str:
        return DATA_MODEL_PATH.read_text(encoding="utf-8")

    @server.resource(
        "bookshelf://me",
        name="me",
        description="The signed-in agent user (GET /users/me)",
        mime_type="application/json",
    )
    async def me() -> str:
        try:
            return json.dumps(await client.request("GET", "/users/me"))
        except BookshelfError as exc:
            raise ResourceError(str(exc)) from None

    return server


def main() -> None:
    logging.getLogger("httpx").setLevel(logging.WARNING)
    create_server(BookshelfClient(load_settings())).run()
