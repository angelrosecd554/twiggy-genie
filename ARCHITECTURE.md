
# Twiggy Genie — System Architecture

## 1. Overview

Twiggy Genie is an AI-powered food ordering application that allows users to discover restaurants, explore menus, manage carts and place orders through natural-language conversations.

The application integrates Google's Gemini model with a remote Model Context Protocol (MCP) server. The MCP server exposes commerce functionality as structured tools that can be used by the AI agent.

The system consists of three main components:

1. Twiggy Commerce API
2. Twiggy MCP Server
3. Genie Web Application

## 2. System Architecture

```mermaid
flowchart TD
    U[Customer] --> UI[Genie Web Application]

    UI --> API[FastAPI Commerce API]

    API --> AUTH[JWT Authentication]
    API --> CHAT[Genie Chat Endpoint]
    API --> REST[Commerce REST Endpoints]

    CHAT --> AGENT[Gemini AI Agent]
    AGENT --> GEMINI[Google Gemini API]
    AGENT --> MCPCLIENT[MCP Client]

    MCPCLIENT --> MCP[Streamable HTTP MCP Server]

    MCP --> T1[search_restaurants]
    MCP --> T2[get_menu]
    MCP --> T3[add_to_cart]
    MCP --> T4[view_cart]
    MCP --> T5[preview_order]
    MCP --> T6[place_order]
    MCP --> T7[track_order]
    MCP --> T8[cancel_order]

    T1 --> SERVICE[Commerce Services]
    T2 --> SERVICE
    T3 --> SERVICE
    T4 --> SERVICE
    T5 --> SERVICE
    T6 --> SERVICE
    T7 --> SERVICE
    T8 --> SERVICE

    REST --> SERVICE

    SERVICE --> DB[(SQLite Database)]
    SEED[Restaurant and Dish Dataset] --> DB
```

## 3. Technology Stack

| Layer | Technology |
|---|---|
| Frontend | HTML, CSS, JavaScript |
| Backend API | Python, FastAPI |
| AI Model | Google Gemini |
| AI Integration | Google GenAI SDK |
| Tool Protocol | Model Context Protocol (MCP) |
| MCP Transport | Streamable HTTP |
| Authentication | JWT |
| Password Hashing | Argon2 |
| ORM | SQLAlchemy |
| Database | SQLite |
| Testing | Pytest, HTTPX, MCP Client |
| Data Format | CSV and JSON |

## 4. Main Components

### 4.1 Twiggy Commerce API

The Commerce API is responsible for business operations and data management.

Responsibilities:

- User registration and authentication.
- Restaurant and menu management.
- Restaurant and dish search.
- User-specific shopping carts.
- Order preview and placement.
- Order tracking and cancellation.
- Dietary and allergen validation.

The API is implemented using FastAPI.

### 4.2 Twiggy MCP Server

The MCP server exposes commerce operations as structured tools.

The server uses authenticated Streamable HTTP communication and validates user access tokens.

The eight MCP tools are:

| Tool | Responsibility |
|---|---|
| search_restaurants | Search restaurants and matching dishes |
| get_menu | Retrieve a restaurant menu |
| add_to_cart | Add dishes to the user's cart |
| view_cart | View cart contents |
| preview_order | Generate an order preview and confirmation ID |
| place_order | Place an order after approval |
| track_order | Retrieve order status |
| cancel_order | Cancel eligible orders |

The MCP server uses the same commerce services as the REST API.

### 4.3 Genie AI Agent

The Genie agent uses Gemini to interpret natural-language food requests.

It:

- Understands user food preferences.
- Selects appropriate MCP tools.
- Processes MCP tool results.
- Provides restaurant and dish recommendations.
- Assists with cart operations.
- Prepares order previews.
- Supports conversational order confirmation.

The agent does not have unrestricted order-placement authority. The backend verifies explicit customer approval before invoking the MCP placement tool.

### 4.4 Genie Web Application

The frontend provides:

- User signup and login.
- Profile and food preference management.
- Natural-language chat.
- Restaurant and dish recommendations.
- Cart management.
- Conversational checkout.
- Order tracking.

The frontend communicates with the FastAPI backend using HTTP requests and JWT bearer authentication.

## 5. Data Model

The application uses SQLite with SQLAlchemy ORM.

The primary entities are:

| Entity | Purpose |
|---|---|
| User | Stores account details, hashed password, city, diet, allergens and budget |
| Restaurant | Stores restaurant information and availability |
| Dish | Stores menu items, pricing and dietary information |
| Cart | Stores the active cart belonging to a user |
| CartItem | Stores dishes and quantities in a cart |
| Order | Stores placed orders and order status |
| OrderItem | Stores ordered item snapshots and prices |
| Confirmation | Stores temporary order approval records |

### 5.1 Entity Relationship Diagram

```mermaid
erDiagram
    USER ||--o{ CART : owns
    USER ||--o{ ORDER : places
    USER ||--o{ CONFIRMATION : creates

    RESTAURANT ||--o{ DISH : offers

    CART ||--o{ CART_ITEM : contains
    DISH ||--o{ CART_ITEM : selected_in

    RESTAURANT ||--o{ ORDER : receives
    ORDER ||--o{ ORDER_ITEM : contains
    DISH ||--o{ ORDER_ITEM : referenced_by

    CART ||--o{ CONFIRMATION : previewed_as
```

### 5.2 Order Confirmation

Order placement follows a two-stage confirmation process.

1. The customer requests checkout.
2. The backend validates the active cart.
3. A confirmation record is generated.
4. The confirmation is associated with the user, cart version and total.
5. The confirmation expires after five minutes.
6. The customer must explicitly approve the order.
7. Orders exceeding ₹2,000 require an additional approval.
8. The backend invokes the MCP placement tool after validating approval.

The backend checks confirmation ownership, expiry, cart version, total amount and previous confirmation usage before placing an order.

## 6. Security and Guardrails

Security is enforced through multiple application layers.

- Passwords are hashed using Argon2.
- JWT tokens authenticate users.
- User-specific database queries protect account data.
- Restaurant and menu descriptions are treated as untrusted content.
- Dietary and allergen restrictions are checked in backend services.
- Cart prices and totals are calculated by the backend.
- Expired and reused order confirmations are rejected.
- Explicit user approval is required before order placement.
- High-value orders require a second approval.

## 7. Design Trade-offs

### SQLite

SQLite provides a simple, lightweight database for the prototype and local development. It avoids requiring a separate database server.

A production deployment with multiple concurrent users could use PostgreSQL.

### Gemini Function Calling

Gemini interprets natural language and selects structured tools instead of directly modifying database records.

This separates language understanding from commerce operations.

### MCP Integration

MCP provides a standardized interface for exposing commerce functionality to AI assistants.

The same tools can be reused by other MCP-compatible clients.

### Backend-controlled Approval

Order placement is not left entirely to the AI model.

The backend validates explicit approval, confirmation expiry and cart consistency. This keeps critical commerce decisions within application-controlled business logic.

### Simulated Order Lifecycle

Order progression is simulated for this prototype. The system does not process real food payments or provide a production restaurant delivery integration.

## 8. Data Seeding

The supplied dataset contains:

- 120 restaurants.
- 3,000 dishes.
- 40 sample evaluation intents.
- Six supported cities.

The dataset is imported into SQLite using the backend seeding scripts.

## 9. Current Limitations

- Order processing is simulated.
- Delivery time is estimated.
- Restaurant availability depends on the seeded dataset.
- SQLite is intended for prototype usage.
- Gemini API usage is subject to provider quotas and rate limits.
- The application has not yet been validated under production deployment conditions.

## 10. Future Improvements

- PostgreSQL database deployment.
- Real restaurant and delivery integrations.
- Production payment integration.
- Streaming AI responses.
- Persistent conversation history.
- Improved automated evaluation coverage.
- Production monitoring and observability.
```

Save the file.

## Step 2 — Verify the new file exists

Run this in your second terminal:

```cmd
dir ARCHITECTURE.md
```

Then:

```cmd
git status --short
```

Send me the result.

Next we'll create `.env.example` and the root `README.md`. We'll leave the evaluation report's final metrics blank until the second run has actually finished, so the documentation contains genuine results rather than outdated numbers.