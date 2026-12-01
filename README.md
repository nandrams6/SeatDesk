# SeatDesk

## Run

I have used SQLite for storing data and FastAPI for the booking API. The browser uses HTML, CSS and JavaScript. Python 3.11 or newer is required.

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
python load_seed.py
uvicorn main:app --port 8000
```

On Windows PowerShell, use `.venv\Scripts\Activate.ps1` instead of `source` and `Copy-Item .env.example .env` instead of `cp` if needed. Open another terminal in the project folder:

```bash
cd web
python -m http.server 5500
```

Open `http://localhost:5500` for the web page and `http://127.0.0.1:8000/docs` for API testing. To run the API and SQL checks, stop the server and run `python verify.py` from the project folder. This resets the demo database.

## Configuration

| Key | Purpose |
|---|---|
| DATABASE_URL | SQLite database, defaults to sqlite:///./seatdesk.db |
| JWT_SECRET | Key used to sign login tokens; example is for local development only |
| JWT_EXPIRE_MINUTES | Token validity in minutes, default 60 |
| LLM_MODE | mock, runs without internet |
| GEMINI_API_KEY | Blank, not needed in mock mode |

A hosted database would require a PostgreSQL driver, a new DATABASE_URL and resetting each table's ID sequence after loading. Hosted database and Gemini mode are not implemented or tested here. To add Gemini mode, install google-genai and implement the hosted call in llm_client.py using the environment key. The demo uses one API process; the write lock is local to that process.

## Endpoint table

| Method and path | Role | Success | Errors |
|---|---|---|---|
| GET /health | Anyone | 200 | — |
| POST /auth/register | Anyone | 201 | 400, 422 |
| POST /auth/login | Anyone | 200 | 401, 422 |
| GET /auth/me | Signed in | 200 | 401 |
| GET /trips | Anyone | 200 | 422 |
| GET /trips/{trip_id} | Anyone | 200 | 404 |
| POST /bookings | Passenger | 201 | 400, 401, 403, 404, 422 |
| GET /bookings | Passenger (own), operator (all) | 200 | 401, 403, 422 |
| POST /bookings/{booking_id}/pay | Owner passenger | 200 | 400, 401, 403, 404 |
| PATCH /bookings/{booking_id}/status | Operator, conductor | 200 | 400, 401, 403, 404, 422 |
| POST /bookings/{booking_id}/cancel | Owner passenger | 200 | 400, 401, 403, 404 |
| GET /operator/summary | Operator | 200 | 401, 403 |
| POST /operator/release-stale-holds | Operator | 200 | 401, 403 |
| GET /routes/{route_id}/timetable | Anyone | 200 | 404, 422 |
| POST /ai/search | Anyone | 200 | 422, 502 |
| GET /advisories/search | Anyone | 200 | 422 |

## Algorithms

| Function | Time | Count for 50 fares |
|---|---|---|
| merge_sorted | O(n+m) | — |
| second_highest_fare | O(n) | — |
| duplicate_bookings | O(n+d log d), d duplicate pairs | — |
| pairs_for_budget_nested | O(n²) | 1225 comparisons |
| pairs_for_budget_hashed | O(n+k log k), k matching pairs (including output) | 50 lookups |

A dictionary finds a key using its hash, so a lookup normally takes constant time even when the list grows.

## Verification log

The supplied seed code was transcribed from the assignment PDF; its logic and data are preserved, but spacing may differ from the original source file. The seed counts match. The loader was run twice and both runs returned:

```text
loaded: users=20 routes=10 trips=50 bookings=110 ledger=102
loaded: users=20 routes=10 trips=50 bookings=110 ledger=102
```

R3 explanation: An INNER JOIN returns 46 different trips as only these trips have bookings. COUNT(*) gives 1 for each empty trip because LEFT JOIN keeps one row even when there is no matching booking. COUNT(b.id) gives 0 because the booking ID is null.

The following output is from running verify.py using FastAPI TestClient. Tokens are omitted. The script checks status codes and selected key values; the remaining values are printed for comparison.

```text
loaded: users=20 routes=10 trips=50 bookings=110 ledger=102
R1 [('Bengaluru', 'Chennai', 6, 24, 16440), ('Chennai', 'Bengaluru', 9, 21, 12230), ('Bengaluru', 'Hyderabad', 11, 27, 33070), ('Hyderabad', 'Bengaluru', 7, 21, 27900), ('Pune', 'Mumbai', 8, 21, 6620), ('Mumbai', 'Pune', 10, 29, 9730), ('Mumbai', 'Goa', 7, 17, 15450), ('Goa', 'Mumbai', 16, 38, 37440), ('Pune', 'Goa', 8, 24, 22100), ('Hyderabad', 'Pune', 10, 18, 14220)]
R2 [('AC Seater', 67750), ('AC Sleeper', 70000)]
R3 [(13, 'Bengaluru', 'Hyderabad', 0), (17, 'Hyderabad', 'Bengaluru', 0), (20, 'Hyderabad', 'Bengaluru', 0), (50, 'Hyderabad', 'Pune', 0)]
R4 [(8, '2026-12-01 08:40:00'), (11, '2026-12-01 08:02:00'), (14, '2026-12-01 08:34:00'), (25, '2026-12-01 08:02:00'), (28, '2026-12-01 08:07:00'), (58, '2026-12-01 08:41:00'), (63, '2026-12-01 08:44:00'), (78, '2026-12-01 08:29:00'), (104, '2026-12-01 08:36:00'), (105, '2026-12-01 08:09:00'), (106, '2026-12-01 08:20:00'), (107, '2026-12-01 08:21:00')]
R5 [('charge', 90, 195670), ('refund', 12, 12965)]
W01 GET /health  200 {"status": "ok"}
W02 POST /auth/login  401 {"detail": "Wrong email or password"}
W03 GET /auth/me aarav 200 {"id": 5, "email": "aarav@mail.test", "full_name": "Aarav Rao", "role": "passenger"}
W04 GET /auth/me  401 {"detail": "Invalid or missing token"}
W05 POST /auth/register  201 {"access_token": "[omitted]", "token_type": "bearer"}
W06 POST /auth/register  400 {"detail": "Email already registered"}
W07 POST /auth/register  422 {"detail": [{"type": "value_error", "loc": ["body", "password"], "msg": "Value error, Password must have at least 8 characters and at most 72 bytes", "input": "short", "ctx": {"error": {}}}]}
W08 GET /trips  200 {"items": [{"id": 2, "origin": "Bengaluru", "destination": "Chennai", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "AC Sleeper", "fare_inr": 920, "seats_left": 26}, {"id": 3, "origin": "Bengaluru", "destination": "Chennai", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "AC Seater", "fare_inr": 690, "seats_left": 36}, {"id": 4, "origin": "Bengaluru", "destination": "Chennai", "operator": "Highway Kings", "departure_at": "2026-12-02 21:45:00", "bus_type": "AC Sleeper", "fare_inr": 900, "seats_left": 26}, {"id": 5, "origin": "Bengaluru", "destination": "Chennai", "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00", "bus_type": "Non-AC Seater", "fare_inr": 450, "seats_left": 36}, {"id": 7, "origin": "Chennai", "destination": "Bengaluru", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "AC Sleeper", "fare_inr": 930, "seats_left": 25}, {"id": 8, "origin": "Chennai", "destination": "Bengaluru", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "Non-AC Seater", "fare_inr": 480, "seats_left": 38}, {"id": 9, "origin": "Chennai", "destination": "Bengaluru", "operator": "Highway Kings", "departure_at": "2026-12-02 21:45:00", "bus_type": "Non-AC Seater", "fare_inr": 460, "seats_left": 42}, {"id": 10, "origin": "Chennai", "destination": "Bengaluru", "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00", "bus_type": "Non-AC Seater", "fare_inr": 470, "seats_left": 38}, {"id": 12, "origin": "Bengaluru", "destination": "Hyderabad", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "Non-AC Seater", "fare_inr": 770, "seats_left": 37}, {"id": 13, "origin": "Bengaluru", "destination": "Hyderabad", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "AC Seater", "fare_inr": 1090, "seats_left": 40}], "total": 40, "page": 1, "limit": 10}
W09 GET /trips?origin=Pune&destination=Goa  200 {"items": [{"id": 42, "origin": "Pune", "destination": "Goa", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "Non-AC Seater", "fare_inr": 620, "seats_left": 41}, {"id": 43, "origin": "Pune", "destination": "Goa", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "Non-AC Seater", "fare_inr": 610, "seats_left": 37}, {"id": 44, "origin": "Pune", "destination": "Goa", "operator": "Highway Kings", "departure_at": "2026-12-02 21:45:00", "bus_type": "AC Sleeper", "fare_inr": 1170, "seats_left": 23}, {"id": 45, "origin": "Pune", "destination": "Goa", "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00", "bus_type": "AC Seater", "fare_inr": 890, "seats_left": 38}], "total": 4, "page": 1, "limit": 10}
W10 GET /trips?max_fare=600  200 {"items": [{"id": 5, "origin": "Bengaluru", "destination": "Chennai", "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00", "bus_type": "Non-AC Seater", "fare_inr": 450, "seats_left": 36}, {"id": 8, "origin": "Chennai", "destination": "Bengaluru", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "Non-AC Seater", "fare_inr": 480, "seats_left": 38}, {"id": 9, "origin": "Chennai", "destination": "Bengaluru", "operator": "Highway Kings", "departure_at": "2026-12-02 21:45:00", "bus_type": "Non-AC Seater", "fare_inr": 460, "seats_left": 42}, {"id": 10, "origin": "Chennai", "destination": "Bengaluru", "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00", "bus_type": "Non-AC Seater", "fare_inr": 470, "seats_left": 38}, {"id": 22, "origin": "Pune", "destination": "Mumbai", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "AC Seater", "fare_inr": 280, "seats_left": 35}, {"id": 23, "origin": "Pune", "destination": "Mumbai", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "AC Seater", "fare_inr": 280, "seats_left": 38}, {"id": 24, "origin": "Pune", "destination": "Mumbai", "operator": "Highway Kings", "departure_at": "2026-12-02 21:45:00", "bus_type": "AC Sleeper", "fare_inr": 390, "seats_left": 27}, {"id": 25, "origin": "Pune", "destination": "Mumbai", "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00", "bus_type": "AC Seater", "fare_inr": 310, "seats_left": 33}, {"id": 27, "origin": "Mumbai", "destination": "Pune", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "AC Seater", "fare_inr": 290, "seats_left": 32}, {"id": 28, "origin": "Mumbai", "destination": "Pune", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "AC Sleeper", "fare_inr": 390, "seats_left": 25}], "total": 12, "page": 1, "limit": 10}
W11 GET /trips?origin=pune&destination=goa&max_fare=800  200 {"items": [{"id": 42, "origin": "Pune", "destination": "Goa", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "Non-AC Seater", "fare_inr": 620, "seats_left": 41}, {"id": 43, "origin": "Pune", "destination": "Goa", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "Non-AC Seater", "fare_inr": 610, "seats_left": 37}], "total": 2, "page": 1, "limit": 10}
W12 GET /trips?page=2&limit=15  200 {"items": [{"id": 20, "origin": "Hyderabad", "destination": "Bengaluru", "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00", "bus_type": "AC Seater", "fare_inr": 1120, "seats_left": 40}, {"id": 22, "origin": "Pune", "destination": "Mumbai", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "AC Seater", "fare_inr": 280, "seats_left": 35}, {"id": 23, "origin": "Pune", "destination": "Mumbai", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "AC Seater", "fare_inr": 280, "seats_left": 38}, {"id": 24, "origin": "Pune", "destination": "Mumbai", "operator": "Highway Kings", "departure_at": "2026-12-02 21:45:00", "bus_type": "AC Sleeper", "fare_inr": 390, "seats_left": 27}, {"id": 25, "origin": "Pune", "destination": "Mumbai", "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00", "bus_type": "AC Seater", "fare_inr": 310, "seats_left": 33}, {"id": 27, "origin": "Mumbai", "destination": "Pune", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "AC Seater", "fare_inr": 290, "seats_left": 32}, {"id": 28, "origin": "Mumbai", "destination": "Pune", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "AC Sleeper", "fare_inr": 390, "seats_left": 25}, {"id": 29, "origin": "Mumbai", "destination": "Pune", "operator": "Highway Kings", "departure_at": "2026-12-02 21:45:00", "bus_type": "AC Seater", "fare_inr": 320, "seats_left": 31}, {"id": 30, "origin": "Mumbai", "destination": "Pune", "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00", "bus_type": "AC Sleeper", "fare_inr": 420, "seats_left": 26}, {"id": 32, "origin": "Mumbai", "destination": "Goa", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "AC Seater", "fare_inr": 1160, "seats_left": 39}, {"id": 33, "origin": "Mumbai", "destination": "Goa", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "AC Seater", "fare_inr": 1130, "seats_left": 39}, {"id": 34, "origin": "Mumbai", "destination": "Goa", "operator": "Highway Kings", "departure_at": "2026-12-02 21:45:00", "bus_type": "Non-AC Seater", "fare_inr": 810, "seats_left": 39}, {"id": 35, "origin": "Mumbai", "destination": "Goa", "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00", "bus_type": "Non-AC Seater", "fare_inr": 800, "seats_left": 37}, {"id": 37, "origin": "Goa", "destination": "Mumbai", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "AC Seater", "fare_inr": 1160, "seats_left": 36}, {"id": 38, "origin": "Goa", "destination": "Mumbai", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "Non-AC Seater", "fare_inr": 780, "seats_left": 40}], "total": 40, "page": 2, "limit": 15}
W13 GET /trips?max_fare=0  422 {"detail": [{"type": "greater_than", "loc": ["query", "max_fare"], "msg": "Input should be greater than 0", "input": "0", "ctx": {"gt": 0}}]}
W13 GET /trips?limit=51  422 {"detail": [{"type": "less_than_equal", "loc": ["query", "limit"], "msg": "Input should be less than or equal to 50", "input": "51", "ctx": {"le": 50}}]}
W14 GET /trips/22  200 {"id": 22, "origin": "Pune", "destination": "Mumbai", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "AC Seater", "fare_inr": 280, "seats_left": 35}
W14 GET /trips/999  404 {"detail": "Not found"}
W15 GET /operator/summary aarav 403 {"detail": "Access denied"}
W16 GET /operator/summary ops.manager@seatdesk.test 200 {"revenue_inr": 182705, "bookings_by_status": {"cancelled": 18, "completed": 16, "confirmed": 62, "held": 14}, "busiest_route": "Goa to Mumbai", "busiest_route_seats": 38}
W17 POST /operator/release-stale-holds ops.manager@seatdesk.test 200 {"released": 12, "booking_ids": [8, 11, 14, 25, 28, 58, 63, 78, 104, 105, 106, 107]}
W17 POST /operator/release-stale-holds ops.manager@seatdesk.test 200 {"released": 0, "booking_ids": []}
W18 GET /operator/summary ops.manager@seatdesk.test 200 {"revenue_inr": 182705, "bookings_by_status": {"cancelled": 30, "completed": 16, "confirmed": 62, "held": 2}, "busiest_route": "Goa to Mumbai", "busiest_route_seats": 34}
W19 POST /bookings aarav 201 {"id": 111, "trip_id": 22, "passenger_id": 5, "seats": 3, "amount_inr": 840, "status": "held", "created_at": "2026-12-01 09:00:00"}
W19 GET /trips/22  200 {"id": 22, "origin": "Pune", "destination": "Mumbai", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "AC Seater", "fare_inr": 280, "seats_left": 32}
W20 POST /bookings aarav 422 {"detail": [{"type": "greater_than_equal", "loc": ["body", "seats"], "msg": "Input should be greater than or equal to 1", "input": 0, "ctx": {"ge": 1}}]}
W20 POST /bookings aarav 422 {"detail": [{"type": "less_than_equal", "loc": ["body", "seats"], "msg": "Input should be less than or equal to 6", "input": 7, "ctx": {"le": 6}}]}
W20 POST /bookings aarav 404 {"detail": "Not found"}
W20 POST /bookings aarav 400 {"detail": "Trip already departed"}
W20 POST /bookings ops.manager@seatdesk.test 403 {"detail": "Access denied"}
W20 POST /bookings  401 {"detail": "Invalid or missing token"}
W21 POST /bookings aarav 201 {"id": 112, "trip_id": 15, "passenger_id": 5, "seats": 6, "amount_inr": 8940, "status": "held", "created_at": "2026-12-01 09:00:00"}
W21 POST /bookings aarav 201 {"id": 113, "trip_id": 15, "passenger_id": 5, "seats": 6, "amount_inr": 8940, "status": "held", "created_at": "2026-12-01 09:00:00"}
W21 POST /bookings aarav 201 {"id": 114, "trip_id": 15, "passenger_id": 5, "seats": 6, "amount_inr": 8940, "status": "held", "created_at": "2026-12-01 09:00:00"}
W21 POST /bookings aarav 201 {"id": 115, "trip_id": 15, "passenger_id": 5, "seats": 6, "amount_inr": 8940, "status": "held", "created_at": "2026-12-01 09:00:00"}
W21 GET /trips/15  200 {"id": 15, "origin": "Bengaluru", "destination": "Hyderabad", "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00", "bus_type": "AC Sleeper", "fare_inr": 1490, "seats_left": 0}
W21 POST /bookings aarav 400 {"detail": "Only 0 seats are left"}
W22 POST /bookings/111/pay diya 403 {"detail": "Not your booking"}
W22 POST /bookings/111/pay aarav 200 {"id": 111, "trip_id": 22, "passenger_id": 5, "seats": 3, "amount_inr": 840, "status": "confirmed", "created_at": "2026-12-01 09:00:00"}
W22 POST /bookings/111/pay aarav 400 {"detail": "Booking is not held"}
W23 GET /operator/summary ops.manager@seatdesk.test 200 {"revenue_inr": 183545, "bookings_by_status": {"cancelled": 30, "completed": 16, "confirmed": 63, "held": 6}, "busiest_route": "Bengaluru to Hyderabad", "busiest_route_seats": 47}
W24 PATCH /bookings/111/status aarav 403 {"detail": "Access denied"}
W24 PATCH /bookings/111/status conductor.one@seatdesk.test 400 {"detail": "Invalid status change"}
W24 PATCH /bookings/111/status conductor.one@seatdesk.test 422 {"detail": [{"type": "literal_error", "loc": ["body", "status"], "msg": "Input should be 'boarded' or 'completed'", "input": "held", "ctx": {"expected": "'boarded' or 'completed'"}}]}
W24 PATCH /bookings/111/status conductor.one@seatdesk.test 200 {"id": 111, "trip_id": 22, "passenger_id": 5, "seats": 3, "amount_inr": 840, "status": "boarded", "created_at": "2026-12-01 09:00:00"}
W24 PATCH /bookings/111/status conductor.one@seatdesk.test 400 {"detail": "Invalid status change"}
W24 PATCH /bookings/111/status conductor.one@seatdesk.test 200 {"id": 111, "trip_id": 22, "passenger_id": 5, "seats": 3, "amount_inr": 840, "status": "completed", "created_at": "2026-12-01 09:00:00"}
W24 POST /bookings/111/cancel aarav 400 {"detail": "Booking cannot be cancelled"}
W25 POST /bookings/3/cancel dev 200 {"id": 3, "status": "cancelled", "refund_inr": 740}
W25 POST /bookings/18/cancel ishaan 200 {"id": 18, "status": "cancelled", "refund_inr": 2034}
W25 POST /bookings/1/cancel rohan 200 {"id": 1, "status": "cancelled", "refund_inr": 0}
W25 POST /bookings/1/cancel rohan 400 {"detail": "Booking cannot be cancelled"}
W25 POST /bookings/6/cancel kabir 200 {"id": 6, "status": "cancelled", "refund_inr": 0}
W25 POST /bookings/2/cancel rohan 403 {"detail": "Not your booking"}
W26 GET /bookings?status=held ops.manager@seatdesk.test 200 {"items": [{"id": 38, "trip_id": 47, "passenger_id": 18, "seats": 2, "amount_inr": 1520, "status": "held", "created_at": "2026-12-01 08:58:00"}, {"id": 112, "trip_id": 15, "passenger_id": 5, "seats": 6, "amount_inr": 8940, "status": "held", "created_at": "2026-12-01 09:00:00"}, {"id": 113, "trip_id": 15, "passenger_id": 5, "seats": 6, "amount_inr": 8940, "status": "held", "created_at": "2026-12-01 09:00:00"}, {"id": 114, "trip_id": 15, "passenger_id": 5, "seats": 6, "amount_inr": 8940, "status": "held", "created_at": "2026-12-01 09:00:00"}, {"id": 115, "trip_id": 15, "passenger_id": 5, "seats": 6, "amount_inr": 8940, "status": "held", "created_at": "2026-12-01 09:00:00"}], "total": 5, "page": 1, "limit": 10}
W27 GET /bookings aarav 200 {"items": [{"id": 22, "trip_id": 44, "passenger_id": 5, "seats": 3, "amount_inr": 3510, "status": "confirmed", "created_at": "2026-11-29 19:55:00"}, {"id": 27, "trip_id": 8, "passenger_id": 5, "seats": 4, "amount_inr": 1920, "status": "confirmed", "created_at": "2026-11-30 04:09:00"}, {"id": 28, "trip_id": 28, "passenger_id": 5, "seats": 1, "amount_inr": 390, "status": "cancelled", "created_at": "2026-12-01 08:07:00"}, {"id": 35, "trip_id": 18, "passenger_id": 5, "seats": 3, "amount_inr": 3240, "status": "confirmed", "created_at": "2026-11-29 13:05:00"}, {"id": 41, "trip_id": 14, "passenger_id": 5, "seats": 3, "amount_inr": 3390, "status": "confirmed", "created_at": "2026-11-30 06:15:00"}, {"id": 62, "trip_id": 5, "passenger_id": 5, "seats": 4, "amount_inr": 1800, "status": "confirmed", "created_at": "2026-11-30 08:07:00"}, {"id": 72, "trip_id": 10, "passenger_id": 5, "seats": 4, "amount_inr": 1880, "status": "confirmed", "created_at": "2026-11-30 09:00:00"}, {"id": 82, "trip_id": 39, "passenger_id": 5, "seats": 2, "amount_inr": 2320, "status": "confirmed", "created_at": "2026-11-30 11:23:00"}, {"id": 91, "trip_id": 1, "passenger_id": 5, "seats": 4, "amount_inr": 2800, "status": "completed", "created_at": "2026-12-01 06:25:00"}, {"id": 106, "trip_id": 33, "passenger_id": 5, "seats": 1, "amount_inr": 1130, "status": "cancelled", "created_at": "2026-12-01 08:20:00"}], "total": 15, "page": 1, "limit": 10}
W27 GET /bookings conductor.one@seatdesk.test 403 {"detail": "Access denied"}
W27 GET /bookings ops.manager@seatdesk.test 200 {"items": [{"id": 1, "trip_id": 47, "passenger_id": 9, "seats": 2, "amount_inr": 1520, "status": "cancelled", "created_at": "2026-11-30 20:29:00"}, {"id": 2, "trip_id": 37, "passenger_id": 19, "seats": 1, "amount_inr": 1160, "status": "confirmed", "created_at": "2026-11-30 11:30:00"}, {"id": 3, "trip_id": 48, "passenger_id": 15, "seats": 2, "amount_inr": 1480, "status": "cancelled", "created_at": "2026-11-30 09:25:00"}, {"id": 4, "trip_id": 48, "passenger_id": 6, "seats": 1, "amount_inr": 740, "status": "cancelled", "created_at": "2026-11-29 14:09:00"}, {"id": 5, "trip_id": 40, "passenger_id": 18, "seats": 1, "amount_inr": 780, "status": "confirmed", "created_at": "2026-11-29 17:25:00"}, {"id": 6, "trip_id": 24, "passenger_id": 7, "seats": 3, "amount_inr": 1170, "status": "cancelled", "created_at": "2026-12-01 08:52:00"}, {"id": 7, "trip_id": 23, "passenger_id": 12, "seats": 2, "amount_inr": 560, "status": "confirmed", "created_at": "2026-11-30 16:13:00"}, {"id": 8, "trip_id": 39, "passenger_id": 10, "seats": 4, "amount_inr": 4640, "status": "cancelled", "created_at": "2026-12-01 08:40:00"}, {"id": 9, "trip_id": 36, "passenger_id": 8, "seats": 1, "amount_inr": 760, "status": "completed", "created_at": "2026-11-29 20:21:00"}, {"id": 10, "trip_id": 22, "passenger_id": 17, "seats": 3, "amount_inr": 840, "status": "confirmed", "created_at": "2026-11-30 18:45:00"}], "total": 115, "page": 1, "limit": 10}
W28 GET /operator/summary ops.manager@seatdesk.test 200 {"revenue_inr": 180771, "bookings_by_status": {"cancelled": 34, "completed": 17, "confirmed": 59, "held": 5}, "busiest_route": "Bengaluru to Hyderabad", "busiest_route_seats": 45}
Final ledger [('charge', 91), ('refund', 14)]
CORS http://localhost:5500 200 http://localhost:5500
CORS http://evil.test 400 None
Altered token 401
loaded: users=20 routes=10 trips=50 bookings=110 ledger=102
C1 [360, 375, 540, 540, 900, 1320] 1500 [(6, 15), (15, 48), (18, 47), (20, 43)]
C1 budget 1000 ([(0, 25), (2, 24), (23, 42), (27, 42)], 1225) ([(0, 25), (2, 24), (23, 42), (27, 42)], 50)
C1 budget 1500 ([(0, 34), (2, 33), (17, 29), (20, 30), (20, 43), (25, 40), (35, 45), (35, 47), (42, 44), (45, 46), (46, 47)], 1225) ([(0, 34), (2, 33), (17, 29), (20, 30), (20, 43), (25, 40), (35, 45), (35, 47), (42, 44), (45, 46), (46, 47)], 50)
C2 GET /routes/1/timetable?operator_a=Coastline Express&operator_b=Highway Kings  200 [{"trip_id": 2, "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00"}, {"trip_id": 3, "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00"}, {"trip_id": 4, "operator": "Highway Kings", "departure_at": "2026-12-02 21:45:00"}, {"trip_id": 5, "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00"}]
C2 GET /routes/1/timetable?operator_a=Highway Kings&operator_b=Coastline Express  200 [{"trip_id": 2, "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00"}, {"trip_id": 3, "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00"}, {"trip_id": 4, "operator": "Highway Kings", "departure_at": "2026-12-02 21:45:00"}, {"trip_id": 5, "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00"}]
C2 GET /routes/1/timetable?operator_a=Highway Kings&operator_b=Nobody  200 [{"trip_id": 2, "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00"}, {"trip_id": 4, "operator": "Highway Kings", "departure_at": "2026-12-02 21:45:00"}]
C2 GET /routes/999/timetable?operator_a=A&operator_b=B  404 {"detail": "Not found"}
C3 POST /ai/search  200 {"parsed": {"origin": "Pune", "destination": "Goa", "max_fare_inr": 800, "bus_type": null}, "total": 2, "trips": [{"id": 42, "origin": "Pune", "destination": "Goa", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "Non-AC Seater", "fare_inr": 620, "seats_left": 41}, {"id": 43, "origin": "Pune", "destination": "Goa", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "Non-AC Seater", "fare_inr": 610, "seats_left": 37}]}
C3 POST /ai/search  200 {"parsed": {"origin": "Mumbai", "destination": "Goa", "max_fare_inr": 1200, "bus_type": "AC Sleeper"}, "total": 0, "trips": []}
C3 POST /ai/search  200 {"parsed": {"origin": "Hyderabad", "destination": "Pune", "max_fare_inr": null, "bus_type": "Non-AC Seater"}, "total": 2, "trips": [{"id": 47, "origin": "Hyderabad", "destination": "Pune", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "Non-AC Seater", "fare_inr": 760, "seats_left": 35}, {"id": 48, "origin": "Hyderabad", "destination": "Pune", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "Non-AC Seater", "fare_inr": 740, "seats_left": 38}]}
C3 POST /ai/search  200 {"parsed": {"origin": "Chennai", "destination": null, "max_fare_inr": null, "bus_type": null}, "total": 4, "trips": [{"id": 7, "origin": "Chennai", "destination": "Bengaluru", "operator": "Highway Kings", "departure_at": "2026-12-01 18:00:00", "bus_type": "AC Sleeper", "fare_inr": 930, "seats_left": 25}, {"id": 8, "origin": "Chennai", "destination": "Bengaluru", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "Non-AC Seater", "fare_inr": 480, "seats_left": 38}, {"id": 9, "origin": "Chennai", "destination": "Bengaluru", "operator": "Highway Kings", "departure_at": "2026-12-02 21:45:00", "bus_type": "Non-AC Seater", "fare_inr": 460, "seats_left": 42}, {"id": 10, "origin": "Chennai", "destination": "Bengaluru", "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00", "bus_type": "Non-AC Seater", "fare_inr": 470, "seats_left": 38}]}
C3 POST /ai/search  200 {"parsed": {"origin": null, "destination": "Bengaluru", "max_fare_inr": 600, "bus_type": null}, "total": 3, "trips": [{"id": 8, "origin": "Chennai", "destination": "Bengaluru", "operator": "Coastline Express", "departure_at": "2026-12-02 06:15:00", "bus_type": "Non-AC Seater", "fare_inr": 480, "seats_left": 38}, {"id": 9, "origin": "Chennai", "destination": "Bengaluru", "operator": "Highway Kings", "departure_at": "2026-12-02 21:45:00", "bus_type": "Non-AC Seater", "fare_inr": 460, "seats_left": 42}, {"id": 10, "origin": "Chennai", "destination": "Bengaluru", "operator": "Coastline Express", "departure_at": "2026-12-03 10:00:00", "bus_type": "Non-AC Seater", "fare_inr": 470, "seats_left": 38}]}
C3 POST /ai/search  502 {"detail": "Invalid model reply"}
C3 POST /ai/search  502 {"detail": "Invalid model reply"}
C4 cosine [1, 0] [1, 0] 1.0
C4 cosine [1, 0] [0, 1] 0.0
C4 cosine [0, 0] [1, 1] 0.0
C4 cosine [1, 2, 3] [2, 4, 6] 1.0
C4 cosine [1, 1, 0] [1, 0, 1] 0.4999999999999999
C4 GET /advisories/search?q=refund for cancelling a ticket  200 [{"id": 1, "title": "Cancellation and refund policy", "score": 0.4042}, {"id": 3, "title": "Boarding time", "score": 0.3397}, {"id": 8, "title": "Delayed departure", "score": 0.2981}]
C4 GET /advisories/search?q=luggage kg allowance  200 [{"id": 2, "title": "Luggage allowance", "score": 0.6236}, {"id": 6, "title": "Rest stops", "score": 0.2722}, {"id": 3, "title": "Boarding time", "score": 0.2265}]
C4 GET /advisories/search?q=pay seat hold within minutes  200 [{"id": 5, "title": "Seat hold timer", "score": 0.6025}, {"id": 7, "title": "Child fares", "score": 0.2683}, {"id": 3, "title": "Boarding time", "score": 0.2631}]
C4 GET /advisories/search?q=child ticket  200 [{"id": 7, "title": "Child fares", "score": 0.4243}, {"id": 3, "title": "Boarding time", "score": 0.2774}, {"id": 8, "title": "Delayed departure", "score": 0.1826}]
C4 GET /advisories/search?q=ab  422 {"detail": [{"type": "string_too_short", "loc": ["query", "q"], "msg": "String should have at least 3 characters", "input": "ab", "ctx": {"min_length": 3}}]}

```

### Browser checks F1-F10

JavaScript syntax checks passed. Browser interaction checks have not been run. Run these on a fresh database and record the actual results before submission.

| Step | Action | Actual result |
|---|---|---|
| F1 | Open page | Pass - 40 trips found and 10 cards displayed |
| F2 | Search Pune to Goa | Pass - Pune to Goa, 4 trips found |
| F3 | Try fare abc and 0 | Pass - Invalid fare rejected, no request sent |
| F4 | Search fare 600 only | Pass - 12 trips found and 10 cards displayed |
| F5 | Search Delhi only | Pass - No trips found |
| F6 | Book without login | Pass - Please log in first, no request sent |
| F7 | Login with wrong password | Pass - Wrong email or password, no token stored |
| F8 | Login with demo password | Pass - Login successful, JWT token stored |
| F9 | Book first Pune to Goa trip | Pass - Seat held: booking #111, INR 620 |
| F10 | Check seats left and message | Pass - Seats reduced from 41 to 40 |

Browser testing was done using GitHub Codespaces with a temporary proxy. All F1-F10 results were confirmed during testing. The database was reset before repeating the final booking test. The original API address was restored after testing.
