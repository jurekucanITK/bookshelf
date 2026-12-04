"""Testi API-ja: iskanje, knjiznica, posoje in branje."""

from datetime import date

from sqlalchemy import func, select

from app.models import Edition, ReadingEntry, Work
from app.services import openlibrary


def test_search_requires_four_characters(client):
    response = client.get("/books/search", params={"q": "abc"})

    assert response.status_code == 422


def test_search_by_isbn_returns_catalog_edition(client, edition):
    response = client.get("/books/search", params={"q": "978-0-7653-1178-8"})

    assert response.status_code == 200
    results = response.json()["results"]
    assert len(results) == 1
    assert results[0]["edition_id"] == edition.id
    assert results[0]["work_id"] == edition.work_id
    assert results[0]["isbn"] == "9780765311788"


def test_search_adds_openlibrary_results_without_duplicates(client, edition, monkeypatch):
    def fake_search(query, limit):
        return [
            {"openlibrary_key": "/works/OL5738148W", "title": "The Final Empire",
             "author": "Brandon Sanderson"},
            {"openlibrary_key": "/works/OL5738150W", "title": "The Well of Ascension",
             "author": "Brandon Sanderson"},
        ]

    monkeypatch.setattr(openlibrary, "search", fake_search)
    response = client.get("/books/search", params={"q": "final empire"})

    assert response.status_code == 200
    results = response.json()["results"]
    assert [r["openlibrary_key"] for r in results] == ["/works/OL5738148W", "/works/OL5738150W"]
    assert results[0]["work_id"] == edition.work_id
    assert results[1]["work_id"] is None


def test_library_duplicate_needs_confirmation(client, user, edition):
    first = client.post("/library", json={"edition_id": edition.id})
    again = client.post("/library", json={"edition_id": edition.id})
    confirmed = client.post(
        "/library", json={"edition_id": edition.id, "confirm_duplicate": True}
    )

    assert first.status_code == 201
    assert again.status_code == 409
    assert again.json()["detail"] == "already_owned"
    assert confirmed.status_code == 201
    assert len(client.get("/library").json()) == 2


def test_loan_return_and_history(client, user, edition):
    book_id = client.post("/library", json={"edition_id": edition.id}).json()["id"]

    loan = client.post(f"/library/{book_id}/loans", json={"borrower_name": "Ana"})
    assert loan.status_code == 201
    second = client.post(f"/library/{book_id}/loans", json={"borrower_name": "Bor"})
    assert second.status_code == 409
    assert second.json()["detail"] == "already_loaned"

    returned = client.post(f"/loans/{loan.json()['id']}/return", json={})
    assert returned.status_code == 200
    assert returned.json()["returned_at"] == date.today().isoformat()

    again = client.post(f"/library/{book_id}/loans", json={"borrower_name": "Bor"})
    assert again.status_code == 201

    history = client.get("/loans", params={"active": "false"}).json()
    assert [h["id"] for h in history] == [loan.json()["id"]]
    assert history[0]["borrower_name"] == "Ana"


def test_finished_book_counts_towards_goal(client, user, edition):
    work_id = edition.work_id
    assert client.put(f"/reading/{work_id}", json={"status": "reading"}).status_code == 200

    response = client.put(f"/reading/{work_id}", json={"status": "read"})

    assert response.status_code == 200
    entry = response.json()
    assert entry["status"] == "read"
    assert len(entry["sessions"]) == 1
    assert entry["sessions"][0]["finished_at"] == date.today().isoformat()

    year = date.today().year
    goal = client.put(f"/goals/{year}", json={"target_books": 12})
    assert goal.status_code == 200
    assert goal.json() == {"year": year, "target_books": 12, "read_count": 1}


def _mark_read(client, work_id):
    response = client.put(f"/reading/{work_id}", json={"status": "read"})
    assert response.status_code == 200


def test_review_for_read_book_is_saved(client, user, edition):
    _mark_read(client, edition.work_id)

    response = client.put(
        f"/reading/{edition.work_id}/review", json={"rating": "4.25", "review": "Great heist."}
    )

    assert response.status_code == 200
    assert response.json()["rating"] == "4.25"
    assert response.json()["review"] == "Great heist."


def test_review_for_unread_book_returns_409(client, user, edition):
    client.put(f"/reading/{edition.work_id}", json={"status": "reading"})

    response = client.put(f"/reading/{edition.work_id}/review", json={"rating": "4"})

    assert response.status_code == 409
    assert response.json()["detail"] == "not_read"


def test_review_without_reading_status_returns_404(client, user, edition):
    response = client.put(f"/reading/{edition.work_id}/review", json={"rating": "4"})

    assert response.status_code == 404


def test_review_accepts_quarter_step_rating(client, user, edition):
    _mark_read(client, edition.work_id)

    response = client.put(f"/reading/{edition.work_id}/review", json={"rating": "3.75"})

    assert response.status_code == 200
    assert response.json()["rating"] == "3.75"


def test_review_rejects_rating_between_steps(client, user, edition):
    _mark_read(client, edition.work_id)

    response = client.put(f"/reading/{edition.work_id}/review", json={"rating": "3.3"})

    assert response.status_code == 422


def test_review_rejects_rating_above_five(client, user, edition):
    _mark_read(client, edition.work_id)

    response = client.put(f"/reading/{edition.work_id}/review", json={"rating": "5.25"})

    assert response.status_code == 422


def test_rating_without_review_is_saved(client, user, edition):
    _mark_read(client, edition.work_id)

    response = client.put(f"/reading/{edition.work_id}/review", json={"rating": "2.5"})

    assert response.status_code == 200
    assert response.json()["rating"] == "2.50"
    assert response.json()["review"] is None


def test_review_without_rating_is_saved(client, user, edition):
    _mark_read(client, edition.work_id)

    response = client.put(f"/reading/{edition.work_id}/review", json={"review": "Loved it."})

    assert response.status_code == 200
    assert response.json()["rating"] is None
    assert response.json()["review"] == "Loved it."


def test_review_accepts_5000_characters(client, user, edition):
    _mark_read(client, edition.work_id)

    response = client.put(f"/reading/{edition.work_id}/review", json={"review": "a" * 5000})

    assert response.status_code == 200
    assert len(response.json()["review"]) == 5000


def test_review_rejects_5001_characters(client, user, edition):
    _mark_read(client, edition.work_id)

    response = client.put(f"/reading/{edition.work_id}/review", json={"review": "a" * 5001})

    assert response.status_code == 422


def test_review_save_again_overwrites_previous(client, user, edition, db):
    _mark_read(client, edition.work_id)
    client.put(f"/reading/{edition.work_id}/review", json={"rating": "2", "review": "Meh."})

    response = client.put(
        f"/reading/{edition.work_id}/review", json={"rating": "4.5", "review": "Better twice."}
    )

    assert response.status_code == 200
    entry = client.get(f"/reading/{edition.work_id}").json()
    assert entry["rating"] == "4.50"
    assert entry["review"] == "Better twice."
    assert db.scalar(select(func.count()).select_from(ReadingEntry)) == 1


def test_review_kept_after_status_change(client, user, edition):
    work_id = edition.work_id
    _mark_read(client, work_id)
    client.put(f"/reading/{work_id}/review", json={"rating": "4", "review": "Reread soon."})

    client.put(f"/reading/{work_id}", json={"status": "reading"})
    while_reading = client.get(f"/reading/{work_id}").json()
    client.put(f"/reading/{work_id}", json={"status": "read"})
    read_again = client.get(f"/reading/{work_id}").json()

    assert while_reading["rating"] == "4.00"
    assert while_reading["review"] == "Reread soon."
    assert read_again["rating"] == "4.00"
    assert read_again["review"] == "Reread soon."


def test_review_of_other_user_is_not_returned(client, user, other_entry):
    response = client.get(f"/reading/{other_entry.work_id}")

    assert response.status_code == 200
    assert response.json() is None


def test_review_update_of_other_user_returns_404(client, user, other_entry, db):
    response = client.put(
        f"/reading/{other_entry.work_id}/review", json={"rating": "1", "review": "Hacked"}
    )

    assert response.status_code == 404
    db.refresh(other_entry)
    assert str(other_entry.rating) == "4.00"
    assert other_entry.review == "Not yours"


def test_review_delete_keeps_book_read(client, user, edition):
    work_id = edition.work_id
    client.put(f"/reading/{work_id}", json={"status": "reading"})
    _mark_read(client, work_id)
    client.put(f"/reading/{work_id}/review", json={"rating": "3", "review": "Fine."})

    response = client.delete(f"/reading/{work_id}/review")

    assert response.status_code == 204
    entry = client.get(f"/reading/{work_id}").json()
    assert entry["status"] == "read"
    assert entry["rating"] is None
    assert entry["review"] is None
    assert len(entry["sessions"]) == 1


def test_review_delete_of_other_user_returns_404(client, user, other_entry, db):
    response = client.delete(f"/reading/{other_entry.work_id}/review")

    assert response.status_code == 404
    db.refresh(other_entry)
    assert str(other_entry.rating) == "4.00"
    assert other_entry.review == "Not yours"


def _start_reading(client, work_id):
    response = client.put(f"/reading/{work_id}", json={"status": "reading"})
    assert response.status_code == 200


def _open_session(entry):
    return next(s for s in entry["sessions"] if s["finished_at"] is None)


def test_progress_while_reading_is_saved(client, user, paged_edition):
    _start_reading(client, paged_edition.work_id)

    response = client.put(
        f"/reading/{paged_edition.work_id}/progress",
        json={"edition_id": paged_edition.id, "page": 120},
    )

    assert response.status_code == 200
    session = _open_session(response.json())
    assert session["edition_id"] == paged_edition.id
    assert session["current_page"] == 120


def test_progress_for_want_to_read_returns_409(client, user, edition):
    client.put(f"/reading/{edition.work_id}", json={"status": "want_to_read"})

    response = client.put(f"/reading/{edition.work_id}/progress", json={"page": 10})

    assert response.status_code == 409
    assert response.json()["detail"] == "not_reading"


def test_progress_for_read_book_returns_409(client, user, edition):
    _start_reading(client, edition.work_id)
    _mark_read(client, edition.work_id)

    response = client.put(f"/reading/{edition.work_id}/progress", json={"page": 10})

    assert response.status_code == 409
    assert response.json()["detail"] == "not_reading"


def test_progress_without_reading_status_returns_404(client, user, edition):
    response = client.put(f"/reading/{edition.work_id}/progress", json={"page": 10})

    assert response.status_code == 404


def test_progress_accepts_edition_of_same_work(client, user, edition):
    _start_reading(client, edition.work_id)

    response = client.put(
        f"/reading/{edition.work_id}/progress", json={"edition_id": edition.id}
    )

    assert response.status_code == 200
    assert _open_session(response.json())["edition_id"] == edition.id


def test_progress_rejects_edition_of_other_work(client, user, edition, db):
    other_work = Work(title="The Hobbit", author="J. R. R. Tolkien")
    other_work.editions.append(Edition(page_count=310))
    db.add(other_work)
    db.commit()
    _start_reading(client, edition.work_id)

    response = client.put(
        f"/reading/{edition.work_id}/progress",
        json={"edition_id": other_work.editions[0].id, "page": 10},
    )

    assert response.status_code == 422


def test_progress_edition_change_clears_page(client, user, edition, paged_edition):
    work_id = edition.work_id
    _start_reading(client, work_id)
    client.put(
        f"/reading/{work_id}/progress", json={"edition_id": paged_edition.id, "page": 200}
    )

    response = client.put(f"/reading/{work_id}/progress", json={"edition_id": edition.id})

    assert response.status_code == 200
    session = _open_session(response.json())
    assert session["edition_id"] == edition.id
    assert session["current_page"] is None


def test_progress_rejects_negative_page(client, user, edition):
    _start_reading(client, edition.work_id)

    response = client.put(f"/reading/{edition.work_id}/progress", json={"page": -1})

    assert response.status_code == 422


def test_progress_rejects_page_above_page_count(client, user, paged_edition):
    _start_reading(client, paged_edition.work_id)

    response = client.put(
        f"/reading/{paged_edition.work_id}/progress",
        json={"edition_id": paged_edition.id, "page": 350},
    )

    assert response.status_code == 422


def test_progress_without_edition_accepts_any_page(client, user, edition):
    _start_reading(client, edition.work_id)

    response = client.put(
        f"/reading/{edition.work_id}/progress", json={"edition_id": None, "page": 5000}
    )

    assert response.status_code == 200
    assert _open_session(response.json())["current_page"] == 5000


def test_reading_status_returns_progress(client, user, paged_edition):
    work_id = paged_edition.work_id
    _start_reading(client, work_id)
    client.put(f"/reading/{work_id}/progress", json={"edition_id": paged_edition.id, "page": 175})

    response = client.get(f"/reading/{work_id}")

    assert response.status_code == 200
    session = _open_session(response.json())
    assert session["current_page"] == 175
    assert session["edition"]["page_count"] == 349


def test_progress_percent_is_converted_to_page(client, user, paged_edition):
    _start_reading(client, paged_edition.work_id)

    response = client.put(
        f"/reading/{paged_edition.work_id}/progress",
        json={"edition_id": paged_edition.id, "percent": "50"},
    )

    assert response.status_code == 200
    assert _open_session(response.json())["current_page"] == 175


def test_progress_rejects_percent_above_100(client, user, paged_edition):
    _start_reading(client, paged_edition.work_id)

    response = client.put(
        f"/reading/{paged_edition.work_id}/progress",
        json={"edition_id": paged_edition.id, "percent": "100.5"},
    )

    assert response.status_code == 422


def test_progress_rejects_page_and_percent_together(client, user, paged_edition):
    _start_reading(client, paged_edition.work_id)

    response = client.put(
        f"/reading/{paged_edition.work_id}/progress",
        json={"edition_id": paged_edition.id, "page": 100, "percent": "50"},
    )

    assert response.status_code == 422


def test_progress_without_page_count_rejects_percent(client, user, edition):
    _start_reading(client, edition.work_id)

    response = client.put(
        f"/reading/{edition.work_id}/progress",
        json={"edition_id": edition.id, "percent": "50"},
    )

    assert response.status_code == 422


def test_start_reading_preselects_owned_edition(client, user, paged_edition):
    client.post("/library", json={"edition_id": paged_edition.id})

    response = client.put(f"/reading/{paged_edition.work_id}", json={"status": "reading"})

    assert response.status_code == 200
    assert _open_session(response.json())["edition_id"] == paged_edition.id


def test_progress_last_page_keeps_reading_status(client, user, paged_edition):
    _start_reading(client, paged_edition.work_id)

    response = client.put(
        f"/reading/{paged_edition.work_id}/progress",
        json={"edition_id": paged_edition.id, "page": 349},
    )

    assert response.status_code == 200
    assert response.json()["status"] == "reading"
    assert _open_session(response.json())["current_page"] == 349


def test_finishing_keeps_last_page(client, user, paged_edition):
    work_id = paged_edition.work_id
    _start_reading(client, work_id)
    client.put(f"/reading/{work_id}/progress", json={"edition_id": paged_edition.id, "page": 349})

    finished = client.put(f"/reading/{work_id}", json={"status": "read"})
    again = client.put(f"/reading/{work_id}/progress", json={"page": 10})

    assert finished.status_code == 200
    session = finished.json()["sessions"][0]
    assert session["finished_at"] is not None
    assert session["current_page"] == 349
    assert again.status_code == 409


def test_progress_of_other_user_returns_404(client, user, other_reading, db):
    response = client.put(
        f"/reading/{other_reading.reading_entry.work_id}/progress", json={"page": 1}
    )

    assert response.status_code == 404
    db.refresh(other_reading)
    assert other_reading.current_page == 50


def test_progress_of_other_user_is_not_returned(client, user, other_reading):
    response = client.get(f"/reading/{other_reading.reading_entry.work_id}")

    assert response.status_code == 200
    assert response.json() is None
