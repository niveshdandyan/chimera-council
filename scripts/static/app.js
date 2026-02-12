(function () {
    'use strict';

    // --- State ---
    var state = {
        mode: 'full',
        running: false,
        phaseData: {},
    };

    // --- DOM refs ---
    var dom = {};
    function cacheDom() {
        dom.promptInput = document.getElementById('prompt-input');
        dom.runBtn = document.getElementById('run-btn');
        dom.modePills = document.querySelectorAll('.mode-pill');
        dom.phasesContainer = document.getElementById('phases-container');
        dom.finalAnswer = document.getElementById('final-answer');
        dom.finalContent = document.getElementById('final-content');
        dom.finalMeta = document.getElementById('final-meta');
        dom.brainGrid = document.getElementById('brain-grid');
        dom.hemispheres = document.getElementById('hemispheres');
        dom.reconciliationArea = document.getElementById('reconciliation-area');
        dom.dreamContent = document.getElementById('dream-content');
        dom.evolutionTree = document.getElementById('evolution-tree');
        dom.immuneContent = document.getElementById('immune-content');
    }

    // --- Phase config ---
    var PHASE_MAP = {
        cortical: 1, split_brain: 2, dreaming: 3, evolution: 4, immune: 5
    };

    var MODE_PHASES = {
        quick: ['cortical'],
        think: ['cortical', 'split_brain'],
        dream: ['cortical', 'dreaming'],
        evolve: ['cortical', 'split_brain', 'evolution'],
        full: ['cortical', 'split_brain', 'dreaming', 'evolution', 'immune'],
    };

    // --- Init ---
    document.addEventListener('DOMContentLoaded', function () {
        cacheDom();
        wireEvents();
        updatePhaseVisibility();
    });

    function wireEvents() {
        dom.runBtn.addEventListener('click', runChimera);

        dom.modePills.forEach(function (pill) {
            pill.addEventListener('click', function () {
                dom.modePills.forEach(function (p) { p.classList.remove('active'); });
                pill.classList.add('active');
                state.mode = pill.dataset.mode;
                updatePhaseVisibility();
            });
        });

        // Toggle phase body expand on header click
        document.querySelectorAll('.phase-header').forEach(function (header) {
            header.addEventListener('click', function () {
                header.parentElement.classList.toggle('expanded');
            });
        });

        // Ctrl+Enter shortcut
        document.addEventListener('keydown', function (e) {
            if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
                e.preventDefault();
                runChimera();
            }
        });
    }

    function updatePhaseVisibility() {
        var activePhases = MODE_PHASES[state.mode] || MODE_PHASES.full;
        var allPhases = ['cortical', 'split_brain', 'dreaming', 'evolution', 'immune'];

        allPhases.forEach(function (phase) {
            var card = document.getElementById('phase-' + phase);
            if (!card) return;
            if (activePhases.indexOf(phase) >= 0) {
                card.classList.remove('skipped');
                card.style.display = '';
            } else {
                card.classList.add('skipped');
                card.style.display = 'none';
            }
        });
    }

    // --- Run Pipeline ---
    function runChimera() {
        var prompt = dom.promptInput.value.trim();
        if (!prompt || state.running) return;

        state.running = true;
        dom.runBtn.disabled = true;
        dom.runBtn.textContent = 'Running...';
        dom.finalAnswer.classList.remove('visible');

        // Reset phase states
        resetPhases();

        var body = JSON.stringify({ prompt: prompt, mode: state.mode });

        fetch('/api/chimera/run', {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: body,
        }).then(function (response) {
            var reader = response.body.getReader();
            var decoder = new TextDecoder();
            var buffer = '';

            function read() {
                return reader.read().then(function (result) {
                    if (result.done) {
                        finishRun();
                        return;
                    }

                    buffer += decoder.decode(result.value, { stream: true });
                    var lines = buffer.split('\n');
                    buffer = lines.pop(); // keep incomplete line

                    lines.forEach(function (line) {
                        line = line.trim();
                        if (!line.startsWith('data: ')) return;
                        var payload = line.substring(6);
                        try {
                            var event = JSON.parse(payload);
                            handleEvent(event);
                        } catch (e) {
                            // skip unparseable
                        }
                    });

                    return read();
                });
            }

            return read();
        }).catch(function (err) {
            console.error('Stream error:', err);
            finishRun();
        });
    }

    function finishRun() {
        state.running = false;
        dom.runBtn.disabled = false;
        dom.runBtn.textContent = 'Convene Council';
    }

    function resetPhases() {
        state.phaseData = {};
        dom.brainGrid.innerHTML = '';
        dom.hemispheres.innerHTML = '';
        dom.reconciliationArea.innerHTML = '';
        dom.dreamContent.innerHTML = '';
        dom.evolutionTree.innerHTML = '';
        dom.immuneContent.innerHTML = '';

        document.querySelectorAll('.phase-card').forEach(function (card) {
            card.classList.remove('active', 'complete', 'expanded');
            var status = card.querySelector('.phase-status');
            if (status) { status.textContent = 'Waiting'; status.className = 'phase-status waiting'; }
        });

        ['cortical', 'split_brain', 'dreaming', 'evolution', 'immune'].forEach(function (p) {
            var dur = document.getElementById('dur-' + p);
            if (dur) dur.textContent = '';
        });
    }

    // --- Event Handler ---
    function handleEvent(event) {
        var type = event.type || '';
        var phase = event.phase || '';
        var status = event.status || '';

        if (type === 'done') {
            finishRun();
            return;
        }

        if (type === 'pipeline_start') {
            // Pipeline started
            return;
        }

        if (type === 'final_result') {
            showFinalAnswer(event.result);
            return;
        }

        if (type === 'pipeline_complete') {
            return;
        }

        if (type === 'error') {
            showError(event.error);
            return;
        }

        // Phase events
        if (phase && status) {
            handlePhaseEvent(phase, status, event);
        }
    }

    function handlePhaseEvent(phase, status, event) {
        var card = document.getElementById('phase-' + phase);
        var statusEl = card ? card.querySelector('.phase-status') : null;
        var durEl = document.getElementById('dur-' + phase);

        if (status === 'started') {
            if (card) { card.classList.add('active'); card.classList.remove('complete'); }
            if (statusEl) { statusEl.textContent = 'Running...'; statusEl.className = 'phase-status running'; }
        }

        if (status === 'complete') {
            if (card) { card.classList.remove('active'); card.classList.add('complete'); }
            if (statusEl) { statusEl.textContent = 'Complete'; statusEl.className = 'phase-status complete'; }
            if (durEl && event.duration) { durEl.textContent = event.duration.toFixed(1) + 's'; }
        }

        // Phase-specific UI updates
        if (phase === 'cortical' && status === 'model_done') {
            addBrainCard(event);
        }

        if (phase === 'split_brain' && status === 'hemispheres_done') {
            // Will be populated on complete
        }

        if (phase === 'evolution' && status === 'generation_done') {
            addEvolutionGen(event);
        }
    }

    // --- Brain Region Cards ---
    function addBrainCard(event) {
        var card = document.createElement('div');
        card.className = 'brain-card';
        card.innerHTML =
            '<div class="brain-card-header">' +
            '<span>' + escapeHtml(event.emoji || '') + '</span>' +
            '<span>' + escapeHtml(event.role_name || event.model) + '</span>' +
            '<span class="phase-duration">' + (event.duration ? event.duration.toFixed(1) + 's' : '') + '</span>' +
            '</div>' +
            '<div class="brain-card-content">(Click phase header to expand)</div>';
        dom.brainGrid.appendChild(card);

        // Auto-expand the cortical phase
        var corticalCard = document.getElementById('phase-cortical');
        if (corticalCard) corticalCard.classList.add('expanded');
    }

    // --- Evolution Tree ---
    function addEvolutionGen(event) {
        var gen = document.createElement('div');
        gen.className = 'evo-gen';
        gen.innerHTML =
            '<span class="evo-gen-label">Generation ' + event.generation + '</span>: ' +
            event.survivors + ' candidates survived';
        dom.evolutionTree.appendChild(gen);

        var evoCard = document.getElementById('phase-evolution');
        if (evoCard) evoCard.classList.add('expanded');
    }

    // --- Final Answer ---
    function showFinalAnswer(result) {
        if (!result) return;

        dom.finalMeta.innerHTML =
            '<span>Mode: ' + escapeHtml(result.mode || '') + '</span>' +
            '<span>Source: ' + escapeHtml(result.final_source || '') + '</span>' +
            '<span>Time: ' + (result.total_duration ? result.total_duration.toFixed(1) + 's' : '?') + '</span>' +
            '<span>Phases: ' + (result.phases_completed ? result.phases_completed.join(' → ') : '') + '</span>';

        dom.finalContent.innerHTML = renderMarkdown(result.final_answer || '(no answer)');
        dom.finalAnswer.classList.add('visible');

        // Smooth scroll to final answer
        dom.finalAnswer.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }

    function showError(errorMsg) {
        dom.finalContent.innerHTML = '<p style="color: var(--accent-3);">Error: ' + escapeHtml(errorMsg) + '</p>';
        dom.finalAnswer.classList.add('visible');
    }

    // --- Markdown Renderer ---
    function renderMarkdown(text) {
        if (!text) return '';
        var html = escapeHtml(text);

        // Code blocks
        html = html.replace(/```(\w*)\n([\s\S]*?)```/g, function (m, lang, code) {
            return '<pre><code>' + code.trim() + '</code></pre>';
        });

        // Inline code
        html = html.replace(/`([^`]+)`/g, '<code>$1</code>');

        // Headers
        html = html.replace(/^#### (.+)$/gm, '<h4>$1</h4>');
        html = html.replace(/^### (.+)$/gm, '<h3>$1</h3>');
        html = html.replace(/^## (.+)$/gm, '<h2>$1</h2>');
        html = html.replace(/^# (.+)$/gm, '<h1>$1</h1>');

        // Bold and italic
        html = html.replace(/\*\*(.+?)\*\*/g, '<strong>$1</strong>');
        html = html.replace(/\*(.+?)\*/g, '<em>$1</em>');

        // Unordered lists
        html = html.replace(/^[*-] (.+)$/gm, '<li>$1</li>');
        html = html.replace(/(<li>.*<\/li>\n?)+/g, '<ul>$&</ul>');

        // Numbered lists
        html = html.replace(/^\d+\. (.+)$/gm, '<li>$1</li>');

        // Paragraphs
        html = html.replace(/\n\n/g, '</p><p>');
        html = '<p>' + html + '</p>';
        html = html.replace(/<p>\s*<\/p>/g, '');
        html = html.replace(/<p>\s*(<h[1-4]>)/g, '$1');
        html = html.replace(/(<\/h[1-4]>)\s*<\/p>/g, '$1');
        html = html.replace(/<p>\s*(<pre>)/g, '$1');
        html = html.replace(/(<\/pre>)\s*<\/p>/g, '$1');
        html = html.replace(/<p>\s*(<ul>)/g, '$1');
        html = html.replace(/(<\/ul>)\s*<\/p>/g, '$1');

        return html;
    }

    function escapeHtml(str) {
        if (!str) return '';
        return String(str)
            .replace(/&/g, '&amp;')
            .replace(/</g, '&lt;')
            .replace(/>/g, '&gt;')
            .replace(/"/g, '&quot;')
            .replace(/'/g, '&#39;');
    }

})();
