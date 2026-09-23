# Domain-Agnostic Multi-Agent Verification Architecture
**Semester 3 Engineering Design & Innovation (EDI) Project**

## 1. Project Concept & Vision
This project addresses fundamental gaps in modern Agentic AI systems:
- **Cross-Modal Hallucination & Discrepancy**: Single agents or isolated modalities often produce confident but contradictory assertions.
- **Lack of Verifiable Consensus**: In multi-agent systems, agents need a mathematical, domain-agnostic mechanism to evaluate consistency across heterogeneous modalities (Text, Vision, Document OCR, Voice Audio).
- **Explainability & Causal Lineage**: Decisions must not be black-box outputs; every conclusion must trace back through a Directed Acyclic Graph (DAG) of agent outputs and pairwise verification tests.

### Primary Demonstration Testbed
**E-Commerce Return & Exchange Fraud Prevention**:
- Product: Urban Rider Genuine Leather Jacket (₹2,499)
- Customer Claim: Broken front zipper
- Agent Evaluation:
  - **Text Agent** (NLP): Analyzes customer claim and reason → *Leather Jacket, Broken zipper* (90% conf)
  - **Vision Agent** (Visual Feature Extractor): Analyzes uploaded image → *Denim Jeans, No damage* (85% conf)
  - **Document Agent** (Invoice OCR): Verifies order ID and item → *Leather Jacket* (95% conf)
  - **Audio Agent** (Speech-to-Text & Prosody): Verifies voice note → *Leather Jacket, Broken zipper* (80% conf)

Because the architecture operates on generic extracted fact dictionaries, the verifier and decision engine can be seamlessly repurposed for **Insurance Claims, KYC Verification, Banking Fraud, or Medical Diagnostics**.

---

## 2. Mathematical Divergence & Decision Logic

### Pairwise Cross-Modal Comparisons
For $N = 4$ independent agents, there are:
$$C(4, 2) = \frac{4 \times 3}{2} = 6 \text{ pairwise comparisons}$$

1. Text ↔ Vision
2. Text ↔ Document
3. Text ↔ Audio
4. Vision ↔ Document
5. Vision ↔ Audio
6. Document ↔ Audio

### Joint Confidence & Conflict Penalties
For each pair of agents $(A_i, A_j)$ with confidences $c_i$ and $c_j$:
$$\text{Joint Potential Weight } W_{ij} = c_i \times c_j$$
If their extracted facts match:
$$\text{Conflict Penalty}_{ij} = 0$$
If their extracted facts mismatch:
$$\text{Conflict Penalty}_{ij} = W_{ij} = c_i \times c_j$$

### Confidence-Weighted Divergence Score ($D$)
$$D = \frac{\sum_{(i,j) \in \text{Mismatches}} c_i \cdot c_j}{\sum_{\text{all pairs}} c_i \cdot c_j}$$

In the default intentional fraud demonstration:
- Total potential weight = $4.588$
- Sum of mismatch penalties (pairs involving Vision) = $2.253$
- Divergence $D = \frac{2.253}{4.588} \approx 0.491$ ($49.1\%$ conflict)

### Decision Engine Policy
$$\begin{cases} 
D \le 0.20 & \longrightarrow \mathbf{AUTO\_APPROVE} \\ 
0.20 < D \le 0.35 & \longrightarrow \mathbf{SECONDARY\_RECHECK} \\ 
D > 0.35 & \longrightarrow \mathbf{ESCALATE\_TO\_HUMAN} 
\end{cases}$$

---

## 3. Architecture & Codebase Structure

```
EDI_MultiAgent_Project/
├── backend/
│   ├── agents/
│   │   ├── base_agent.py          # Abstract domain-agnostic agent interface
│   │   ├── text_agent.py          # NLP & sentiment extraction
│   │   ├── vision_agent.py        # Object & visual feature detection
│   │   ├── document_agent.py      # Invoice OCR & order verification
│   │   └── audio_agent.py         # Speech recognition & tone analysis
│   ├── verifier/
│   │   └── cross_modal_verifier.py# C(N,2) pairwise comparison & divergence math
│   ├── decision/
│   │   └── decision_engine.py     # Threshold policy & dynamic explanation synthesis
│   ├── logging/
│   │   └── lineage.py             # Causal DAG builder (nodes & edges)
│   ├── models/
│   │   └── schemas.py             # Pydantic data schemas
│   ├── api/
│   │   └── routes.py              # FastAPI endpoints (/api/verify-return, /api/scenarios)
│   ├── main.py                    # Application entrypoint & CORS
│   └── requirements.txt
├── frontend/                      # React 19 + Vite + Lucide Icons
│   ├── public/                    # Realistic assets (leather_jacket.jpg, denim_jeans.jpg)
│   ├── src/
│   │   ├── components/
│   │   │   ├── EcommerceLeft.jsx  # 50% Customer return experience
│   │   │   ├── AgentDashboard.jsx # 50% AI engine live execution internals
│   │   │   └── InspectionModal.jsx# Raw JSON & DAG node inspector
│   │   ├── App.jsx                # Split screen layout & state management
│   │   ├── App.css                # Polished glassmorphism styles
│   │   └── index.css              # Design tokens & typography
│   └── package.json
└── tests/
    └── test_pipeline.py           # Pytest test suite for parallel agents & math
```

---

## 4. How to Run the Project

### Prerequisites
- Python 3.10+
- Node.js 18+

### Step 1: Start the Backend Server
Open a terminal in `d:/EDI_MultiAgent_Project`:
```bash
python -m uvicorn backend.main:app --host 0.0.0.0 --port 8000 --reload
```
API docs available at: `http://localhost:8000/docs`

### Step 2: Start the Frontend Application
Open a second terminal in `d:/EDI_MultiAgent_Project/frontend`:
```bash
npm run dev
```
Open `http://localhost:5173/` in your browser.

### Step 3: Run Automated Tests
```bash
python -m pytest tests/ -v
```

---

## 5. Real Multi-Modal AI vs Deterministic Fallback (Hybrid Mode)

The architecture supports both **Live Cloud Multi-Modal AI** and **Deterministic Local Simulation**:
- **Live AI Mode**: Activated by entering a free [Google Gemini API Key](https://aistudio.google.com/app/apikey).
  - Uses `gemini-2.5-flash` with zero GPU VRAM consumption.
  - Performs real visual feature detection on uploaded images (`leather_jacket.jpg` vs `denim_jeans.jpg`).
  - Performs real NLP entity extraction from customer statements.
  - Can be activated directly in the UI via the top-bar modal or via `.env` (`GEMINI_API_KEY=...`).
- **Deterministic Local Fallback**: When no API key is provided or if internet disconnects, the system seamlessly operates in deterministic mode so your live demonstration **never crashes or freezes**.

