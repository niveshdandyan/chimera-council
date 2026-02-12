# 🧬 Chimera Council

A bio-inspired multi-model LLM council that treats AI models as **specialized brain regions** and runs a 5-phase cognitive pipeline: cortical processing, split-brain deliberation, dream-state creativity, evolutionary breeding, and immune maturation.

> What if we stopped treating LLMs like panelists at a conference... and started treating them like **neurons**, **ant colonies**, **immune cells**, and **dreaming brains**?

## What Makes This Different

Most multi-model systems ask several LLMs the same question and pick the best answer. The Chimera Council does something fundamentally different:

| Traditional Council | Chimera Council |
|---|---|
| All models answer the same question | Each model gets a **specialized brain-region role** |
| One round of responses | **5 phases** of refinement |
| Voting = popularity contest | Voting drives **evolutionary selection** |
| Synthesis = one model summarises | Synthesis emerges from **breeding + mutation** |
| No creativity mechanism | Deliberate **dream phase** for creative leaps |
| No memory | **Immune memory** for future improvement |

## The 5 Phases

```
Phase 1: 🧠 Cortical Processing     — 6 models as specialized brain regions (parallel)
Phase 2: 💥 Split-Brain Deliberation — Two isolated hemispheres debate, then reconcile
Phase 3: 🌙 Dreaming                — High-temperature free association + filtering
Phase 4: 🧬 Evolutionary Breeding   — Selection → crossover → mutation across generations
Phase 5: 🦠 Immune Maturation       — Micro-polishing + memory cell storage
```

### Brain Region Roles (Phase 1)

| Role | Specialization |
|---|---|
| 🔍 Prefrontal Cortex | Pure logical reasoning, step-by-step analysis |
| ⚠️ Amygdala | Risk assessment, edge cases, failure modes |
| 🎨 Right Hemisphere | Lateral thinking, analogies, unexpected connections |
| 🔬 Cerebellum | Fact-checking, error detection, verification |
| 📚 Hippocampus | Historical context, precedents, patterns |
| 💬 Wernicke's Area | Communication clarity, audience awareness |

## Modes

Not every question needs the full pipeline. Choose your depth:

| Mode | Phases | Time | Best For |
|---|---|---|---|
| ⚡ Quick | Cortical only | ~5s | Simple factual questions |
| 🧠 Think | + Split-Brain | ~15s | Analysis and comparison |
| 🌙 Dream | + Dreaming | ~10s | Creative and brainstorming |
| 🧬 Evolve | + Evolution | ~30s | Important decisions |
| 💀 Full Chimera | All 5 phases | ~40s | When you need the absolute best |

## Quick Start

### Prerequisites
- Python 3.9+
- An AI Gateway API key

### Run

```bash
export AI_GATEWAY_API_KEY="your-api-key-here"
cd scripts
python3 server.py
```

Open [http://localhost:8788](http://localhost:8788) in your browser.

### CLI Mode

```bash
export AI_GATEWAY_API_KEY="your-api-key-here"
cd scripts
python3 chimera.py full "What's the best database for a social media app?"
```

Available modes: `quick`, `think`, `dream`, `evolve`, `full`

## Architecture

```
chimera-council/
├── SKILL.md              # Claude Code skill definition
├── README.md             # This file
└── scripts/
    ├── server.py          # HTTP server (ThreadingHTTPServer + SSE)
    ├── chimera.py         # Main orchestrator + CLI
    ├── phases.py          # All 5 Chimera phases
    ├── ai_gateway.py      # AI Gateway client (temperature + per-model prompts)
    ├── memory.py          # Immune memory persistence (~/.chimera-council/)
    └── static/
        ├── index.html     # Dashboard UI
        └── app.js         # Frontend JavaScript
```

## Claude Code Skill

Install as a Claude Code skill:

```bash
cp -r chimera-council ~/.claude/skills/chimera-council
```

Triggers on: "chimera council", "brain council", "deep council", "evolve an answer", "dream council", "full chimera"

## Available Models

- Claude Sonnet 4.5, Claude Opus 4.5 (Anthropic)
- GPT-4o, GPT-5.1 (OpenAI)
- Gemini 2.5 Flash, Gemini 2.5 Pro (Google)
- Grok 4 (xAI)
- Kimi K2.5 (Moonshot)
- DeepSeek R1 (DeepSeek)

## Inspiration

- **Cortical Processing**: Human brain architecture — specialized regions collaborating through the thalamus
- **Split-Brain**: Roger Sperry's split-brain experiments — isolated hemispheres reveal hidden assumptions
- **Dreaming**: REM sleep consolidation and the Default Mode Network — creativity from structured chaos
- **Evolutionary Breeding**: Genetic algorithms — selection, crossover, and mutation applied to text
- **Immune Maturation**: Adaptive immune system — clonal selection, somatic hypermutation, and immune memory

## License

MIT
