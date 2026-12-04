# BookShelf data model

BookShelf is a home library and reading tracker. You act as a separate agent user and see and
change only that user's data; another user's record looks like it does not exist (404).

## Work and edition

- **Work** (`work_id`): the book as content (title, author, genre, series, description,
  `openlibrary_key` such as `/works/OL66554W`). Reading status, reading sessions, rating and
  review belong to the work.
- **Edition** (`edition_id`): a concrete edition of a work (ISBN, publisher, year, `page_count`,
  language, `format`: `print` / `ebook` / `audiobook`). Ownership belongs to the edition.
  Editions come from Open Library; an edition with status `pending` (added by hand) is visible
  only to the user who added it until an admin approves it.
- Importing from Open Library links the edition to an existing work by `openlibrary_key`.

## Library

- **LibraryBook**: an edition the user owns, with private `location`, `notes`, `height_mm` and
  `thickness_mm` (dimensions only for print). A user can own several editions of one work and
  several copies of one edition (a second copy needs `confirm_duplicate=true`).
- A library book can have at most one active loan.

## Reading

- **ReadingEntry**: one per (user, work), whatever the number of editions or reads. Fields:
  `status` (`want_to_read` / `reading` / `read`), `rating`, `review`.
- **ReadingSession**: one read of the work (`started_at`, `finished_at`, `edition_id`,
  `current_page`). An open session has no `finished_at`; an entry has at most one open session.
- Status transitions:
  - `reading` without an open session starts a new one (a re-read keeps the earlier sessions)
    and preselects the edition of the most recently added owned copy of the work,
  - `read` finishes the open session (or stores a finished read when only a date is given),
  - `want_to_read` drops the open session; finished sessions stay.
- Dates cannot be in the future; a finish date cannot be before the start date.
- The yearly goal counts sessions finished in that year, re-reads included.

## Rating and review (spec 001)

- Allowed only when the work has status `read`; otherwise `409 not_read`.
- `rating` is 0 to 5 in steps of 0.25 (e.g. 3.75); `review` is optional, at most 5000 characters.
- Saving again overwrites; changing the status later keeps rating and review.

## Reading progress (spec 002)

- Only for the open session of a work with status `reading`; otherwise `409 not_reading`.
- The edition must belong to the same work. Changing the edition clears the stored page.
- Send a page (0 or more, at most the edition's `page_count`) or a percent (0-100). A percent
  is converted to a page rounding half up (50% of 349 pages is page 175) and needs an edition
  with a known `page_count`. Only the page is stored.
- Without an edition or with an unknown `page_count`, any page of 0 or more is accepted.
- A finished session keeps its last page and cannot be changed.

## Typical flow

1. `search_books` by title, author or ISBN.
2. `import_book` for a result without `work_id` (use its `openlibrary_key`).
3. `get_book` to pick an `edition_id`.
4. `add_to_library` with that `edition_id`.
5. `set_reading_status` with `reading`.
6. `update_progress` with a page or percent; `set_reading_status` with `read` when finished.
