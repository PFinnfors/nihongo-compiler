# Two-Stage Validation Architecture

## Motivation

The current single-stage LLM validation has two fundamental problems:

1. **Accuracy**: Qwen3:14b makes grammatical errors that a language validator must never make. Example: accepting `いぬがあります` (using `ある` for an animate noun) while correctly rejecting `inu ga arimasu` in romaji. This reveals surface pattern matching, not grammatical understanding.

2. **Latency**: Even after optimizing away Ollama overhead and reducing token verbosity, a ~300-token LLM response takes ~3-4 seconds. The user's core need — instant pass/fail feedback — is buried inside a slow, monolithic response.

**Root cause**: We're asking a general-purpose LLM to do two very different jobs — structural grammar validation (rule-based, deterministic) and educational explanation (associative, contextual). It's mediocre at both because it's optimized for neither.

### Why the LLM fails differently across scripts

The LLM has two overlapping representations of Japanese, and they have different strengths:

| Script | LLM strength | LLM weakness |
|---|---|---|
| **Romaji** | Strong rule application — learned from English-language teaching materials, textbooks, grammar forums that explicitly state rules in romanized form | Less exposure to natural usage patterns |
| **Hiragana** | Recognizes common patterns from native Japanese text | Over-accepts statistically frequent patterns (e.g. `があります`) even when semantically wrong; loses disambiguation cues that kanji provides |
| **Kanji** | Semantic disambiguation — `犬` carries stronger animate semantics than `いぬ` | May still miss rules in complex sentences |
| **Mixed (natural)** | Best overall — closest to training data distribution | Still not deterministic |

The romaji/hiragana split on いる/ある is not a fluke — it reflects a structural asymmetry in how the model encodes Japanese knowledge. Its **rule-based understanding** (from teaching materials) lives primarily in the English/romaji token space, while its **pattern-based understanding** (from native text) lives in the Japanese script token space. These representations are not perfectly aligned.

This asymmetry informs the architecture: Stage 1 (GiNZA) provides deterministic grammar validation regardless of script, and Stage 2 (LLM) receives both the original input AND a romaji transliteration to activate the model's stronger rule-based reasoning when processing Japanese script.

**Solution**: Split validation into two stages, each using the right tool for the job.

---

## Architecture Overview

```
User Input ("いぬがあります" or "inu ga arimasu")
         │
         │  original_input preserved for Stage 2
         │
         ├─────────────────────────────────────────────┐
         │                                             │
         ▼                                             │
   ┌─────────────┐                                     │
   │  Normalize   │  If romaji → convert to hiragana   │
   │  for GiNZA   │  If Japanese → pass through        │
   │              │  Also generate romaji reading       │
   │              │  via GiNZA for ALL inputs           │
   └─────┬───────┘                                     │
         │  japanese_text: "いぬがあります"               │
         │  romaji_reading: "inu ga arimasu"            │
         ▼                                             │
   ┌─────────────┐                                     │
   │  Stage 1     │  GiNZA (spaCy Japanese pipeline)   │
   │  Structural  │  Morphological analysis + dep parse │
   │  Analysis    │  + custom validation rules          │
   │              │  ~50-200ms on CPU                   │
   └─────┬───────┘                                     │
         │  StructuralResult {                          │
         │    passed: false,                            │
         │    issues: [...],                            │
         │    morphemes: [...],                         │
         │    romaji_reading: "inu ga arimasu"          │
         │  }                                          │
         │                                             │
         ├──────────────────────────────────┐          │
         │                                  │          │
         ▼                                  ▼          │
   ┌─────────────┐                   ┌─────────────┐   │
   │  Response    │  Immediate        │  Stage 2     │◄─┘
   │  Phase 1     │  pass/fail        │  LLM         │  Receives:
   │  (instant)   │  to frontend      │  Explainer   │  - original input
   │              │                   │  Qwen3:14b   │  - romaji reading
   └──────────────┘                   │              │  - Stage 1 analysis
                                      └─────┬───────┘
                                            │  ~1-2s (fewer tokens needed)
                                            ▼
                                      ┌─────────────┐
                                      │  Response    │  Detailed feedback
                                      │  Phase 2     │  to frontend
                                      │  (streamed)  │
                                      └──────────────┘
```

**Key properties:**
- Pass/fail arrives in <300ms (Stage 1 only)
- LLM never decides grammar correctness — it explains what Stage 1 found
- LLM is grounded in deterministic analysis, dramatically reducing hallucination
- LLM generates fewer tokens (explanation only, not discovery + explanation)
- LLM always receives a romaji reading alongside the original input, activating its stronger rule-based reasoning regardless of input script
- GiNZA is the unified Stage 1 for all input types — romaji is converted to hiragana for analysis, Japanese script passes through directly

---

## Stage 1: GiNZA Structural Analyzer

### Why GiNZA, not KWJA

KWJA (Kyoto University) was the initial candidate due to its predicate-argument structure (PAS) analysis. However, research revealed practical issues:

| | GiNZA | KWJA |
|---|---|---|
| **Latency** | ~50-200ms (CPU) | ~500-2000ms (GPU) |
| **Architecture** | spaCy pipeline, in-process | 4 separate neural models via subprocess |
| **VRAM** | ~0 (CPU) or ~500MB (GPU) | 3-5GB (base), 1-2GB (tiny) |
| **Concurrency** | Thread-safe via spaCy | Subprocess with Lock, serialized |
| **Install** | `pip install ginza ja-ginza` | `pip install kwja` + torch + 4 model downloads |
| **Analysis depth** | Morphology + dependency + NER | All of GiNZA's + PAS + coreference + typo correction |

GiNZA provides morphological analysis and dependency parsing, which covers the grammar validation needs. KWJA's PAS analysis is powerful but the latency and infrastructure cost don't justify it for Stage 1's "instant feedback" goal.

**KWJA remains a candidate** for a future Stage 1.5 (deeper analysis for ambiguous cases) if needed.

### What GiNZA catches

GiNZA's spaCy pipeline provides:

**Morphological analysis** (per token):
- Surface form, lemma (dictionary form), reading
- Part of speech (POS) and fine-grained POS tags
- Conjugation type and form
- Whether the word exists in the dictionary

**Dependency parsing** (per phrase):
- Head-dependent relationships
- Phrase boundaries (bunsetsu)
- Structural tree of the sentence

From this raw analysis, custom validation rules can deterministically check:

| Rule | What it catches | How |
|---|---|---|
| `animate-existence` | ある vs いる | Check if noun before ある/いる is animate (lookup table) |
| `particle-verb-agreement` | Wrong particle for verb | Dependency parse shows which particle attaches to which verb |
| `verb-conjugation` | Malformed verb forms | Conjugation type/form fields from morphological analysis |
| `unknown-word` | Made-up or misspelled words | Token not in dictionary (OOV detection) |
| `double-particle` | Repeated particles (が...が) | Count particles per clause |
| `sentence-structure` | Missing verb, fragment | Dependency tree completeness check |
| `copula-agreement` | です/だ mixing formality | POS analysis of copula + surrounding politeness markers |

### Input normalization and romaji strategy

GiNZA expects Japanese script. The normalization layer handles two concerns:

**1. Converting romaji to hiragana for GiNZA** (when input is ASCII):

```python
import romkan

def to_japanese(text: str) -> str:
    """Convert romaji to hiragana if input is ASCII."""
    if text.isascii():
        return romkan.to_hiragana(text.strip())
    return text
```

The `romkan` conversion is naive (phonetic only — no katakana or kanji awareness), but this is fine for Stage 1's purposes. GiNZA handles all-hiragana input the same way it handles children's Japanese text: it segments, tags POS, and parses dependencies. The structural grammar analysis doesn't require kanji disambiguation.

**2. Generating a romaji reading for Stage 2** (for ALL inputs):

GiNZA's morphological analysis provides readings for every token. These readings can be converted to romaji and passed to the LLM alongside the original input. This is critical because it activates the LLM's stronger rule-based reasoning (learned from English-language teaching materials) even when the original input is in Japanese script.

```python
def get_romaji_reading(doc) -> str:
    """Extract romaji reading from GiNZA analysis."""
    readings = []
    for token in doc:
        if token.reading_:          # GiNZA provides katakana readings
            readings.append(romkan.to_roma(token.reading_))
        else:
            readings.append(token.text)
    return " ".join(readings)
```

This means the LLM always sees something like:
```
Student wrote: いぬがあります (inu ga arimasu)
```

...regardless of whether the student typed in hiragana, kanji, or romaji. The dual representation helps the LLM cross-reference its pattern-based and rule-based knowledge.

### Custom validation rules

Rules are Python functions that take GiNZA's analysis output and return issues:

```python
# Example: animate-existence rule
ANIMATE_NOUNS = {"いぬ", "ねこ", "ひと", "こども", "とり", ...}  # expandable

def check_animate_existence(doc) -> list[Issue]:
    issues = []
    for token in doc:
        if token.lemma_ == "ある" and token.pos_ == "VERB":
            # Walk dependency tree to find the subject
            for child in token.children:
                if child.dep_ == "nsubj" and child.lemma_ in ANIMATE_NOUNS:
                    issues.append(Issue(
                        type="grammar",
                        rule="animate-existence",
                        message=f"Use いる instead of ある for '{child.text}' (animate)",
                        suggestion=token.text.replace("あ", "い"),  # ある→いる
                    ))
    return issues
```

Rules are modular and can be added incrementally. Start with the highest-impact rules (animate-existence, unknown-word, verb-conjugation), expand over time.

---

## Stage 2: LLM Explainer (Qwen3:14b)

### Role change

The LLM's role fundamentally changes from **validator** to **explainer**:

| Before (current) | After (Stage 2) |
|---|---|
| "Is this correct Japanese?" | "Stage 1 found these issues. Explain them." |
| Must discover AND explain errors | Only explains pre-identified errors |
| Prone to hallucinating grammar rules | Grounded in deterministic analysis |
| Generates 300-500 tokens | Target: 50-150 tokens |
| 3-5 second response | Target: 1-2 second response |

### Prompt redesign

The Stage 2 prompt receives three inputs: the original text, a romaji transliteration (generated by GiNZA), and Stage 1's structural analysis. The romaji reading is always included — this is the key mechanism that activates the LLM's rule-based reasoning for Japanese script inputs.

```yaml
# In prompts.yaml

explain_prompt: |
  <role>
  You are a Japanese language tutor. You explain grammar feedback
  to a student learning Japanese. You receive pre-validated structural
  analysis and provide clear, educational explanations.
  </role>

  <language>
  Write ALL explanations in English.
  Use Japanese ONLY when quoting examples or alternatives.
  </language>

  <student_input>
  Text: $original_input
  Reading: $romaji_reading
  </student_input>

  <structural_analysis>
  $analysis
  </structural_analysis>

  <output_format>
  Return compact JSON:
  {"notes":["string"],"suggestion":"string"}

  Rules:
  - 1-2 notes, each under 20 words. Explain WHY the issue matters.
  - suggestion: a corrected version of the input in Japanese, or
    encouragement if the input was correct.
  - The structural analysis is authoritative for grammar correctness.
    Do NOT contradict it. Focus on explaining the issues it found.
  </output_format>
```

The `<student_input>` block always includes both representations:
- **Text**: the original input exactly as the student typed it (hiragana, kanji, romaji, or mixed)
- **Reading**: romaji transliteration from GiNZA's morphological analysis

This dual representation exploits the LLM's asymmetric strengths: the romaji activates rule-based knowledge (from teaching materials), while the original text preserves the student's actual writing for accurate suggestions.

When a program is loaded, the prompt also includes the exercise context (objective, vocabulary, required constructs) so the LLM can assess whether the input meets the exercise goals — something only the LLM can do.

### What the LLM still handles

Even with Stage 1 handling grammar, the LLM is essential for:

1. **Meaning validation**: Does the sentence convey the intended objective? (exercise mode)
2. **Naturalness**: Is the sentence grammatically correct but unnatural? (e.g., overly literal)
3. **Construct validation**: Does the input use the required constructs? (exercise mode)
4. **Educational explanation**: Why is this wrong? What's the pattern? When would you use this form?
5. **Translation**: Providing English translations of the input
6. **Alternative suggestions**: "You could also say..."

### Expected token reduction

With the LLM only explaining (not discovering) errors, and with a tighter schema:

| Scenario | Current tokens | Expected tokens |
|---|---|---|
| Correct input (free mode) | 300-400 | 30-50 |
| Correct input (program mode) | 300-400 | 50-80 |
| 1-2 errors | 400-500 | 60-100 |
| Nonsense input | 300-400 | 40-60 |

At ~88 tok/s, 60-100 tokens = **0.7-1.1 seconds** for Stage 2.

---

## API Design

### Progressive response

The validate endpoint returns results in two phases. Two implementation options:

**Option A: Server-Sent Events (SSE)**

Single endpoint, two events:

```
POST /api/validate
Content-Type: application/json
{"input": "いぬがあります", "program_id": null}

Response: text/event-stream

event: structural
data: {"passed": false, "errors": [{"type": "grammar", "rule": "animate-existence", "message": "Use いる instead of ある for animate nouns", "suggestion": "いぬがいます"}]}

event: explanation
data: {"notes": ["ある is for inanimate objects (books, tables). Use いる for living things."], "suggestion": "いぬがいます。"}

event: done
data: {}
```

**Option B: Two endpoints**

```
POST /api/validate/structural   →  Stage 1 only (~200ms)
POST /api/validate/explain      →  Stage 1 + Stage 2 (~1-2s)
```

**Recommendation**: Option A (SSE). Single request, progressive enhancement. The frontend fires one request and updates the UI as events arrive. No coordination logic needed.

### Response schema

```typescript
// Stage 1 event
interface StructuralResult {
  passed: boolean;
  errors: Array<{
    type: "grammar" | "meaning" | "construct";
    rule: string;       // machine-readable rule ID
    message: string;    // human-readable, from rule definitions
    suggestion: string; // corrected form
  }>;
}

// Stage 2 event
interface ExplanationResult {
  notes: string[];      // educational explanation from LLM
  suggestion: string;   // corrected/alternative sentence
}
```

### Frontend behavior

```
t=0ms     User hits Execute
t=200ms   Stage 1 arrives → show pass/fail indicator + error list
t=200ms   (loading spinner for explanation)
t=1500ms  Stage 2 arrives → show educational notes + suggestion
```

The UI shows the pass/fail result almost instantly. The explanation fills in naturally — the user reads the error messages while the LLM response streams in.

---

## Infrastructure

### Docker setup

```yaml
services:
  ollama:
    # ... (unchanged)

  api:
    build: .
    volumes:
      - ./api:/app/api
      - ./programs:/app/programs
    environment:
      - OLLAMA_BASE_URL=http://ollama:11434
      - MODEL_NAME=qwen3:14b
      - PYTHONUNBUFFERED=1
    depends_on:
      ollama:
        condition: service_healthy
```

GiNZA and romkan run inside the API container. No GPU needed — GiNZA's
ja-ginza model runs on CPU at ~50-200ms per sentence, well within the
latency budget.

### Dockerfile changes

```dockerfile
FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY api/ api/
COPY programs/ programs/
COPY .env .

CMD ["python", "-m", "api.app"]
```

### New dependencies

```
# requirements.txt (additions)
ginza>=5.0
ja-ginza>=5.0
romkan>=0.2
```

`ginza` + `ja-ginza` installs spaCy + the Japanese model (~200MB download).
No torch/transformers dependency — GiNZA uses spaCy's efficient Cython runtime.

### VRAM budget

| Component | VRAM |
|---|---|
| Qwen3:14b (Q4_K_M) | ~9.5 GB |
| GiNZA (CPU) | 0 |
| **Total** | ~9.5 GB |

Identical to current setup. All VRAM headroom remains available.

---

## Project structure changes

```
api/
├── services/
│   ├── compiler.py         → renamed to llm_explainer.py (Stage 2)
│   ├── analyzer.py         → NEW: GiNZA wrapper + validation rules (Stage 1)
│   ├── rules/              → NEW: modular grammar rule definitions
│   │   ├── __init__.py
│   │   ├── animate_existence.py
│   │   ├── verb_conjugation.py
│   │   ├── particle_usage.py
│   │   ├── unknown_word.py
│   │   └── sentence_structure.py
│   ├── romaji.py           → NEW: romaji detection + conversion
│   └── program_loader.py   (unchanged)
├── routes/
│   ├── validate.py         → updated: SSE endpoint, two-phase response
│   └── programs.py         (unchanged)
├── models/
│   └── schemas.py          → updated: StructuralResult, ExplanationResult
└── prompts.yaml            → updated: explain_prompt replaces current prompts
```

---

## Validation rules: starter set

Priority order based on common learner errors:

| # | Rule | Impact | Complexity |
|---|---|---|---|
| 1 | `unknown-word` | Catches typos and invented words | Low — OOV check |
| 2 | `animate-existence` | ある vs いる | Low — animate noun lookup |
| 3 | `verb-conjugation` | Wrong verb forms | Medium — conjugation table |
| 4 | `particle-usage` | Wrong particles (は/が/を/に/で) | Medium — dependency context |
| 5 | `double-particle` | Repeated particles in clause | Low — counting |
| 6 | `sentence-completeness` | Missing verb or dangling particles | Medium — dep tree analysis |
| 7 | `formality-mixing` | です/だ or ます/る mixing | Medium — copula + verb check |

Start with rules 1-3 for immediate impact. These three alone would have caught the いる/ある bug and most common learner mistakes. Expand incrementally.

---

## Migration path

### Phase 1: Add Stage 1 alongside current pipeline
- Add GiNZA + romkan to the API container
- Build the analyzer service and first 3 rules
- New `/api/validate/structural` endpoint for testing Stage 1 in isolation
- Current `/api/validate` continues working unchanged
- **Goal**: validate that Stage 1 catches real errors accurately

### Phase 2: Wire up two-stage pipeline
- Update `/api/validate` to SSE progressive response
- Build the `explain_prompt` for Stage 2
- Stage 1 result feeds into Stage 2 LLM prompt
- Frontend updated to handle progressive results
- **Goal**: end-to-end two-stage flow working

### Phase 3: Expand rules + tune
- Add rules 4-7
- Tune LLM explain prompt based on real usage
- Evaluate whether Qwen3:14b can be replaced by 8b for Stage 2
- Consider adding KWJA as optional deep analysis for ambiguous cases
- **Goal**: comprehensive grammar coverage, minimal LLM hallucination

---

## Risks and mitigations

| Risk | Impact | Mitigation |
|---|---|---|
| GiNZA misparses learner errors (garbage input) | False negatives (passes bad input) | Stage 2 LLM serves as safety net; it still sees the raw input |
| Rule set has gaps (uncommon grammar patterns) | Some errors slip through Stage 1 | LLM still does its own assessment in Stage 2; rules expand over time |
| Romaji conversion errors (ambiguous romanization) | Wrong hiragana fed to GiNZA | Show the converted hiragana in the UI so user can verify |
| GiNZA model download bloats Docker image | Slower builds | Pin ja-ginza version, use Docker layer caching |
| VRAM contention if GiNZA moved to GPU later | OOM during LLM inference | Keep GiNZA on CPU — latency is already acceptable |

---

## Expected performance after migration

| Metric | Current | After |
|---|---|---|
| Time to pass/fail | 3-5s | **~200ms** |
| Time to full explanation | 3-5s | **~1.5-2s** |
| Grammar accuracy (いる/ある etc.) | Unreliable | **Deterministic** |
| LLM hallucination rate | Moderate | **Significantly reduced** (grounded) |
| Eval tokens per request | 300-500 | **50-100** |
| VRAM usage | 9.5 GB | **9.5 GB** (unchanged) |
