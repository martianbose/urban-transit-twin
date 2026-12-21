# Urban Transit Twin

**Urban Transit Twin** is an open-source software project for modeling, routing, and comparing multimodal city transport systems. It focuses on how subways, metros, commuter trains, buses, highways, airport and railway hubs, and safe pedestrian walkways work together, with built-in attention to step-free accessibility and traffic/crowd management.

Rather than claiming to construct physical infrastructure in code, the repository serves as a planning and simulation sandbox. You can validate shared data contracts, compute accessible routes, run time-bucketed queue and congestion checks, and expose baseline simulations through an API before scaling into full scenario diffs and map visualizations.

## Core Capabilities
- Multimodal Network Modeling: Transit corridors (`metro`, `rail`, `bus`), roadways (`hwy`), walkways (`walk`), and transfer links (`xfer`).
- Accessibility-Aware Routing: Enforces `step_free`, `elevator_operational`, and grade limits alongside transfer penalties.
- Crowd & Congestion Simulation: Tracks per-bucket queues, boarding capacity limits, BPR travel-time scaling, and conservation tolerances.
- Contract-First Verification: Strict Pydantic schemas and `pytest` checks in GitHub Actions.

## Repository Structure
| Path | Status | Purpose |
|---|---|---|
| `contracts/` | Active (`W0`) | Schemas (`schemas.py`), scoring helper (`scoring.py`), conventions, and baseline fixtures |
| `engine/graph/` | Active (`W1–W2`) | Multimodal graph builder (`builder.py`) and accessibility checks |
| `engine/routing/` | Active (`W2`) | Shortest-path and step-free router (`router.py`) |
| `engine/sim/` | Active (`W3`) | Queue and congestion simulator (`runner.py`) with conservation checks |
| `api/` | Active (`W4` starter) | FastAPI service (`main.py`) exposing `/health` and `/simulate` |
| `tests/` | Active | Contract validation and engine smoke tests |
| `data/` | Planned (`W1` expansion) | Multi-hub GeoJSON networks and surge scenario packs |
| `web/` | Planned (`W5`) | Interactive map UI for flows, accessibility toggles, and A/B diffs |
| `docs/` | Planned | Methodology notes, calibration assumptions, and benchmark reports |

## Quick Start
Run `PYTHONPATH=. pytest -q` and `uvicorn api.main:app --reload`.

## License
Distributed under the MIT License. See `LICENSE` for details.
