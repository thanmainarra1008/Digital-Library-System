# Digital Library System — API Documentation

Base URL (local): `http://127.0.0.1:5000`

These endpoints are implemented in `backend/app.py`. Database setup is required first.

## 1. Health check
`GET /api/health`
Returns database connectivity status.

## 2. List/search books
`GET /api/books`
Optional query: `?search=alchemist`
Returns book ID, title, author, ISBN, category and available copy count.

## 3. Get one book
`GET /api/books/{book_id}`
Returns one book or `404` if it does not exist.

## 4. Add a book
`POST /api/books`
Content-Type: `application/json`
```json
{
  "title": "Clean Code",
  "author": "Robert C. Martin",
  "isbn": "9780132350884",
  "category_id": 3,
  "copies": 2
}
```
Returns `201` and the new `book_id`.

## 5. Borrow a book
`POST /api/loans`
Content-Type: `application/json`
```json
{"member_id": 1, "book_id": 1}
```
Returns `201` and `loan_id`. Returns `409` if no available copy exists and `404` if the member does not exist.

## 6. Return a book
`PATCH /api/loans/{loan_id}/return`
Marks the loan returned and makes its copy available again.

## Common status codes
- `200` success
- `201` resource created
- `400` invalid input
- `404` record not found
- `409` conflict (e.g. no copies available)
- `503` database unavailable

## Authentication/security note
This is an educational PBL starter implementation. Authentication, role-based authorization, CSRF protection, rate limiting, production deployment configuration and full audit logging are not implemented. Do not expose it as a production library service without adding and testing those controls.
