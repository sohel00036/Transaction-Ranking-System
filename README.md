# Transaction Ranking System
short video link about this project: https://drive.google.com/file/d/1ed8-9Ab-ocTLNaaZ4OhXMLV91GWDVnJR/view?usp=sharing
## How to Run the Project
1. Install Python 3.9 or higher.
2. Install the required dependencies: `pip install -r requirements.txt`
3. Run the server using Uvicorn: `uvicorn main:app --reload`
4. Open your browser and navigate to `http://127.0.0.1:8000` to interact with the live frontend.

## How Each API Works
* **POST /transaction:** Accepts a JSON payload containing `user_id`, `amount`, and `idempotency_key`. It automatically creates a new user if the ID does not exist. It securely adds the amount to the user's score and increments their total transaction count.
* **GET /summary/:userId:** Retrieves the current score, username, and total number of successful transactions for the specified user.
* **GET /ranking:** Returns a sorted list of all users based on a multi-factor calculation to ensure fairness and prevent manipulation.

## How Ranking is Calculated
The ranking is based on a multi-factor formula rather than pure transaction volume. This prevents a user from manipulating the system by sending one massive transaction. 
The rank score is calculated as: `(Total Score * 0.7) + (Transaction Count * 5.0)`. Users are sorted in descending order based on this final value.

## How Duplicate Requests and Concurrency are Prevented
1. **Duplicate Prevention:** The `idempotency_key` field has a unique constraint in the database. If a request is submitted with an already processed key, the database throws an `IntegrityError`, the transaction rolls back, and the API gracefully returns a 409 Conflict status.
2. **Concurrency Handling:** When updating a user's score, the system utilizes SQLAlchemy's `with_for_update()` method. This places a row-level lock on the specific user in the database, forcing simultaneous requests for the same user to queue sequentially. This guarantees data consistency and prevents race conditions.