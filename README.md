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
│   │   ├── ai_service.py          # Gemini 3.5 Flash Lite client, validation & trace capture
│   │   ├── base_agent.py          # Abstract domain-agnostic agent interface
│   │   ├── text_agent.py          # NLP & sentiment extraction
│   │   ├── vision_agent.py        # Object, condition & damage detection (real uploads)
│   │   ├── document_agent.py      # Invoice OCR & order verification
│   │   └── audio_agent.py         # Speech recognition & tone analysis
│   ├── verifier/
│   │   └── cross_modal_verifier.py# C(N,2) pairwise comparison & divergence math
│   ├── decision/
│   │   └── decision_engine.py     # Threshold policy & dynamic explanation synthesis
│   ├── logging/
│   │   └── lineage.py             # Causal DAG builder (nodes & edges)
│   ├── models/
│   │   └── schemas.py             # Pydantic data schemas (incl. gemini_trace)
│   ├── api/
│   │   └── routes.py              # FastAPI endpoints (/api/health, /api/verify-return, /api/scenarios)
│   ├── .env.example               # Safe template for local environment variables
│   ├── main.py                    # Application entrypoint & CORS
│   └── requirements.txt
├── frontend/                      # React 19 + Vite + Lucide Icons
│   ├── public/                    # Sample assets (leather_jacket.jpg, denim_jeans.jpg)
│   ├── src/
│   │   ├── components/
│   │   │   ├── EcommerceLeft.jsx      # 50% Customer return experience + Custom Live Upload
│   │   │   ├── AgentDashboard.jsx     # 50% Pipeline Flow, Causal DAG & tab switcher
│   │   │   ├── GeminiOutputViewer.jsx # Real Gemini prompt/raw response/output inspector
│   │   │   ├── MonitoringDashboard.jsx# Real-time cards, tables, charts & reliability monitoring
│   │   │   └── InspectionModal.jsx    # Raw JSON & DAG node inspector
│   │   ├── App.jsx                    # Split screen layout, history & Light/Dark theme toggle
│   │   ├── App.css                    # Polished glassmorphism styles
│   │   └── index.css                  # Design tokens, typography & Light/Dark themes
│   └── package.json
├── START_PROJECT.bat              # One-click Windows launcher (checks deps, opens browser)
├── STOP_PROJECT.bat               # Safely stops services on ports 8000 & 5173
└── tests/
    ├── test_pipeline.py           # Pytest suite for parallel agents, verifier & DAG
    └── test_vision_gemini.py      # Pytest suite for Gemini Vision validation, fallback & errors
```

---

## 4. How to Run the Project

### Prerequisites
- Python 3.10+
- Node.js 18+

### Install Dependencies
```bash
pip install -r backend/requirements.txt
cd frontend && npm install
```

### Configure Environment Variables (Optional for Live AI)
Copy `backend/.env.example` to `backend/.env` and add your Gemini API key:
```env
GEMINI_API_KEY=your_google_gemini_api_key_here
GEMINI_MODEL=gemini-3.5-flash-lite
GEMINI_MODEL_DISPLAY=Gemini 3.5 Flash Lite
GEMINI_TIMEOUT_SECONDS=30
```
> **Security Note:** `backend/.env` is excluded by `.gitignore`. Never commit API keys or expose them in frontend code.

### Option A: One-Click Windows Launcher
Double-click **`START_PROJECT.bat`** to automatically:
1. Verify Python, Node.js, backend packages, and `frontend/node_modules`.
2. Start FastAPI (`http://localhost:8000`) and Vite (`http://localhost:5173`).
3. Wait until port `5173` is ready and open the app in your default browser.

To stop both services safely, double-click **`STOP_PROJECT.bat`**.

### Option B: Manual Start
Open a terminal in the project root:
```bash
python -m uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
API docs available at: `http://localhost:8000/docs`

Open a second terminal in `frontend/`:
```bash
npm run dev
```
Open `http://localhost:5173/` in your browser.

### Run Automated Tests
```bash
python -m pytest tests/ -v
```

---

## 5. Real Multi-Modal AI vs Deterministic Fallback (Hybrid Mode)

The architecture supports both **Live Cloud Multi-Modal AI** and **Deterministic Local Simulation**:
- **Live AI Mode**: Activated by configuring a [Google Gemini API Key](https://aistudio.google.com/app/apikey) in `backend/.env` or via the top-bar modal.
  - Uses **`gemini-3.5-flash-lite`** via the official `google-genai` SDK with configurable 30s timeouts.
  - Analyzes **real uploaded photographs** (`JPEG`, `JPG`, `PNG`, `WEBP`, validated via Pillow) without silently substituting sample images on custom upload failures.
  - Extracts structured visual intelligence: `item_name`, `visual_category`, `damage`, `damage_location`, `visible_defects`, `claimed_damage_supported`, `confidence`, and `summary`.
  - Runs live NLP, document OCR, and audio analysis across all four agents.
  - Captures real request/response traces (`gemini_trace`) for inspection in the UI.
- **Deterministic Local Fallback**: When no API key is configured or if the API is unreachable, preset scenarios safely fall back to deterministic local execution without crashing.

---

## 6. Key UI Features
- **Custom Live Upload**: Upload real product photos from your computer with client-side format/size validation, preview, filename display, and live error feedback.
- **View Gemini Outputs**: Inspect per-agent input data, exact prompt sent to Gemini, raw Gemini response, processed agent output, API status (`Success` / `Failed` / `Fallback`), confidence, and latency — clearly separated from the final cross-modal verification result.
- **AI Agent Monitoring Dashboard**: Real-time performance cards, performance table, confidence/latency/API/agreement charts, execution history (persisted locally in `localStorage`), filters by agent & run, and reliability monitoring distinguishing **Confidence**, **Consistency**, and **Correctness (`Not verified`)**.
- **Light / Dark Theme Toggle**: Switch between Dark and Light themes in the header (persisted locally).

