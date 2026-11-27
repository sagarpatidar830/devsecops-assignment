# Architecture

## System Architecture

```mermaid
flowchart TD
    subgraph Client["Browser (React 18 + Vite)"]
        UI["Pages & Components"]
        AC["AuthContext (JWT)"]
        API["api.js (fetch wrapper)"]
    end

    subgraph Backend["FastAPI Backend (Python 3.11)"]
        Routers["Routers\n/auth /orders /tickets\n/refunds /escalations /chat"]
        Deps["deps.py\nJWT auth, role guards"]
        Services["Services\nrefund_service | agent | rag | llm | audit"]
        Models["SQLAlchemy Models"]
    end

    subgraph Agent["AI Agent Loop (server-side)"]
        LLM["LLMClient (FallbackLLM)\nGemini (gemini-3.8-flash)\n-> OpenAI (gpt-4o-mini)\n-> MockLLM (default)"]
        Tools["Tools\nget_order_details\nsearch_return_policy\nprocess_refund\nescalate_to_human"]
        RAG["RAG\nTF-IDF over return_policy.md"]
        Inject["Injection Guard\nregex strip + log"]
    end

    subgraph DB["PostgreSQL (Docker)"]
        Tables["users | orders | tickets\nmessages | refunds\nescalations | audit_events"]
    end

    subgraph HumanReview["Human Review Flow"]
        Staff["Staff UI\nTicketList | TicketDetail\nEscalationReview"]
        Decision["Approve / Reject /\nRequest More Info"]
    end

    UI --> API
    AC --> API
    API -->|"JWT Bearer"| Routers
    Routers --> Deps
    Deps --> Services
    Services --> Models
    Models --> DB

    Routers -->|"POST /tickets/{id}/chat"| Agent
    Agent --> LLM
    LLM --> Tools
    Tools -->|search_return_policy| RAG
    Tools -->|process_refund| Services
    Tools -->|escalate_to_human| Services
    Agent --> Inject

    Services -->|"amount > ₹5000"| HumanReview
    Staff --> Decision
    Decision --> Services
```

## Human-Review Flow

```mermaid
sequenceDiagram
    participant C as Customer
    participant Agent as AI Agent
    participant DB as Database
    participant Staff as Support Staff

    C->>Agent: "Refund order X for ₹8000"
    Agent->>DB: get_order_details(X)
    DB-->>Agent: Order details
    Agent->>DB: process_refund via refund_service
    Note over Agent,DB: amount > ₹5000
    DB-->>Agent: Refund created (pending_review)<br/>+ Escalation created
    Agent-->>C: "Submitted for review (2-3 days)"
    Staff->>DB: GET /escalations
    DB-->>Staff: Escalation list
    Staff->>DB: POST /escalations/{id}/decision<br/>{decision: approved, note: "..."}
    DB-->>Staff: Escalation updated, refund→approved
    Note over DB: AuditEvent written
```
