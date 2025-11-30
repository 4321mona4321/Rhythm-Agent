# PeriodCare-AI
PeriodCare AI: Multi-agent LLM health assistant for period prediction, supply management, medical care coordination, and personalized insight
┌─────────────────────────────────────────────────────────────┐
│                  PeriodCare Orchestrator                    │
│                   (Main Coordinator)                        │
└──────────────────┬──────────────────────────────────────────┘
                   │
        ┌──────────┴──────────┐
        │                     │
        ▼                     ▼
┌───────────────┐     ┌──────────────┐
│ Session       │     │ Memory Bank  │
│ Service       │     │ (Long-term)  │
│ (State Mgmt)  │     │              │
└───────────────┘     └──────────────┘
        │                     │
        └──────────┬──────────┘
                   │
        ┌──────────┴──────────┐
        │                     │
        ▼                     ▼
┌───────────────┐     ┌──────────────┐
│ LLM Tool      │     │ Observability│
│ (Gemini API)  │     │ Service      │
└───────────────┘     └──────────────┘
        │
        └───────────┬────────────┬────────────┬────────────┐
                    │            │            │            │
                    ▼            ▼            ▼            ▼
            ┌───────────┐ ┌──────────┐ ┌──────────┐ ┌──────────┐
            │  Cycle    │ │ Supply   │ │  Notify  │ │ Medical  │
            │  Agent    │ │  Agent   │ │  Agent   │ │  Agent   │
            └───────────┘ └──────────┘ └──────────┘ └──────────┘
                 │             │            │            │
                 └─────────────┴────────────┴────────────┘
                                    │
                            PARALLEL EXECUTION


            
