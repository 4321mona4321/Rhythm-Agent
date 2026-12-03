Rhythm Agent 
Rhythm Agent: Multi-agent LLM health assistant for period prediction, supply management, medical care coordination, and personalized insight
Rhythm Agent is an interactive, multi-agent Python CLI assistant for menstrual cycle tracking, period prediction, smart supply list generation, family email/push notifications, and preparing for medical consultations. It coordinates specialized agents with persistent JSON memory, session checkpoints, and full execution observability.
---
Overview
Managing menstrual health—especially during unexpected cycle delays—requires tracking dates, preparing natural remedies or essentials, keeping family informed, and knowing when to consult a doctor. Rhytm agent automates this workflow through a permission-driven, multi-agent architecture.
When you run the application, the PeriodCare Orchestrator loads your cycle history from persistent storage, predicts your next period using statistical averages and Gemini insights, and guides you step-by-step through contextual actions (such as generating itemized shopping lists in INR, sending Gmail/desktop push updates, and preparing doctor appointment summaries).
---
System Architecture
```mermaid
graph TD
    User([Interactive CLI User]) <--> Main["<b>periodcare_main.py</b><br/>(Interactive CLI & Prompts)"]
    Main <--> Orchestrator["<b>PeriodCareOrchestrator</b><br/>(Main Workflow Coordinator)"]

    subgraph StateLayer["State & Memory Layer"]
        Session["<b>InMemorySessionService</b><br/>(Session State & Checkpoints)"]
        Memory["<b>MemoryBank</b><br/>(./data/memory.json)"]
    end

    subgraph InfraLayer["Intelligence & Telemetry Layer"]
        LLM["<b>LLMTool</b><br/>(Gemini 1.5 Flash + Rule Fallback)"]
        Obs["<b>ObservabilityService</b><br/>(Logs, Traces & Metrics)"]
        Eval["<b>AgentEvaluator</b><br/>(Prediction Accuracy & Scoring)"]
    end

    subgraph AgentLayer["Specialized Agents"]
        Cycle["<b>CycleAgent</b><br/>Prediction & Cycle Insights"]
        Supply["<b>SupplyAgent</b><br/>Cart & Shopping List Export"]
        Notify["<b>NotificationAgent</b><br/>Gmail SMTP & Plyer Push"]
        Medical["<b>MedicalAgent</b><br/>Urgency Triage & Appt Prep"]
    end

    Orchestrator <--> Session
    Orchestrator <--> Memory
    Orchestrator --> Obs
    Orchestrator --> Eval

    Orchestrator --> Cycle
    Orchestrator --> Supply
    Orchestrator --> Notify
    Orchestrator --> Medical

    Cycle <--> Memory
    Cycle <--> LLM
    Supply <--> LLM
    Medical <--> LLM
```
---
Core Components
1. Coordinator & Evaluation (`periodcare_agents.py`)
`PeriodCareOrchestrator`: Initializes core services and agents, runs sequential period prediction, sets checkpoints when delays are detected, and manages execution traces.
`AgentEvaluator`: Calculates prediction accuracy scores ($100 - (\text{error days} \times 10)$) with letter grades (`A`, `B`, `C`) once an actual period date is logged, and aggregates system-wide agent/tool metrics.
2. State, Memory & Observability
`InMemorySessionService`: Tracks session lifecycle (`active`, `paused`, `completed`, `failed`), context updates, and workflow checkpoints.
`MemoryBank`: Persists cycle records (date, flow intensity, symptoms, mood, notes), user preferences, and AI-generated insights to `./data/memory.json`. Performs context compaction by summarizing the 6 most recent cycles for LLM prompts.
`ObservabilityService`: Logs agent calls, tool latency/success rates, and execution traces to both the console and `./logs/periodcare.log`.
3. Specialized Agents
`CycleAgent`: Calculates average cycle length and standard deviation confidence ranges from `MemoryBank` history, and generates empathetic cycle insights via `LLMTool` (using `gemini-1.5-flash`).
`SupplyAgent`: Prepares tailored carts based on cycle status:
Delayed Period: Natural cycle support items (sesame seeds, fresh papaya, peanuts, jaggery, fresh ginger).
Approaching Period (1–3 days out): Period essentials (pads, dark chocolate, pain relief spray, hot water bottle).
Exports formatted `.txt` shopping lists with INR (`₹`) pricing and quick-commerce links (Swiggy Instamart, Blinkit, Zepto, BigBasket) to `./data/shopping_list_*.txt`.
`NotificationAgent`: Sends desktop push notifications via `plyer` (`PushNotificationSystem`) and dispatches email updates via Gmail SMTP (`smtplib` on port `465`), automatically falling back to simulated email output if Gmail credentials are not configured.
`MedicalAgent`: Evaluates urgency (`routine`, `moderate` for $>7$ days late, `urgent` for $>14$ days late or severe symptoms) and generates structured appointment summaries.
---
Key Features
Human-in-the-Loop Permissions: Every external action—saving shopping lists, sending family emails, or preparing medical appointments—explicitly prompts for user confirmation (`yes/no`).
Graceful LLM Fallback: Works out of the box even without a `GEMINI_API_KEY` by automatically falling back to deterministic statistical and rule-based logic.
Desktop Push & Gmail Alerts: Real-time OS notifications via `plyer` paired with SSL Gmail alerts (`GMAIL_ADDRESS` + `GMAIL_APP_PASSWORD`).
Exportable Shopping Lists: Generates timestamped, itemized `.txt` shopping lists ready to copy into delivery apps.
Built-In Telemetry & Grading: Displays agent call counts, tool success rates, average durations, and prediction accuracy grades at the end of every session.
---
Tech Stack
Language: Python 3.10+ (`asyncio`, `dataclasses`, `smtplib`, `statistics`, `logging`)
LLM SDK: `google-generativeai>=0.3.0` (`gemini-1.5-flash`)
Desktop Notifications: `plyer>=2.1.0`
Configuration & Dates: `python-dotenv>=1.0.0`, `python-dateutil>=2.8.2`
Storage: Local JSON (`./data/memory.json`), plain-text exports (`./data/`), and file logs (`./logs/periodcare.log`)
---
Getting Started
Prerequisites
Python 3.10 or higher
Optional: A Google Gemini API key from Google AI Studio
Optional: A Gmail account with an App Password for real email alerts
Linux Desktop Notifications (if applicable): `sudo apt-get install notify-osd`
Installation
Clone the repository:
```bash
   git clone https://github.com/4321mona4321/Rhythm-Agent.git
   cd Rhythm-Agent
   ```
Create and activate a virtual environment:
```bash
   python -m venv venv

   # On Windows:
   venv\Scripts\activate

   # On macOS/Linux:
   source venv/bin/activate
   ```
Install dependencies:
```bash
   pip install -r requirements.txt
   ```
(Or for a minimal runtime install: `pip install google-generativeai python-dateutil python-dotenv plyer`)
Configuration
Create a `.env` file in the root directory (or set environment variables directly). All variables are optional—the app will prompt or use safe fallbacks if omitted:
```env
# Optional: Enables Gemini 1.5 Flash insights and home remedy recommendations
GEMINI_API_KEY=your_gemini_api_key_here

# Optional: Enables real Gmail SMTP alerts (otherwise simulated in console)
GMAIL_ADDRESS=your_email@gmail.com
GMAIL_APP_PASSWORD=your_16_char_app_password

# Optional: Recipient email for delayed-period family updates (defaults to mom@example.com)
MOM_EMAIL=family_member@example.com
```
Running the Application
Run the interactive CLI entry point:
```bash
python periodcare_main.py
```
---
Project Structure
```text
Rhythm-Agent/
├── periodcare_main.py          # Interactive CLI entry point, user prompts & display helpers
├── periodcare_agents.py        # Orchestrator, Agents, MemoryBank, SessionService, Observability & Evaluator
├── requirements.txt            # Python dependencies & platform notes
├── data/                       # Auto-generated at runtime
│   ├── memory.json             # Persistent user cycle history, preferences & AI insights
│   └── shopping_list_*.txt     # Exported itemized shopping lists
├── logs/                       # Auto-generated at runtime
│   └── periodcare.log          # Structured execution logs
└── README.md                   # Project documentation
```
#Rhythm Agent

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


            
