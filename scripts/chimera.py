#!/usr/bin/env python3
"""Chimera Council — Main orchestrator.

Runs the selected mode pipeline across the 5 bio-inspired phases.
Can be used as a CLI tool or imported by the server.
"""

import json
import sys
import time

from phases import (
    phase1_cortical,
    phase2_split_brain,
    phase3_dreaming,
    phase4_evolution,
    phase5_immune,
)
from memory import save_memory, find_relevant_memories

# Default model roster
DEFAULT_MODELS = [
    "anthropic/claude-sonnet-4.5",
    "openai/gpt-5.1",
    "google/gemini-2.5-pro",
    "deepseek/deepseek-r1",
    "x-ai/grok-4",
    "google/gemini-2.5-flash",
]

MODES = {
    "quick":   {"phases": [1],             "description": "Cortical only (⚡ ~5s)"},
    "think":   {"phases": [1, 2],          "description": "Cortical + Split-Brain (🧠 ~15s)"},
    "dream":   {"phases": [1, 3],          "description": "Cortical + Dreaming (🌙 ~10s)"},
    "evolve":  {"phases": [1, 2, 4],       "description": "Cortical + Split-Brain + Evolution (🧬 ~30s)"},
    "full":    {"phases": [1, 2, 3, 4, 5], "description": "Full Chimera — all 5 phases (💀 ~40s)"},
}


def run_chimera(prompt: str, api_key: str, mode: str = "full",
                model_ids: list = None, emit=None) -> dict:
    """Run the Chimera Council pipeline.

    Args:
        prompt:    The user's question.
        api_key:   AI Gateway API key.
        mode:      One of: quick, think, dream, evolve, full.
        model_ids: List of model IDs to use (defaults to DEFAULT_MODELS).
        emit:      Optional callback for SSE events: emit(dict).

    Returns:
        Full pipeline result dict.
    """
    if model_ids is None:
        model_ids = DEFAULT_MODELS[:]

    mode_config = MODES.get(mode, MODES["full"])
    phases_to_run = mode_config["phases"]

    if emit:
        emit({
            "type": "pipeline_start",
            "mode": mode,
            "mode_description": mode_config["description"],
            "phases": phases_to_run,
            "models": model_ids,
            "message": f"Chimera Council — {mode_config['description']}",
        })

    t0 = time.monotonic()
    result = {
        "prompt": prompt,
        "mode": mode,
        "mode_description": mode_config["description"],
        "phases": {},
    }

    # Check immune memory for relevant past patterns
    memories = find_relevant_memories(prompt)
    if memories and emit:
        emit({"type": "memory_recall", "count": len(memories),
              "message": f"Found {len(memories)} relevant memory cell(s) from past runs"})

    # --- PHASE 1: Cortical Processing ---
    cortical = phase1_cortical(prompt, model_ids, api_key, emit=emit)
    result["phases"]["cortical"] = cortical

    # Determine what we have for downstream phases
    analytical_content = ""
    candidates_for_evolution = []

    if 1 in phases_to_run and 2 not in phases_to_run and 3 not in phases_to_run:
        # Quick mode — just format the cortical results as the final answer
        best_cortical = max(cortical["results"],
                           key=lambda r: len(r["content"]) if r["status"] == "success" else 0)
        result["final_answer"] = best_cortical["content"]
        result["final_source"] = "cortical (best single response)"

    # --- PHASE 2: Split-Brain Deliberation ---
    if 2 in phases_to_run:
        split_brain = phase2_split_brain(prompt, cortical["results"], api_key, emit=emit)
        result["phases"]["split_brain"] = split_brain
        analytical_content = split_brain["reconciliation"]["content"]

        candidates_for_evolution.append({
            "label": "Left-Brain",
            "content": split_brain["left_hemisphere"]["content"],
            "origin": "left_hemisphere",
        })
        candidates_for_evolution.append({
            "label": "Right-Brain",
            "content": split_brain["right_hemisphere"]["content"],
            "origin": "right_hemisphere",
        })
        candidates_for_evolution.append({
            "label": "Reconciled",
            "content": split_brain["reconciliation"]["content"],
            "origin": "reconciliation",
        })

        if 4 not in phases_to_run and 5 not in phases_to_run:
            result["final_answer"] = analytical_content
            result["final_source"] = "split-brain reconciliation"

    # --- PHASE 3: Dreaming ---
    if 3 in phases_to_run:
        if not analytical_content:
            # Dream mode without split-brain — use best cortical result
            best = max(cortical["results"],
                       key=lambda r: len(r["content"]) if r["status"] == "success" else 0)
            analytical_content = best["content"]

        dreaming = phase3_dreaming(prompt, analytical_content, api_key,
                                   model_ids, emit=emit)
        result["phases"]["dreaming"] = dreaming

        if dreaming["has_insights"]:
            candidates_for_evolution.append({
                "label": "Dream-Enhanced",
                "content": dreaming["filtered_insights"],
                "origin": "dreaming",
            })

        if 4 not in phases_to_run and 5 not in phases_to_run:
            if dreaming["has_insights"]:
                result["final_answer"] = dreaming["filtered_insights"]
                result["final_source"] = "dream-enhanced analytical"
            else:
                result["final_answer"] = analytical_content
                result["final_source"] = "analytical (no dream insights)"

    # --- PHASE 4: Evolutionary Breeding ---
    if 4 in phases_to_run:
        if not candidates_for_evolution:
            # If we skipped phase 2, use cortical results as candidates
            for r in cortical["results"]:
                if r["status"] == "success":
                    candidates_for_evolution.append({
                        "label": f"{r['emoji']} {r['role_name']}",
                        "content": r["content"],
                        "origin": "cortical",
                    })

        evolution = phase4_evolution(prompt, candidates_for_evolution, api_key,
                                     model_ids, generations=2, emit=emit)
        result["phases"]["evolution"] = evolution
        evolved_content = evolution["winner"]["content"]

        if 5 not in phases_to_run:
            result["final_answer"] = evolved_content
            result["final_source"] = f"evolved ({evolution['winner']['label']})"

    # --- PHASE 5: Immune Maturation ---
    if 5 in phases_to_run:
        winning_content = result.get("final_answer", evolved_content if 4 in phases_to_run else analytical_content)
        immune = phase5_immune(prompt, winning_content, api_key, model_ids, emit=emit)
        result["phases"]["immune"] = immune
        result["final_answer"] = immune["polished_content"]
        result["final_source"] = "immune-matured"

        # Save memory cell
        if immune.get("memory_cell"):
            save_memory(prompt, immune["memory_cell"], mode=mode)

    total_duration = time.monotonic() - t0
    result["total_duration"] = round(total_duration, 3)

    if emit:
        emit({
            "type": "pipeline_complete",
            "mode": mode,
            "total_duration": result["total_duration"],
            "final_source": result.get("final_source", "unknown"),
            "message": f"Chimera Council complete — {result['total_duration']}s total",
        })

    return result


# ---------------------------------------------------------------------------
# CLI interface
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import os

    api_key = os.environ.get("AI_GATEWAY_API_KEY", "")
    if not api_key:
        print("Error: set AI_GATEWAY_API_KEY environment variable", file=sys.stderr)
        sys.exit(1)

    mode = sys.argv[1] if len(sys.argv) > 1 else "full"
    if mode not in MODES:
        print(f"Unknown mode '{mode}'. Available: {', '.join(MODES.keys())}", file=sys.stderr)
        sys.exit(1)

    prompt = " ".join(sys.argv[2:]) if len(sys.argv) > 2 else input("Prompt: ")

    def cli_emit(event):
        phase = event.get("phase", event.get("type", ""))
        status = event.get("status", "")
        msg = event.get("message", "")
        print(f"  [{phase}] {status}: {msg}", file=sys.stderr, flush=True)

    print(f"\n🧬 Chimera Council — mode: {mode}", file=sys.stderr)
    print(f"   {MODES[mode]['description']}\n", file=sys.stderr)

    result = run_chimera(prompt, api_key, mode=mode, emit=cli_emit)

    print("\n" + "=" * 60)
    print("CHIMERA COUNCIL — FINAL ANSWER")
    print("=" * 60)
    print(result.get("final_answer", "(no answer)"))
    print("=" * 60)
    print(f"Mode: {mode} | Source: {result.get('final_source', '?')} | "
          f"Time: {result.get('total_duration', '?')}s")
