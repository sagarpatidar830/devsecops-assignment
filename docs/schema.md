# Database Schema

```mermaid
erDiagram
    users {
        int id PK
        string name
        string email
        string password_hash
        enum role
        datetime created_at
    }

    orders {
        int id PK
        int customer_id FK
        enum status
        datetime delivery_date
        float total_amount
        string category
        json items
        datetime created_at
    }

    tickets {
        int id PK
        int customer_id FK
        int order_id FK
        string subject
        text description
        string category
        enum status
        enum priority
        datetime created_at
    }

    messages {
        int id PK
        int ticket_id FK
        enum sender_type
        text content
        datetime created_at
    }

    refunds {
        int id PK
        int order_id FK
        int ticket_id FK
        float amount
        text reason
        enum status
        int requested_by FK
        int reviewed_by FK
        string idempotency_key
        datetime created_at
    }

    escalations {
        int id PK
        int ticket_id FK
        int refund_id FK
        text summary
        enum priority
        int assigned_to FK
        enum decision
        text internal_note
        datetime created_at
        datetime updated_at
    }

    audit_events {
        int id PK
        int actor_id FK
        string action
        string entity_type
        int entity_id
        json metadata
        datetime created_at
    }

    users ||--o{ orders : "places"
    users ||--o{ tickets : "opens"
    orders ||--o{ tickets : "linked to"
    tickets ||--o{ messages : "contains"
    orders ||--o{ refunds : "has"
    tickets ||--o{ refunds : "linked to"
    tickets ||--o{ escalations : "has"
    refunds ||--o{ escalations : "triggers"
    users ||--o{ audit_events : "generates"
```

## Indexes

| Table | Indexed Columns |
|-------|----------------|
| users | email (unique) |
| orders | customer_id, status, created_at |
| tickets | customer_id, status, created_at |
| messages | ticket_id |
| refunds | order_id, status; idempotency_key (unique) |
| escalations | ticket_id |
| audit_events | actor_id |
