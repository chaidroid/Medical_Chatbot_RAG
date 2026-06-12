# RAG pipeline flow

```mermaid
flowchart TD
    subgraph ingest [Ingest]
        U[Upload PDF] --> S[Security + PII scan]
        S -->|unsafe| X[Blocked]
        S -->|safe| L[AI lists name/phone/address candidates]
        L --> M[User checks what to crop]
        M --> R[Semantic + BM25 locate]
        R --> C[Crop redacted raw text]
        C --> Q[Chunk + Qdrant]
    end

    subgraph query [Query]
        A[User query] --> B[Safety check]
        B -->|unsafe| Z[Block]
        B -->|safe| T[LLM tool router]
        T -->|use_docs| D[Hybrid retrieval]
        T -->|use_sql| E[Text-to-SQL]
        T -->|use_web| F[Web search]
        D --> G[LLM answer]
        E --> G
        F --> G
        G --> H{Enough info?}
        H -->|no| I[Past-query fallback]
        H -->|yes| J[Faithfulness critic]
        I --> K[UI response]
        J --> K
    end
```

## UI step order (sidebar)

1. Authentication — API keys  
2. Knowledge base — secure PII filter → crop → ingest; optional direct upload  
3. Monitoring — RAM usage  
4. Visualization — t-SNE map  
5. Query — ask assistant (main panel)

## Tool router

The LLM returns JSON: `use_docs`, `use_sql`, `use_web`, optional `web_query`.
Only requested tools run (web search is no longer always-on).
