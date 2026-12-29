WITH books (title, author, first_publish_year, isbn, publisher, publish_year, page_count) AS (
    VALUES
        ('The Hobbit', 'J. R. R. Tolkien', 1937, '9780547928227', 'Mariner Books', 2012, 300),
        ('Dune', 'Frank Herbert', 1965, '9780441172719', 'Ace', 1990, 535),
        ('1984', 'George Orwell', 1949, '9780451524935', 'Signet Classic', 1961, 328)
),
new_books AS (
    SELECT * FROM books WHERE NOT EXISTS (SELECT 1 FROM editions WHERE editions.isbn = books.isbn)
),
new_works AS (
    INSERT INTO works (title, author, first_publish_year)
    SELECT title, author, first_publish_year FROM new_books
    RETURNING id, title
)
INSERT INTO editions (work_id, isbn, publisher, publish_year, page_count, language, format)
SELECT new_works.id, isbn, publisher, publish_year, page_count, 'eng', 'print'
FROM new_books
JOIN new_works USING (title);
