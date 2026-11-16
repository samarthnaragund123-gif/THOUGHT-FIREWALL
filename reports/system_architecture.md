# System Architecture: AI Thought Firewall (THOUGHTFW)
## Multi-Agent Cognitive Defense & Neural Interception Pipeline

---

## 1. High-Level Architecture Diagram

```mermaid
flowchart TD
    subgraph ClientLayer ["1. Client & Ingestion Layer"]
        Ext["Universal Browser Extension (MV3)<br/>• DOM MutationObserver<br/>• Highlight-to-Scan Tooltip<br/>• Quick-Scan Floating FAB"]
        Dash["SOC Cyberpunk Dashboard (React)<br/>• Port 5173<br/>• Live Telemetry & Radar<br/>• Manual SMS / Text Sandbox"]
        Dummy["Simulated Target Platform (Nexus)<br/>• Port 5174<br/>• Social Feed & Phishing Inbox"]
    end

    subgraph GatewayLayer ["2. API Gateway & Orchestration Layer"]
        FastAPI["FastAPI High-Performance ASGI Engine (Port 8000)"]
        Cache["Persistent Disk & RAM Cache<br/>backend/cache/{report_id}.json"]
        Orch["Asynchronous Agentic Orchestrator<br/>(asyncio.gather Parallel Dispatcher)"]
    end

    subgraph NeuralLayer ["3. Multi-Agent Neural & Threat Intelligence Core"]
        direction TB
        Agent1["Agent 1: Social Engineering Engine<br/>• Custom BiLSTM SMS Classifier (98.92%)<br/>• Custom 2-Layer BiLSTM Phishing (97.27%)<br/>• 1.27 ms Edge CPU Inference"]
        Agent2["Agent 2: Emotion & Manipulation Engine<br/>• Multi-Class Emotion Vectors<br/>• Fear, Anger, Urgency, Disgust<br/>• Cognitive Bias Weighting"]
        Agent3["Agent 3: Synthetic AI-Text Engine<br/>• Dual Max + Mean Pooling BiLSTM<br/>• Perplexity & Flow Anomaly<br/>• LLM Generated vs Human Text"]
        Agent4["Agent 4: Misinformation Engine<br/>• Factual Claim Extraction<br/>• Google Fact Check Tools API<br/>• ClaimReview Verification"]
    end

    subgraph ProcessingLayer ["4. Scoring, Explainability & DOM Highlight Engine"]
        ScoreEng["Cognitive Risk Scoring Engine<br/>Weighted Multi-Vector Matrix<br/>Score = 0 to 100"]
        XAI["Explanation Engine<br/>• Threat Technique Mapping<br/>• Natural Language Risk Summary"]
        HighlightEng["DOM Highlighting Engine<br/>Exact Substring & Span Offset Mapper"]
    end

    subgraph OutputLayer ["5. Defensive Interception & Telemetry Output"]
        Overlay["On-Page Injected Threat Overlay<br/>• Warning Card on Live Webpage<br/>• Critical / Suspicious / Safe Badge"]
        Telemetry["Dashboard 3D SOC Telemetry<br/>• 6-Axis Manipulation Radar<br/>• Live Threat Feed & Audit Logs"]
    end

    %% Flow Connections
    Ext -->|HTTP POST /api/analyze| FastAPI
    Dash -->|HTTP POST /api/detect-message| FastAPI
    Dummy -->|HTTP POST /api/analyze| FastAPI

    FastAPI --> Cache
    FastAPI --> Orch

    Orch -->|Concurrent Call 1| Agent1
    Orch -->|Concurrent Call 2| Agent2
    Orch -->|Concurrent Call 3| Agent3
    Orch -->|Concurrent Call 4| Agent4

    Agent1 --> ScoreEng
    Agent2 --> ScoreEng
    Agent3 --> ScoreEng
    Agent4 --> ScoreEng

    ScoreEng --> XAI
    ScoreEng --> HighlightEng

    XAI --> Cache
    HighlightEng --> Cache

    Cache --> Overlay
    Cache --> Telemetry
```

---

## 2. Layer-by-Layer Architectural Breakdown

### Layer 1: Client & Ingestion Layer
* **Universal Manifest V3 Browser Extension:**
  * Matches `<all_urls>` to monitor any dynamic web page (Gmail, Twitter/X, Reddit, streaming/piracy sites like Movierulz).
  * Uses a non-blocking `MutationObserver` to attach scanning listeners without disrupting page rendering.
  * Injects a floating **`🛡️ Analyze Threat`** tooltip on text selection.
* **React Cyberpunk SOC Dashboard (Port 5173):**
  * Built with React, TailwindCSS, Preact Signals, and Framer Motion.
  * Houses the dedicated **SMS Spam / Smishing Sandbox** running live inference directly against PyTorch checkpoints.
* **Simulated Target Web Platform (Nexus - Port 5174):**
  * Realistic simulation environment mimicking social media feeds, corporate inboxes, and sponsored phishing advertisements for empirical testing.

---

### Layer 2: API Gateway & Orchestration Layer
* **FastAPI ASGI Server (Port 8000):**
  * Asynchronous non-blocking web framework with CORS headers (`allow_origins=["*"]`) enabling seamless cross-origin browser extension communication.
* **Asynchronous Agent Orchestrator (`gateway/orchestrator.py`):**
  * Uses Python's `asyncio.gather()` to dispatch requests across all 4 defense agents simultaneously, executing in parallel to reduce end-to-end response time under 150 ms.
* **Dual-Tier Caching Engine (`backend/cache/`):**
  * Employs MD5 content hashing: `reportId = md5(text)`.
  * Persists analysis reports in fast RAM with a disk-backed JSON fallback so reports never expire across server restarts.

---

### Layer 3: Multi-Agent Neural & Threat Intelligence Core

```
                         Input Text Payload
                                 │
         ┌───────────────────────┼───────────────────────┬───────────────────────┐
         ▼                       ▼                       ▼                       ▼
   ┌───────────┐           ┌───────────┐           ┌───────────┐           ┌───────────┐
   │  Agent 1  │           │  Agent 2  │           │  Agent 3  │           │  Agent 4  │
   │  Social   │           │ Emotional │           │ Synthetic │           │  Fact     │
   │Engineerin'│           │Manipulat'n│           │  AI Text  │           │  Checker  │
   └─────┬─────┘           └─────┬─────┘           └─────┬─────┘           └─────┬─────┘
         │                       │                       │                       │
     Custom PyTorch          GoEmotions              Dual-Pooling            Google Fact
      BiLSTM Models        6-Class Vectors          BiLSTM Models             Check API
  (Spam 98.9%, Phish 97.2%) (Fear, Anger, Urgency) (Human vs Machine)     (ClaimReview DB)
```

1. **Social Engineering Agent (`social_engineering_agent`):**
   * **SMS Spam BiLSTM:** Single-layer Bidirectional LSTM with trainable embeddings (3,400 vocab, 64-dim, max-pooling). **98.92% accuracy, 1.27 ms latency**.
   * **Phishing Email BiLSTM:** 2-layer Bidirectional LSTM with 10,000 vocab, 128-dim, trained on **159,000+ emails**. **97.27% accuracy**.
2. **Emotional Manipulation Agent (`emotion_agent`):**
   * Maps psychological exploitation vectors: **Fear, Anger, Sadness, Disgust, and Panic Urgency**.
   * Identifies cognitive bypass lures designed to elicit hurried clicks.
3. **AI-Generated Text Detection Agent (`AI_detection_agent`):**
   * Features a dual-pooling (Max-Pooling for peak lexical triggers + Mean-Pooling for rhythmic sentence flow) sequence model distinguishing synthetic LLM text from natural human prose.
4. **Misinformation Agent (`misinformation_agent`):**
   * Extracts searchable factual assertions and queries Google's Fact Check Tools API database in real time for verified debunking records.

---

## 3. Mathematical Cognitive Risk Formula

The **Cognitive Risk Engine** computes a unified threat score between `0.0` and `100.0`:

$$\text{Risk}_{\text{Final}} = \min\left(100, \, w_{\text{phish}} \cdot S_{\text{phish}} + w_{\text{spam}} \cdot S_{\text{spam}} + w_{\text{emo}} \cdot S_{\text{emo}} + w_{\text{ai}} \cdot S_{\text{ai}} + w_{\text{misinfo}} \cdot S_{\text{misinfo}}\right)$$

Where the emotional vulnerability score is formulated as:

$$S_{\text{emo}} = \min\left(100, \, 1.0 \cdot \text{Fear} + 0.9 \cdot \text{Anger} + 0.8 \cdot \text{Disgust} + 0.7 \cdot \text{Sadness}\right)$$

### Severity Threshold Mapping
* **Safe (Cleared):** $\text{Score} < 25.0$  *(Green Badge — normal browsing permitted)*
* **Suspicious (Caution):** $25.0 \le \text{Score} < 60.0$  *(Orange Badge — potential manipulation flag)*
* **Critical Threat (Intercept):** $\text{Score} \ge 60.0$  *(Red Alert — high phishing/scam probability, on-screen DOM overlay)*

---

## 4. End-to-End Execution Sequence

```mermaid
sequenceDiagram
    autonumber
    actor User as User / Web Browser
    participant Ext as Universal Chrome Extension
    participant API as FastAPI Gateway (:8000)
    participant Agents as 4x Neural Agents (Parallel)
    participant Engine as Scoring & Highlighting Engine
    participant Dash as SOC Dashboard (:5173)

    User->>Ext: Highlights text on live webpage (e.g. Movierulz/Gmail)
    Ext->>Ext: Detects selection & displays "🛡️ Analyze Threat" tooltip
    User->>Ext: Clicks "Analyze Threat"
    Ext->>API: POST /api/analyze { text: "..." }
    
    activate API
    API->>API: Compute MD5 Hash reportId & check cache
    API->>Agents: Asynchronously dispatch via asyncio.gather()
    
    par Agent 1: Social Engineering
        Agents->>Agents: PyTorch BiLSTM (Phishing & Spam Scoring)
    and Agent 2: Emotional Manipulation
        Agents->>Agents: Extract Emotional Vectors (Fear/Urgency)
    and Agent 3: Synthetic AI Text
        Agents->>Agents: Dual-Pooling Sequence Model (AI Prob)
    and Agent 4: Misinformation
        Agents->>Agents: Query Google Fact Check API
    end

    Agents-->>API: Consolidate individual threat vectors
    API->>Engine: Calculate Final Risk Score & Map DOM Highlights
    Engine-->>API: Unified JSON Report & AI Summary
    API->>API: Save report to backend/cache/{reportId}.json
    API-->>Ext: Return Complete Threat Payload
    deactivate API

    Ext->>User: Renders On-Screen Cyberpunk Warning Card
    User->>Ext: Clicks "View Full SOC Telemetry"
    Ext->>Dash: Opens /analysis?reportId={reportId}
    Dash->>API: GET /api/analyze/{reportId}
    API-->>Dash: Returns cached telemetry
    Dash->>User: Displays 3D Scanning Core & 6-Axis Radar
```

---

## 5. Security & Architectural Strengths

1. **Zero External Latency Dependency:**
   * Critical threat filters (SMS Spam and Phishing classifiers) run on local PyTorch weights on standard client CPUs with **1.27 ms execution latency**.
2. **Graceful Fallback Resilience:**
   * If third-party APIs (Google Fact Check or Cloud LLMs) encounter network timeouts or quota exhaustion, local PyTorch models continue uninterrupted protection.
3. **Explainable AI (XAI) by Design:**
   * Rather than serving as an opaque black-box detector, the system highlights the exact deceptive clauses on the DOM with explanations of the cognitive bias exploited.
4. **Cross-Origin Universal Compatibility:**
   * Pure decoupled architecture: client scripts communicate via standard JSON over REST APIs, allowing deployment across Chrome, Edge, Firefox, and Electron desktop wrappers.
