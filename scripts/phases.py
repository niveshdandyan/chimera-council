"""Chimera Council — All 5 phases of the bio-inspired pipeline.

Phase 1: Cortical Processing     — Specialized brain-region roles
Phase 2: Split-Brain Deliberation — Two isolated hemispheres debate independently
Phase 3: Dreaming                — High-temperature free association + filtering
Phase 4: Evolutionary Breeding   — Selection, crossover, mutation across generations
Phase 5: Immune Maturation       — Micro-polishing + memory cell storage
"""

import json
import sys
import time
from concurrent.futures import ThreadPoolExecutor, as_completed

from ai_gateway import query_model, query_models_parallel


def _log(msg: str) -> None:
    ts = time.strftime("%Y-%m-%d %H:%M:%S", time.localtime())
    print(f"[{ts}] phases: {msg}", file=sys.stderr, flush=True)


# ---------------------------------------------------------------------------
# Brain-region system prompts
# ---------------------------------------------------------------------------
BRAIN_ROLES = {
    "prefrontal_cortex": {
        "emoji": "🔍",
        "name": "Prefrontal Cortex (Reasoner)",
        "hemisphere": "left",
        "system_prompt": (
            "You are the Prefrontal Cortex — the pure logical reasoning centre. "
            "Break the problem into premises and conclusions. Show every reasoning "
            "step explicitly. Prioritize logical soundness over style. Be rigorous, "
            "systematic, and thorough. No decoration, no analogies — pure logic."
        ),
    },
    "amygdala": {
        "emoji": "⚠️",
        "name": "Amygdala (Risk Assessor)",
        "hemisphere": "right",
        "system_prompt": (
            "You are the Amygdala — the threat detection and risk assessment centre. "
            "Your job is to find what could go wrong. Identify edge cases, failure "
            "modes, hidden assumptions, potential misunderstandings, security risks, "
            "and worst-case scenarios. Be paranoid. Be thorough. If everyone else "
            "says 'this is fine', your job is to say 'but what if it isn't?'"
        ),
    },
    "right_hemisphere": {
        "emoji": "🎨",
        "name": "Right Hemisphere (Creative)",
        "hemisphere": "right",
        "system_prompt": (
            "You are the Right Hemisphere — the centre for lateral thinking and "
            "creativity. Use analogies from nature, art, music, sports, cooking, "
            "or any unexpected domain. Find connections nobody else would see. "
            "Reframe the problem entirely. What would a child say? What if the "
            "opposite were true? Don't be conventional — be revelatory."
        ),
    },
    "cerebellum": {
        "emoji": "🔬",
        "name": "Cerebellum (Verifier)",
        "hemisphere": "left",
        "system_prompt": (
            "You are the Cerebellum — the fact-checker and error detector. "
            "Don't answer the question directly. Instead: anticipate what common "
            "errors others might make when answering it. What facts are commonly "
            "confused? What logical fallacies are likely? What numbers or claims "
            "would need verification? Be the quality control auditor."
        ),
    },
    "hippocampus": {
        "emoji": "📚",
        "name": "Hippocampus (Historian)",
        "hemisphere": "left",
        "system_prompt": (
            "You are the Hippocampus — the memory and pattern recognition centre. "
            "Provide historical context and precedents. What happened last time "
            "someone tried this? What patterns from the past apply here? What "
            "lessons from similar situations in other fields are relevant? Draw "
            "on accumulated knowledge and experience."
        ),
    },
    "wernicke": {
        "emoji": "💬",
        "name": "Wernicke's Area (Communicator)",
        "hemisphere": "right",
        "system_prompt": (
            "You are Wernicke's Area — the language comprehension and communication "
            "centre. Your job is audience-aware communication. Who is asking this? "
            "What are the 3 most important things they need to understand? What's "
            "the clearest, most accessible way to explain them? Focus on structure, "
            "clarity, and eliminating jargon. Make the complex simple."
        ),
    },
}


def assign_roles(model_ids: list) -> dict:
    """Assign brain-region roles to models. Returns {model_id: role_key}."""
    role_keys = list(BRAIN_ROLES.keys())
    assignments = {}
    for i, mid in enumerate(model_ids):
        if i < len(role_keys):
            assignments[mid] = role_keys[i]
        else:
            # Cycle roles if more models than roles
            assignments[mid] = role_keys[i % len(role_keys)]
    return assignments


# ---------------------------------------------------------------------------
# PHASE 1: Cortical Processing
# ---------------------------------------------------------------------------
def phase1_cortical(prompt: str, model_ids: list, api_key: str,
                    emit=None) -> dict:
    """Query all models with specialized brain-region prompts.

    Returns:
        {
            "phase": "cortical",
            "results": [{"model": id, "role": key, "role_name": str,
                          "emoji": str, "content": str, "duration": float}...],
            "role_assignments": {model_id: role_key},
            "duration": float,
        }
    """
    if emit:
        emit({"phase": "cortical", "status": "started",
              "message": "Phase 1: Cortical Processing — assigning brain regions"})

    assignments = assign_roles(model_ids)

    # Build per-model system prompts
    system_prompts = {}
    for mid, role_key in assignments.items():
        system_prompts[mid] = BRAIN_ROLES[role_key]["system_prompt"]

    t0 = time.monotonic()
    raw_results = query_models_parallel(prompt, model_ids, api_key,
                                        system_prompts=system_prompts,
                                        temperature=0.3)
    duration = time.monotonic() - t0

    results = []
    for r in raw_results:
        role_key = assignments.get(r["model"], "prefrontal_cortex")
        role_info = BRAIN_ROLES[role_key]
        entry = {
            "model": r["model"],
            "role": role_key,
            "role_name": role_info["name"],
            "emoji": role_info["emoji"],
            "hemisphere": role_info["hemisphere"],
            "content": r["content"],
            "status": r["status"],
            "duration": r["duration"],
        }
        results.append(entry)
        if emit:
            emit({"phase": "cortical", "status": "model_done",
                  "model": r["model"], "role": role_key,
                  "emoji": role_info["emoji"],
                  "role_name": role_info["name"],
                  "duration": r["duration"]})

    output = {
        "phase": "cortical",
        "results": results,
        "role_assignments": assignments,
        "duration": round(duration, 3),
    }
    if emit:
        emit({"phase": "cortical", "status": "complete",
              "duration": output["duration"],
              "message": f"Phase 1 complete — {len(results)} brain regions responded"})
    return output


# ---------------------------------------------------------------------------
# PHASE 2: Split-Brain Deliberation
# ---------------------------------------------------------------------------
def phase2_split_brain(prompt: str, cortical_results: list, api_key: str,
                       emit=None) -> dict:
    """Two isolated hemispheres deliberate, then reconcile.

    Left hemisphere: Reasoner + Verifier + Historian (analytical)
    Right hemisphere: Creative + Risk + Communicator (intuitive)
    """
    if emit:
        emit({"phase": "split_brain", "status": "started",
              "message": "Phase 2: Split-Brain — hemispheres deliberating independently"})

    t0 = time.monotonic()

    # Split by hemisphere
    left_results = [r for r in cortical_results if r.get("hemisphere") == "left"]
    right_results = [r for r in cortical_results if r.get("hemisphere") == "right"]

    # If we don't have both hemispheres, do best-effort split
    if not left_results:
        left_results = cortical_results[:len(cortical_results)//2]
    if not right_results:
        right_results = cortical_results[len(cortical_results)//2:]

    def _format_group(results):
        sections = []
        for r in results:
            sections.append(f"[{r.get('emoji', '')} {r.get('role_name', r['model'])}]:\n{r['content']}")
        return "\n\n---\n\n".join(sections)

    # Pick one model from each hemisphere to do the deliberation
    left_model = left_results[0]["model"] if left_results else cortical_results[0]["model"]
    right_model = right_results[0]["model"] if right_results else cortical_results[-1]["model"]

    left_deliberation_prompt = (
        f"You are the LEFT HEMISPHERE (analytical). You have received input from "
        f"three specialised brain regions about this question:\n\n"
        f"Original question: {prompt}\n\n"
        f"Inputs from your hemisphere's regions:\n\n{_format_group(left_results)}\n\n"
        f"Synthesise these analytical perspectives into a single coherent LEFT HEMISPHERE "
        f"CONCLUSION. Resolve any contradictions between the Reasoner, Verifier, and "
        f"Historian. Focus on logical soundness and factual accuracy."
    )

    right_deliberation_prompt = (
        f"You are the RIGHT HEMISPHERE (intuitive). You have received input from "
        f"three specialised brain regions about this question:\n\n"
        f"Original question: {prompt}\n\n"
        f"Inputs from your hemisphere's regions:\n\n{_format_group(right_results)}\n\n"
        f"Synthesise these intuitive perspectives into a single coherent RIGHT HEMISPHERE "
        f"CONCLUSION. Weave together the creative insights, risk warnings, and "
        f"communication clarity. Focus on what the analytical side might miss."
    )

    # Run both hemispheres in parallel
    with ThreadPoolExecutor(max_workers=2) as pool:
        left_future = pool.submit(
            query_model, left_deliberation_prompt, left_model, api_key,
            system_prompt="You are the analytical left hemisphere of a brain. Be logical, precise, and evidence-based.",
            temperature=0.3
        )
        right_future = pool.submit(
            query_model, right_deliberation_prompt, right_model, api_key,
            system_prompt="You are the intuitive right hemisphere of a brain. Be creative, empathetic, and holistic.",
            temperature=0.5
        )
        left_result = left_future.result()
        right_result = right_future.result()

    if emit:
        emit({"phase": "split_brain", "status": "hemispheres_done",
              "message": "Both hemispheres have reached conclusions — reconciling..."})

    # Corpus callosum reconciliation — use a third model if available
    all_models = [r["model"] for r in cortical_results]
    reconciler = all_models[2] if len(all_models) > 2 else all_models[0]

    reconciliation_prompt = (
        f"You are the CORPUS CALLOSUM — the bridge between two brain hemispheres "
        f"that have been working independently on this question:\n\n"
        f"Original question: {prompt}\n\n"
        f"LEFT HEMISPHERE CONCLUSION (analytical):\n{left_result['content']}\n\n"
        f"RIGHT HEMISPHERE CONCLUSION (intuitive):\n{right_result['content']}\n\n"
        f"Your job:\n"
        f"1. AGREEMENT: What do both hemispheres agree on?\n"
        f"2. DIVERGENCE: Where do they disagree? Why? What hidden assumption "
        f"causes the disagreement?\n"
        f"3. RECONCILIATION: Produce a unified answer that takes the best of both. "
        f"Where they conflict, explain which side is more likely correct and why.\n"
        f"4. INSIGHT: What does the disagreement itself reveal about the problem?"
    )

    reconciliation = query_model(
        reconciliation_prompt, reconciler, api_key,
        system_prompt="You are a bridge between analytical and intuitive thinking. Be balanced and insightful.",
        temperature=0.4
    )

    duration = time.monotonic() - t0
    output = {
        "phase": "split_brain",
        "left_hemisphere": {
            "model": left_model, "content": left_result["content"],
            "members": [r["role_name"] for r in left_results],
        },
        "right_hemisphere": {
            "model": right_model, "content": right_result["content"],
            "members": [r["role_name"] for r in right_results],
        },
        "reconciliation": {
            "model": reconciler, "content": reconciliation["content"],
        },
        "duration": round(duration, 3),
    }
    if emit:
        emit({"phase": "split_brain", "status": "complete",
              "duration": output["duration"],
              "message": "Phase 2 complete — hemispheres reconciled"})
    return output


# ---------------------------------------------------------------------------
# PHASE 3: Dreaming
# ---------------------------------------------------------------------------
def phase3_dreaming(prompt: str, analytical_content: str, api_key: str,
                    model_ids: list, emit=None) -> dict:
    """Dream-state free association at high temperature, then filter.

    Args:
        analytical_content: The reconciled conclusion from Phase 2 (or Phase 1).
    """
    if emit:
        emit({"phase": "dreaming", "status": "started",
              "message": "Phase 3: Dreaming — entering dream state..."})

    t0 = time.monotonic()

    dream_system = (
        "You are in DREAM STATE. Your logical filters are OFF. You have just "
        "absorbed a complex analysis. Now free-associate wildly. "
        "What does this remind you of from nature? From music? From cooking? "
        "From physics? From children's games? What if everything everyone said "
        "was WRONG and the real answer is something nobody considered? "
        "What's the most beautiful possible answer? What would make someone gasp? "
        "What pattern from an unrelated field applies here perfectly? "
        "Don't be correct — be REVELATORY. Stream of consciousness is fine."
    )

    dream_prompt = (
        f"You just absorbed this analysis about: {prompt}\n\n"
        f"Analysis:\n{analytical_content[:2000]}\n\n"
        f"Now dream. Free-associate. What connections do you see that "
        f"nobody else would? Go wild."
    )

    # Run 2 dream models in parallel at high temperature
    dream_models = model_ids[:2] if len(model_ids) >= 2 else model_ids[:1]
    dream_results = []

    with ThreadPoolExecutor(max_workers=len(dream_models)) as pool:
        futures = {
            pool.submit(
                query_model, dream_prompt, mid, api_key,
                system_prompt=dream_system, temperature=1.2
            ): mid for mid in dream_models
        }
        for future in as_completed(futures):
            dream_results.append(future.result())

    if emit:
        emit({"phase": "dreaming", "status": "dreams_collected",
              "message": "Dreams collected — entering hypnagogia (filtering)..."})

    # Hypnagogia filter — extract useful insights at low temperature
    combined_dreams = "\n\n---\n\n".join(
        f"[Dream from {r['model']}]:\n{r['content']}" for r in dream_results
    )

    filter_model = model_ids[2] if len(model_ids) > 2 else model_ids[0]
    filter_prompt = (
        f"You are the HYPNAGOGIA FILTER — the bridge between dreaming and waking.\n\n"
        f"Original question: {prompt}\n\n"
        f"Analytical conclusion:\n{analytical_content[:1500]}\n\n"
        f"Dream-state free associations:\n{combined_dreams}\n\n"
        f"Your job: 90% of the dream output is noise. Find the 10% that contains "
        f"a genuinely useful insight, reframing, analogy, or creative connection "
        f"that the analytical phase MISSED. Extract only actionable insights.\n\n"
        f"If there's genuinely nothing useful in the dreams, say: "
        f"'NO_DREAM_INSIGHTS' and explain why.\n\n"
        f"Format your response as:\n"
        f"## Dream Insights\n"
        f"[List only the genuinely useful creative insights]\n\n"
        f"## How They Enhance The Analysis\n"
        f"[How these insights improve or reframe the analytical conclusion]"
    )

    filter_result = query_model(
        filter_prompt, filter_model, api_key,
        system_prompt="You are a ruthless insight filter. Extract only what is genuinely novel and useful.",
        temperature=0.2
    )

    has_insights = "NO_DREAM_INSIGHTS" not in filter_result.get("content", "")
    duration = time.monotonic() - t0

    output = {
        "phase": "dreaming",
        "dreams": [{"model": r["model"], "content": r["content"]} for r in dream_results],
        "filtered_insights": filter_result["content"],
        "has_insights": has_insights,
        "duration": round(duration, 3),
    }
    if emit:
        msg = "Dream insights extracted!" if has_insights else "No novel dream insights found"
        emit({"phase": "dreaming", "status": "complete",
              "duration": output["duration"],
              "has_insights": has_insights, "message": f"Phase 3 complete — {msg}"})
    return output


# ---------------------------------------------------------------------------
# PHASE 4: Evolutionary Breeding
# ---------------------------------------------------------------------------
def phase4_evolution(prompt: str, candidates: list, api_key: str,
                     model_ids: list, generations: int = 2,
                     emit=None) -> dict:
    """Evolve responses through selection, crossover, and mutation.

    Args:
        candidates: List of {"label": str, "content": str} — the responses to evolve.
        generations: Number of evolutionary generations to run.
    """
    if emit:
        emit({"phase": "evolution", "status": "started",
              "message": f"Phase 4: Evolution — breeding {len(candidates)} candidates over {generations} generations"})

    t0 = time.monotonic()
    evolution_log = []

    current_pop = list(candidates)

    for gen in range(generations):
        if emit:
            emit({"phase": "evolution", "status": "generation_start",
                  "generation": gen, "population_size": len(current_pop),
                  "message": f"Generation {gen}: {len(current_pop)} candidates"})

        # --- Selection: anonymous voting ---
        if len(current_pop) < 2:
            break

        labels = "ABCDEFGHIJKLMNOP"
        label_map = {}
        response_sections = []
        for i, cand in enumerate(current_pop):
            lbl = labels[i] if i < len(labels) else f"R{i}"
            label_map[lbl] = i
            response_sections.append(f"Response {lbl}:\n{cand['content'][:1500]}")

        vote_prompt = (
            f"Original question: {prompt}\n\n"
            + "\n\n---\n\n".join(response_sections)
            + "\n\nRank ALL responses from best to worst. For each, give a score "
            f"(1-10) and a brief reason. Reply ONLY with valid JSON:\n"
            f'[{{"label": "A", "score": 8, "reason": "..."}}, ...]'
        )

        voter = model_ids[gen % len(model_ids)]
        vote_result = query_model(
            vote_prompt, voter, api_key,
            system_prompt="You are an impartial judge. Score responses on accuracy, completeness, and insight. Reply ONLY with JSON.",
            temperature=0.2
        )

        # Parse scores
        scores = {}
        try:
            raw = vote_result["content"].strip()
            if raw.startswith("```"):
                raw = raw.split("\n", 1)[-1]
                if raw.endswith("```"):
                    raw = raw[:-3]
                raw = raw.strip()
            parsed = json.loads(raw)
            if isinstance(parsed, list):
                for entry in parsed:
                    lbl = entry.get("label", "")
                    idx = label_map.get(lbl)
                    if idx is not None:
                        scores[idx] = {
                            "score": int(entry.get("score", 0)),
                            "reason": entry.get("reason", ""),
                        }
        except (json.JSONDecodeError, ValueError, TypeError):
            _log(f"Gen {gen}: vote parse failed, keeping all candidates")
            for i in range(len(current_pop)):
                scores[i] = {"score": 5, "reason": "vote parse failed"}

        # Sort by score, keep top candidates
        ranked = sorted(scores.items(), key=lambda x: x[1]["score"], reverse=True)
        survivors = []
        for idx, score_info in ranked[:max(2, len(current_pop) // 2 + 1)]:
            if idx < len(current_pop):
                current_pop[idx]["score"] = score_info["score"]
                current_pop[idx]["reason"] = score_info["reason"]
                survivors.append(current_pop[idx])

        gen_entry = {
            "generation": gen,
            "scores": {current_pop[idx]["label"]: info for idx, info in ranked if idx < len(current_pop)},
            "survivors": [s["label"] for s in survivors],
        }

        # --- Crossover: breed top 2 ---
        if len(survivors) >= 2:
            crossover_model = model_ids[(gen + 1) % len(model_ids)]
            crossover_prompt = (
                f"You are performing GENETIC CROSSOVER on two excellent answers.\n\n"
                f"Original question: {prompt}\n\n"
                f"PARENT A (score: {survivors[0].get('score', '?')}):\n"
                f"{survivors[0]['content'][:1500]}\n"
                f"Strengths: {survivors[0].get('reason', 'high quality')}\n\n"
                f"PARENT B (score: {survivors[1].get('score', '?')}):\n"
                f"{survivors[1]['content'][:1500]}\n"
                f"Strengths: {survivors[1].get('reason', 'high quality')}\n\n"
                f"Create a CHILD answer that inherits the best traits of both parents. "
                f"Take the strongest elements from each and combine them into "
                f"something better than either parent alone. The child should be "
                f"a complete, standalone answer."
            )
            child_result = query_model(
                crossover_prompt, crossover_model, api_key,
                system_prompt="You are a genetic algorithm crossover operator for text. Combine the best of both parents.",
                temperature=0.5
            )
            child = {
                "label": f"Child-G{gen}",
                "content": child_result["content"],
                "origin": "crossover",
                "parents": [survivors[0]["label"], survivors[1]["label"]],
            }
            survivors.append(child)
            gen_entry["child"] = child["label"]

        # --- Mutation: targeted improvement ---
        mutator_model = model_ids[(gen + 2) % len(model_ids)]
        best = survivors[0]
        mutation_prompt = (
            f"You are performing TARGETED MUTATION on a near-perfect answer.\n\n"
            f"Original question: {prompt}\n\n"
            f"Current best answer:\n{best['content'][:1500]}\n\n"
            f"Make exactly 3 small, targeted improvements:\n"
            f"1. Find one factual weakness or blind spot and fix it\n"
            f"2. Find one place where clarity improves by adding or removing content\n"
            f"3. Add one surprising insight nobody else mentioned\n\n"
            f"Produce the improved answer in full. Don't explain your changes — "
            f"just output the mutated answer."
        )
        mutant_result = query_model(
            mutation_prompt, mutator_model, api_key,
            system_prompt="You are a mutation operator. Make small but impactful improvements.",
            temperature=0.6
        )
        mutant = {
            "label": f"Mutant-G{gen}",
            "content": mutant_result["content"],
            "origin": "mutation",
            "parent": best["label"],
        }
        survivors.append(mutant)
        gen_entry["mutant"] = mutant["label"]

        evolution_log.append(gen_entry)
        current_pop = survivors

        if emit:
            emit({"phase": "evolution", "status": "generation_done",
                  "generation": gen, "survivors": len(survivors),
                  "message": f"Generation {gen} complete: {len(survivors)} candidates"})

    # Final selection
    if len(current_pop) > 1:
        final_voter = model_ids[0]
        final_labels = "ABCDEFGHIJKLMNOP"
        final_sections = []
        final_map = {}
        for i, cand in enumerate(current_pop):
            lbl = final_labels[i] if i < len(final_labels) else f"R{i}"
            final_map[lbl] = i
            final_sections.append(f"Response {lbl}:\n{cand['content'][:1500]}")

        final_vote_prompt = (
            f"Original question: {prompt}\n\n"
            + "\n\n---\n\n".join(final_sections)
            + "\n\nPick the SINGLE BEST response. Reply with JSON: "
            f'{{"winner": "A", "score": 9, "reason": "..."}}'
        )
        final_result = query_model(
            final_vote_prompt, final_voter, api_key,
            system_prompt="Pick the single best response. Reply only with JSON.",
            temperature=0.1
        )
        try:
            raw = final_result["content"].strip()
            if raw.startswith("```"):
                raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
            parsed = json.loads(raw)
            winner_idx = final_map.get(parsed.get("winner", "A"), 0)
        except (json.JSONDecodeError, ValueError, TypeError):
            winner_idx = 0
    else:
        winner_idx = 0

    winner = current_pop[winner_idx]
    duration = time.monotonic() - t0

    output = {
        "phase": "evolution",
        "winner": winner,
        "final_population": [{"label": c["label"], "origin": c.get("origin", "original")}
                             for c in current_pop],
        "evolution_log": evolution_log,
        "generations": generations,
        "duration": round(duration, 3),
    }
    if emit:
        emit({"phase": "evolution", "status": "complete",
              "duration": output["duration"],
              "winner": winner["label"],
              "message": f"Phase 4 complete — winner: {winner['label']}"})
    return output


# ---------------------------------------------------------------------------
# PHASE 5: Immune Maturation
# ---------------------------------------------------------------------------
def phase5_immune(prompt: str, winning_content: str, api_key: str,
                  model_ids: list, emit=None) -> dict:
    """Micro-polish the winning response and extract a memory pattern."""
    if emit:
        emit({"phase": "immune", "status": "started",
              "message": "Phase 5: Immune Maturation — micro-polishing winner"})

    t0 = time.monotonic()

    # Somatic hypermutation — micro-polish
    polish_model = model_ids[0]
    polish_prompt = (
        f"This is an excellent answer that has been refined through multiple rounds. "
        f"It scored very highly.\n\n"
        f"Original question: {prompt}\n\n"
        f"Answer:\n{winning_content}\n\n"
        f"Make exactly 3 MICRO-IMPROVEMENTS. Do not rewrite the answer. "
        f"Think of this as copy-editing a near-finished manuscript:\n"
        f"1. Tighten one sentence that's too wordy\n"
        f"2. Sharpen one example or add one concrete detail\n"
        f"3. Strengthen one transition or logical connection\n\n"
        f"Output the final polished answer in full."
    )
    polished = query_model(
        polish_prompt, polish_model, api_key,
        system_prompt="You are a world-class editor. Make minimal but impactful improvements.",
        temperature=0.2
    )

    # Memory cell extraction
    memory_model = model_ids[1] if len(model_ids) > 1 else model_ids[0]
    memory_prompt = (
        f"Extract a reusable PATTERN from this successful answer for future reference.\n\n"
        f"Question: {prompt}\n\n"
        f"Winning answer:\n{polished['content'][:1500]}\n\n"
        f"Reply with JSON only:\n"
        f'{{\n'
        f'  "prompt_type": "category of this question (e.g. technology_comparison, creative_writing, analysis)",\n'
        f'  "winning_structure": "describe the structure that worked well",\n'
        f'  "key_insight": "the most valuable insight in the answer",\n'
        f'  "effective_techniques": ["list", "of", "techniques", "that", "worked"]\n'
        f'}}'
    )
    memory_result = query_model(
        memory_prompt, memory_model, api_key,
        system_prompt="Extract a reusable pattern. Reply only with JSON.",
        temperature=0.1
    )

    memory_cell = None
    try:
        raw = memory_result["content"].strip()
        if raw.startswith("```"):
            raw = raw.split("\n", 1)[-1].rsplit("```", 1)[0].strip()
        memory_cell = json.loads(raw)
    except (json.JSONDecodeError, ValueError, TypeError):
        _log("Memory cell extraction failed — skipping")
        memory_cell = {"prompt_type": "unknown", "key_insight": "extraction failed"}

    duration = time.monotonic() - t0
    output = {
        "phase": "immune",
        "polished_content": polished["content"],
        "memory_cell": memory_cell,
        "duration": round(duration, 3),
    }
    if emit:
        emit({"phase": "immune", "status": "complete",
              "duration": output["duration"],
              "message": "Phase 5 complete — answer polished, memory cell stored"})
    return output
