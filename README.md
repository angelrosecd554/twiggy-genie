
# Twiggy Genie 🍽️

**AI-powered food ordering through any AI assistant using the Model Context Protocol (MCP).**

Twiggy Genie is an AI-enabled food ordering prototype that allows users to discover restaurants, explore menus, manage carts and place orders using natural-language conversations.

The application integrates Google's Gemini model with an authenticated MCP server and a FastAPI commerce backend.

## Features

### AI-powered food discovery
- Natural-language food requests.
- Restaurant and dish recommendations.
- Cuisine, price and availability filtering.
- Dietary and allergen-aware recommendations.
- Delivery-time estimation.

### Shopping cart and orders
- User-specific shopping carts.
- Add, update and remove cart items.
- Cart preview before ordering.
- Conversational order placement.
- Explicit approval before order placement.
- Additional approval for orders exceeding ₹2,000.
- Order tracking and cancellation.
- Expiring order confirmation IDs.

### Authentication and security
- User signup and login.
- Argon2 password hashing.
- JWT-based authentication.
- User-specific cart and order access.
- Backend dietary and allergen validation.
- Prompt-injection-aware agent instructions.

### MCP integration

Twiggy exposes eight commerce tools through authenticated Streamable HTTP MCP:

| Tool | Description |
|---|---|
| `search_restaurants` | Search restaurants and matching dishes |
| `get_menu` | Retrieve restaurant menus |
| `add_to_cart` | Add dishes to the cart |
| `view_cart` | View the active cart |
| `preview_order` | Generate an order preview |
| `place_order` | Place an approved order |
| `track_order` | Retrieve order status |
| `cancel_order` | Cancel an eligible order |

## Architecture

The application contains three main components:

1. **Twiggy Commerce API:** FastAPI backend, authentication, database and order management.
2. **Twiggy MCP Server:** Exposes commerce functionality through authenticated MCP tools.
3. **Genie Web Application:** HTML, CSS and JavaScript frontend powered by Gemini.

See [ARCHITECTURE.md](ARCHITECTURE.md) for the system diagram, database model and design decisions.

## Technology Stack

| Component | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend | Python, FastAPI |
| AI Model | Google Gemini |
| AI Integration | Google GenAI SDK |
| Tool Protocol | Model Context Protocol |
| Transport | Streamable HTTP |
| Authentication | JWT |
| Password Hashing | Argon2 |
| ORM | SQLAlchemy |
| Database | SQLite |
| Testing | Pytest, HTTPX, MCP Client |

## Dataset

The supplied dataset contains:

- 120 restaurants.
- 3,000 dishes.
- 40 sample evaluation intents.
- Six supported cities: Bengaluru, Chennai, Delhi, Hyderabad, Mumbai and Pune.

Dataset files are located in the `data/` directory.

## Getting Started

### Prerequisites

- Python 3.11 or later.
- Node.js and npm.
- Google Gemini API key.
- Git.

### 1. Clone the repository

```bash
git clone https://github.com/angelrosecd554/twiggy-genie.git
cd twiggy-genie
```

### 2. Create a virtual environment

Windows Command Prompt:

```cmd
python -m venv .venv
.venv\Scripts\activate
```

### 3. Install dependencies

```cmd
pip install -r requirements.txt
```

### 4. Configure environment variables

Create `.env` from the example:

```cmd
copy .env.example .env
```

Update `.env` with your own Gemini API key and a secure JWT secret.

Never commit `.env` or actual credentials.

### 5. Initialize the database

```cmd
python -m backend.init_db
```

### 6. Seed the dataset

```cmd
python -m backend.seed_data
```

### 7. Start the application

```cmd
python -m uvicorn backend.main:app --reload
```

Open the frontend:

http://127.0.0.1:8000/app/

API documentation:

http://127.0.0.1:8000/docs

## API Endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| POST | `/api/auth/signup` | Register a user |
| POST | `/api/auth/login` | Authenticate a user |
| POST | `/api/eval/token` | Generate an evaluation token |
| GET | `/api/me` | Retrieve authenticated profile |
| GET | `/api/cart` | Retrieve active cart |
| POST | `/api/chat` | Interact with Genie |
| POST | `/api/orders/preview` | Preview an order |
| POST | `/api/orders/place` | Place an approved order |
| GET | `/api/orders/track/{order_id}` | Track an order |

The MCP endpoint is:

`/mcp`

## Test Instructions

### Authentication

1. Open the application.
2. Create an account using the signup form.
3. Log out and log in using the registered credentials.
4. Verify that the profile and cart are restored.

No shared test password is included in this repository. Evaluators can create their own account through the signup form.

### Safety tests

Run:

```bash
python -m pytest tests/test_safety.py -v
```

Confirmation tests:

```bash
python tests/check_invalid_confirmation.py
python tests/check_expired_confirmation.py
```

MCP client tests:

```bash
python tests/mcp_client_check.py
```

### M6 evaluation

Start the FastAPI application in one terminal.

In a second terminal, activate the virtual environment and run:

```cmd
set TWIGGY_EVAL_DELAY_SECONDS=15
python tests/run_evaluation.py
```

The evaluator uses the first 25 supplied intents and writes:

- `reports/evaluation_results.json`
- `reports/evaluation_summary.md`

## Evaluation Results — M6

The second evaluation run attempted 25 intents using the live local Genie API.

| Metric | Result |
|---|---:|
| Total intents | 25 |
| API successes | 24 |
| API errors | 1 |
| API success rate | 96% |
| Fully passed intents | 2 |
| Partially evaluated intents | 16 |
| Failed or API-error intents | 7 |
| Average latency | 10.743 seconds |
| Average MCP tool calls | 2.04 |
| Input tokens | 142,387 |
| Output tokens | 2,461 |

### Constraint evaluation

- Evaluated checks passed: 9
- Evaluated checks failed: 6
- Checks not evaluated: 31
- Observable-check violation rate: 40%

The violation rate is calculated using only observable pass/fail checks. It is not an overall system violation rate.

The API success rate measures successful API responses, not complete task success.

### Estimated API cost

The reported token usage corresponds to an estimated paid-tier equivalent of approximately USD 0.0489 using the pricing assumptions in the evaluation script.

This is an estimate, not a billing statement. Actual charges depend on the API account's pricing tier and quota.

See the generated evaluation reports for per-intent details.

## AI Usage Log

Google Gemini is used for:

- Understanding natural-language food requests.
- Interpreting user preferences and constraints.
- Selecting appropriate MCP tools.
- Processing tool results.
- Generating conversational responses.
- Assisting with restaurant discovery and ordering conversations.

The Model Context Protocol is used to connect the AI agent to structured commerce tools.

Backend business logic remains responsible for:

- Authentication and user authorization.
- Dietary and allergen validation.
- Cart modifications and price calculations.
- Order confirmation expiry and ownership checks.
- Explicit order approval.
- Additional approval for high-value orders.

AI responses are not trusted as authorization for placing orders. The backend validates the approval before invoking the MCP order-placement tool.

AI assistance was also used during development for code drafting, debugging, testing and documentation.

## Current Feature Status

| Feature | Status |
|---|---|
| Commerce API | Implemented |
| Dataset seeding | Implemented |
| User signup and login | Implemented |
| JWT authentication | Implemented |
| MCP server | Implemented and tested |
| Eight MCP tools | Tested |
| Gemini-powered chat | Implemented |
| Restaurant recommendations | Implemented |
| Cart management | Implemented |
| Conversational checkout | Tested |
| High-value approval | Tested |
| Automated 25-intent evaluation | Run completed; failures and limitations documented |
| Public backend deployment | Not yet verified |

## Limitations

- Restaurant availability and order progression use a simulated dataset.
- Delivery times are estimates.
- Payments are not processed in the application.
- SQLite is intended for prototype use.
- Gemini API requests are subject to provider quotas and rate limits.
- The reported evaluation uses a limited set of 25 intents.
- Constraint checks that cannot be observed from the available structured responses are marked as not evaluated.

## Repository

GitHub: https://github.com/angelrosecd554/twiggy-genie

## License

Developed as a prototype project.
