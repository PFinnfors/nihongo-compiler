# Qwen2.5 System Prompting: Community Findings and Technical Analysis

## Table of Contents

1. [Structured vs. Narrative vs. Minimal Prompt Styles](#1-structured-vs-narrative-vs-minimal-prompt-styles)
2. [Persona/Character Assignment vs. Task-Oriented Instructions](#2-personacharacter-assignment-vs-task-oriented-instructions)
3. [Known Quirks, Failure Modes, and What Breaks](#3-known-quirks-failure-modes-and-what-breaks)
4. [Comparisons: Qwen2.5 vs. Claude vs. GPT-4 vs. Llama 3](#4-comparisons-qwen25-vs-claude-vs-gpt-4-vs-llama-3)
5. [Agentic System Prompts: Psychology, Values, and Reasoning Style](#5-agentic-system-prompts-psychology-values-and-reasoning-style)
6. [Community Discussions and Sources](#6-community-discussions-and-sources)
7. [Complex Multi-Part Instructions vs. Simple Ones](#7-complex-multi-part-instructions-vs-simple-ones)
8. [Practical Recommendations](#8-practical-recommendations)

---

## 1. Structured vs. Narrative vs. Minimal Prompt Styles

### What Works Best: Structured Prompts Win

Community testing consistently shows that **structured, categorized prompts outperform narrative or freeform ones** with Qwen2.5. Key findings:

- **Structured categorization boosts precision by approximately 30%** according to community benchmarks. Qwen models were trained on data using structured labels, so they respond more accurately to clearly categorized prompts.
- **XML tags are strongly recommended.** The [awesome-qwen-prompt-insight](https://github.com/XiaomingX/awesome-qwen-prompt-insight) repository explicitly advises: "Use XML tags in your prompts. They help the model better understand what you're asking it to do." Qwen2.5 is documented as performing "excellently at handling XML outputs" among tested LLMs.
- **1-3 sentences is the sweet spot for individual instructions**, cutting token consumption by approximately 60% while maintaining effectiveness. Conciseness paired with structure is ideal.
- **Markdown formatting works well** for organizing sections, headings, and bullet points within system prompts. The model handles markdown delimiters (backticks, headers, bullet lists) as effective structural separators.

### What the Official Team Says

The Qwen2.5 blog post states the model is "more resilient to the diversity of system prompts, enhancing role-play implementation and condition-setting for chatbots." This means it can handle both structured and narrative prompts, but structured prompts extract measurably better performance.

### Recommended Prompt Structure

Based on community consensus, a high-performing system prompt structure looks like:

```
<role>You are [role description]</role>

<constraints>
- Constraint 1
- Constraint 2
</constraints>

<task>
[Specific task description]
</task>

<output_format>
[Expected output format]
</output_format>
```

### Narrative Style Findings

Narrative (paragraph-form) system prompts are not broken, but they produce:
- Less consistent adherence to specific constraints
- More "creative interpretation" of ambiguous instructions
- Higher chance of partial compliance on multi-part instructions

**Source:** [Qwen2.5 Official Blog](https://qwenlm.github.io/blog/qwen2.5/), [awesome-qwen-prompt-insight](https://github.com/XiaomingX/awesome-qwen-prompt-insight), [Qwen Prompting Cheat Sheet](https://1337skills.com/cheatsheets/qwen-prompting/)

---

## 2. Persona/Character Assignment vs. Task-Oriented Instructions

### Persona Assignment

Qwen's official documentation identifies **four key applications** for system prompts, with role-play being primary:

1. **Role Play** -- Assign specific characters. Users can create immersive conversations by specifying desired personas in the system parameter.
2. **Language Style** -- Modify how the assistant communicates (tone, formality, linguistic characteristics).
3. **Task Setting** -- Define specialized purposes for particular domains.
4. **Behavior Setting** -- Control specific response patterns to concrete situations.

### How Persona Prompts Perform

- Qwen2.5 was **explicitly trained for system prompt diversity and role-play resilience**. The team states the model enhances "role-play implementation and condition-setting for chatbots."
- **The two-stage role immersion technique** works well: first a Role-Setting Prompt assigns the persona, then a Role-Feedback Prompt (the model's acknowledgment response) anchors the model in the role.
- For roleplay, community-recommended temperature is **0.7** with **top_p of 0.8** and **repetition_penalty of 1.05**, which balances creativity with coherence.
- System prompts "need to be stable across multiple rounds of dialogue" -- after a role-playing system prompt is set, the AI assistant should not escape its own settings across turns.

### Persona vs. Task: Key Differences

| Aspect | Persona Prompts | Task-Oriented Prompts |
|--------|----------------|----------------------|
| Adherence | Good with 14B+ models; smaller models drift | Strong across all sizes |
| Consistency | May break character on safety-filtered topics | More reliable for structured output |
| Best size | 14B+ recommended | 7B+ works well |
| Common failure | Censorship overrides persona | Ignoring constraints in multi-part tasks |

### Censorship Limitations for Persona/Roleplay

Community testing of Qwen2.5 fine-tunes (e.g., [CultriX/Qwen2.5-14B-UpToDate](https://huggingface.co/CultriX/Qwen2.5-14B-UpToDate/discussions/1)) revealed:
- The base instruct models have **strong built-in safety guardrails** that override persona instructions for NSFW content
- "Politeness" and "political correctness" biases limit creative freedom in certain roleplay scenarios
- Jailbreak attempts consume excessive context tokens and are largely ineffective on the base instruct models
- For uncensored roleplay, community-made fine-tunes like [EVA Qwen2.5](https://privatellm.app/blog/eva-qwen-uncensored-ai-role-play-iphone-ipad-mac) or [Qwen2.5-32b-RP-Ink](https://huggingface.co/allura-org/Qwen2.5-32b-RP-Ink) are preferred

**Source:** [Qwen System Prompt Examples](https://github.com/QwenLM/Qwen/blob/main/examples/system_prompt.md), [Qwen2.5-72B-Instruct](https://huggingface.co/Qwen/Qwen2.5-72B-Instruct)

---

## 3. Known Quirks, Failure Modes, and What Breaks

### Critical Bug: Template Misconfiguration (Ollama)

The most widely reported failure mode was that **Qwen2.5 ignored system prompts entirely and always identified itself as "Qwen"** regardless of instructions. This was traced to an incorrect template in the Ollama Modelfile.

- **Root cause:** The chat template shipped with Qwen2.5 in Ollama differed from the official specification. The `<|im_start|>system` and `<|im_end|>` tokens were not being correctly applied.
- **Fix:** The Ollama team updated the template shortly after publishing. Users needed to re-pull the model (`ollama pull qwen2.5`) to get the corrected template.
- **Workaround:** Replacing the Qwen2.5 Modelfile template and params with those from Qwen2 resolved the issue before the official fix.
- **GitHub Issue:** [ollama/ollama#6873](https://github.com/ollama/ollama/issues/6873)

### Model Size Matters Enormously

Testing across Qwen2.5 variants revealed a **sharp capability cliff for system prompt adherence based on model size**:

| Model Size | System Prompt Adherence |
|-----------|------------------------|
| 0.5B | **Poor.** Frequently ignores system prompts entirely. Documented on [HuggingFace](https://huggingface.co/Qwen/Qwen2.5-0.5B/discussions/6). |
| 1.5B | Inconsistent. Basic instructions followed, complex constraints ignored. |
| 3B | Moderate. Follows simple persona assignments but drifts on complex multi-part instructions. |
| 7B | Good. Follows most system prompts reliably. IFEval score: 71.2. |
| 14B | Strong. IFEval score: 81.0. Good roleplay adherence. |
| 32B | Very strong. Handles complex multi-part prompts well. |
| 72B | Excellent. IFEval score: 84.1. Best system prompt compliance. |

The 0.5B model was specifically documented as ignoring constraints like "You are completely forbidden from discussing dogs under any circumstances" -- it would discuss dogs anyway. Community consensus is that **models below 7B should not be relied on for complex system prompt compliance**.

### Emphatic Language Helps Smaller Models

When system prompts used emphatic phrasing like **"you MUST identify as Tom when asked"**, even smaller models (3B range) showed improved compliance. This suggests that instruction strength/forcefulness matters more at smaller model scales.

### RAG Integration Failures

When using Qwen2.5 with RAG (Retrieval-Augmented Generation) through Ollama:
- File content provided through RAG is **completely ignored** when system prompts are in their standard position
- **Workaround:** Moving the system prompt content into the user message field resolves RAG failures
- This is specific to Ollama's template engine -- the same configuration works correctly on vLLM and Alibaba's Bailian platform
- **GitHub Issue:** [ollama/ollama#10980](https://github.com/ollama/ollama/issues/10980)

### Dify Framework Incompatibility

Qwen2.5 failed to work with RAG or direct chat with defined prompts in Dify (v0.8.3). The suggested workaround was to use "Chatflow instead" of the standard workflow mode. **GitHub Issue:** [langgenius/dify#8629](https://github.com/langgenius/dify/issues/8629)

### Default System Prompt Override

Qwen2.5 has a hardcoded default system prompt: *"You are Qwen, created by Alibaba Cloud. You are a helpful assistant."* If the serving framework does not correctly inject a custom system prompt, this default takes over. This is the root cause of many "it always says it's Qwen" reports.

### Safety Filter Overrides

The safety alignment training can override system prompt instructions. Even with explicit persona instructions, the model will:
- Refuse to generate NSFW content
- Break character to deliver safety disclaimers
- Revert to its default "helpful assistant" behavior when it detects potentially harmful requests

**Sources:** [ollama/ollama#6873](https://github.com/ollama/ollama/issues/6873), [Qwen2.5-0.5B Discussion](https://huggingface.co/Qwen/Qwen2.5-0.5B/discussions/6), [Dify#8629](https://github.com/langgenius/dify/issues/8629), [Hacker News Discussion](https://news.ycombinator.com/item?id=43828875)

---

## 4. Comparisons: Qwen2.5 vs. Claude vs. GPT-4 vs. Llama 3

### IFEval (Instruction Following Evaluation) Scores

IFEval is the primary benchmark for measuring system prompt and instruction adherence. Qwen2.5's scores with comparisons:

| Model | IFEval Score | Notes |
|-------|-------------|-------|
| **Qwen2.5-72B-Instruct** | 84.1 | Up from 77.6 (Qwen2-72B). Outperforms GPT-4o-mini (85.03) on multilingual IFEval (86.98). |
| **Qwen2.5-14B-Instruct** | 81.0 | Competitive with much larger models |
| **Qwen2.5-7B-Instruct** | 71.2 | Up from 54.7 (Qwen2-7B). Outperforms competitors except on IFEval specifically |
| **Qwen2.5-3B-Instruct** | 58.2 | Reasonable for size but limitations are apparent |
| **Llama-3.1-8B-Instruct** | ~73-76 | Slightly better than Qwen2.5-7B on IFEval specifically |
| **GPT-4o-mini** | 85.03 | Strong on English IFEval, beaten by Qwen2.5-72B on multilingual |
| **GPT-4o** | ~86-88 | Generally strongest on instruction following |

Key takeaway: **Qwen2.5-7B-Instruct outperforms Llama-3.1-8B-Instruct on most tasks EXCEPT IFEval**, meaning Llama 3.1 at the 8B scale has slightly better raw instruction-following compliance.

### Community Observations on System Prompt Behavior Across Models

From the [Hacker News discussion](https://news.ycombinator.com/item?id=43828875):
- **"Qwen does decently, DeepSeek doesn't like system prompts"** -- one commenter's summary
- **"For Qwen you really have to play with parameters"** -- suggesting Qwen requires more tuning of temperature/top_p/context settings than GPT-4 or Claude
- Claude and GPT-4 are generally regarded as more robust at following system prompts "out of the box" without parameter tuning
- Qwen2.5 requires more attention to the serving layer (correct chat template, adequate context window settings) to match proprietary model system prompt adherence

### Structural Differences in Prompt Handling

| Feature | Qwen2.5 | Claude | GPT-4 | Llama 3 |
|---------|---------|--------|-------|---------|
| System prompt format | `<\|im_start\|>system` tokens (ChatML) | XML-tagged system block | system role in API | `<\|begin_of_text\|><\|start_header_id\|>system` |
| Default system prompt | "You are Qwen, created by Alibaba Cloud..." | Anthropic's internal prompt | OpenAI's internal prompt | Meta's default |
| Prompt resilience | Good at 14B+, fragile at small sizes | Very strong | Very strong | Good at 8B+ |
| XML tag handling | Excellent | Native strength | Good | Moderate |
| JSON output compliance | Excellent (trained specifically for this) | Good | Very good | Moderate |
| Safety override of system prompt | Frequent | Present but well-integrated | Present but well-integrated | Less aggressive |

### Promptfoo Benchmarking Approach

The [Promptfoo guide](https://www.promptfoo.dev/docs/guides/qwen-benchmark/) for Qwen vs. Llama vs. GPT emphasizes that "generic benchmarks are easily gamed and often not applicable to specific product needs" and recommends constructing custom benchmarks tailored to your use case. Their Chatbot Arena ratings (at time of writing) placed GPT-5 at 1287, Llama-3-70B at 1208, and Qwen-2-72B at 1187.

**Sources:** [Qwen2.5-LLM Blog](https://qwenlm.github.io/blog/qwen2.5-llm/), [Promptfoo Qwen Benchmark Guide](https://www.promptfoo.dev/docs/guides/qwen-benchmark/), [Hacker News](https://news.ycombinator.com/item?id=43828875)

---

## 5. Agentic System Prompts: Psychology, Values, and Reasoning Style

### What "Agentic" Means for Qwen2.5

Agentic system prompts go beyond task instructions to define the model's cognitive style, decision-making framework, and behavioral principles. Qwen2.5 was explicitly designed for agent workflows, with the [Qwen-Agent framework](https://github.com/QwenLM/Qwen-Agent) providing canonical implementations.

### Designing Agentic System Prompts for Qwen2.5

Best practices drawn from community findings and official documentation:

**1. Define Mission, Scope, and Non-Goals**
```
<mission>You are a research analyst specializing in climate science.</mission>
<scope>You may discuss published research, statistical methods, and policy implications.</scope>
<non_goals>You do not make political endorsements or predict specific future events.</non_goals>
```

**2. Enforce Tool-First Behavior**
For agentic workflows, include "confirmation gates for risky actions" and "force the model to produce a structured plan: steps, tools, success checks." Qwen-Agent internally handles tool-calling templates, reducing the complexity of defining these in the system prompt.

**3. Include a Reflection Phase**
Community recommendations include: "Mandate evidence-based outputs, require cross-verification steps, and add a REFLECTION phase after each tool result. If the model is unsure, it should ask clarifying questions or query a tool."

**4. Chain-of-Thought Integration**
Qwen2.5 responds well to explicit reasoning step instructions. While Qwen3 introduced formal `/think` and `/no_think` toggle modes, Qwen2.5 benefits from prompts that say things like "Think through this step by step before answering" or "First analyze the problem, then propose a solution."

### Psychology/Values Definition

Qwen2.5's instruct models are aligned with specific values during RLHF training (over 1 million supervised fine-tuning samples plus multistage reinforcement learning). When defining psychology and values in system prompts:

- **Explicit value statements work:** "You value accuracy over speed" or "When uncertain, you prefer to ask for clarification rather than guess"
- **Behavioral principles are followed at larger model sizes:** "You are cautious and methodical" will produce measurably different output than "You are bold and creative" at 14B+
- **Smaller models (below 7B) struggle to maintain consistent psychological profiles** across multi-turn conversations
- **Safety alignment can conflict with personality:** If you define a character as "brutally honest and unfiltered," the safety training may override this for sensitive topics

### Limitations for Agentic Prompts

- Qwen2.5 does **not** support the formal thinking mode toggle (`/think`/`/no_think`) that Qwen3 introduced
- For ReAct-style (Reason + Act) agentic patterns, Qwen2.5 works but may output stop words in chain-of-thought sections that interfere with tool call parsing. The Qwen team recommends using the Qwen-Agent framework to handle this properly rather than raw prompting
- At the 7B scale and below, agentic prompts that define complex decision trees or multi-step reasoning protocols are frequently simplified or partially ignored

**Sources:** [Qwen-Agent GitHub](https://github.com/QwenLM/Qwen-Agent), [Qwen Function Calling Docs](https://qwen.readthedocs.io/en/latest/framework/function_call.html), [Qwen3 Blog](https://qwenlm.github.io/blog/qwen3/)

---

## 6. Community Discussions and Sources

### GitHub Issues (Most Impactful)

| Issue | Platform | Key Finding |
|-------|----------|-------------|
| [ollama#6873](https://github.com/ollama/ollama/issues/6873) | Ollama | System prompt completely ignored due to template bug. Fixed by re-pulling model. |
| [ollama#10980](https://github.com/ollama/ollama/issues/10980) | Ollama | RAG fails with system prompt in standard position. Workaround: move to user message. |
| [dify#8629](https://github.com/langgenius/dify/issues/8629) | Dify | Qwen2.5 incompatible with standard prompt workflow. Use Chatflow instead. |
| [qwen-code#494](https://github.com/QwenLM/qwen-code/issues/494) | Qwen Code | CLI ignores `.qwen.md` instructions during task execution. |

### HuggingFace Discussions

| Thread | Key Finding |
|--------|-------------|
| [Qwen2.5-0.5B/discussions/6](https://huggingface.co/Qwen/Qwen2.5-0.5B/discussions/6) | 0.5B model ignores system prompts entirely. Model size is the bottleneck. |
| [Qwen2.5-14B-UpToDate/discussions/1](https://huggingface.co/CultriX/Qwen2.5-14B-UpToDate/discussions/1) | Good roleplay results but censorship/refusal issues break persona. |
| [Qwen2.5-7B-Instruct/discussions/14](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/discussions/14) | JSON output requires guided decoding in addition to system prompt instructions. |

### Hacker News

- [Thread on Qwen system prompt performance](https://news.ycombinator.com/item?id=43828875): Mixed opinions. One user claims "all Qwen models perform poorly with system prompts," another counters that "Qwen does decently" but "you really have to play with parameters." Context window (`num_ctx`) misconfiguration in Ollama identified as a common root cause.

### Blog Posts and Guides

- [Prompt Engineering for Small LLMs](https://maliknaik.medium.com/prompt-engineering-for-small-llms-llama-3b-qwen-4b-and-phi-3-mini-de711d38a002) (Medium) -- Covers Qwen 4B prompt engineering specifically, finding that smaller models need more explicit and forceful instructions.
- [Qwen Prompting Cheat Sheet](https://1337skills.com/cheatsheets/qwen-prompting/) -- Practical guide emphasizing clear intent, structured breakdown, rich context, and iterative refinement.
- [awesome-qwen-prompt-insight](https://github.com/XiaomingX/awesome-qwen-prompt-insight) -- Community-curated repository of Qwen prompt engineering techniques.
- [Frustrations with Qwen Coder 2.5](https://yomotherboard.com/question/frustrations-with-qwen-coder-2-5-whats-going-wrong/) -- Documents common frustrations with the coding variant.

### Official Qwen Documentation

- [System Prompt Examples](https://github.com/QwenLM/Qwen/blob/main/examples/system_prompt.md) -- Canonical guide on role play, language style, task setting, and behavior setting.
- [Qwen2.5-LLM Blog](https://qwenlm.github.io/blog/qwen2.5-llm/) -- Official blog with IFEval scores and system prompt resilience claims.
- [Qwen2.5 Technical Report](https://arxiv.org/abs/2412.15115) -- Full technical details on training and evaluation.
- [Qwen Readthedocs](https://qwen.readthedocs.io/) -- Official documentation including chat template, key concepts, and quickstart.

---

## 7. Complex Multi-Part Instructions vs. Simple Ones

### Simple Instructions: High Compliance

For single-objective system prompts ("You are a helpful coding assistant. Always respond in Python."), Qwen2.5 at 7B+ shows strong compliance. These are the easiest for the model to follow and show the least degradation across model sizes.

### Complex Multi-Part Instructions: Where Problems Emerge

When system prompts contain multiple constraints, conditional logic, or layered requirements, several patterns emerge:

**Constraint Prioritization:** Qwen2.5 tends to prioritize the **first and last** constraints in a list while potentially dropping middle ones. Community advice is to place the most critical constraints at the beginning and repeat key constraints at the end.

**Conditional Logic:** Instructions like "If the user asks about X, do Y; if they ask about Z, do W" are handled well at 14B+ but become unreliable at 7B and below. The model may apply the wrong branch or blend behaviors.

**Format + Content + Style Triple Constraints:** Asking the model to simultaneously control output format (JSON), content restrictions (only discuss certain topics), and communication style (formal academic tone) works well at 32B+ but shows degradation at smaller sizes where one constraint (usually format) dominates and others are partially ignored.

**Structured Output Reliability:** Qwen2.5 was specifically trained for JSON output and handles this well. For 100% reliable JSON, the community recommends combining the system prompt instruction with **guided decoding** (constrained generation) rather than relying on the system prompt alone. The `outlines` library with Pydantic schemas is a common approach.

### Multi-Turn Instruction Stability

The official documentation states that system prompts should remain "stable across multiple rounds of dialogue" and the model "should not escape its own settings in multiple rounds." In practice:

- At 72B, system prompt adherence remains strong across 10+ turns
- At 7B-14B, there is measurable **instruction drift** after 5-8 turns, especially for persona/character prompts
- At 3B and below, the model may functionally "forget" system prompt constraints within 2-3 turns

### Recommended Approach for Complex Instructions

From the [awesome-qwen-prompt-insight](https://github.com/XiaomingX/awesome-qwen-prompt-insight) repository:

1. **Break complex tasks into sequential steps** that the model can follow systematically
2. **Use XML tags** to clearly delineate different sections of instructions
3. **Include verification loops** -- mechanisms for the model to check its work before proceeding
4. **Place lengthy context before actionable instructions**, using clear XML demarcation for substitutable variables
5. **Prefill responses** with opening brackets or tokens to anchor output format

**Sources:** [Qwen2.5-72B-Instruct](https://huggingface.co/Qwen/Qwen2.5-72B-Instruct), [Qwen2.5-7B-Instruct JSON Discussion](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/discussions/14), [awesome-qwen-prompt-insight](https://github.com/XiaomingX/awesome-qwen-prompt-insight)

---

## 8. Practical Recommendations

### The Essential Checklist

1. **Use 14B+ for any serious system prompt work.** The 7B model is adequate for simple instructions but unreliable for complex multi-part prompts. Below 7B, system prompt compliance is poor.

2. **Verify your chat template is correct.** Many "Qwen ignores my system prompt" reports trace back to incorrect chat template configuration in Ollama, vLLM, or other serving frameworks. The correct format uses `<|im_start|>` and `<|im_end|>` tokens (ChatML format).

3. **Use XML tags for structure.** Wrap distinct sections of your system prompt in XML tags (`<role>`, `<constraints>`, `<task>`, `<output_format>`). This is Qwen2.5's strongest structural signal.

4. **Be explicit and emphatic for critical constraints.** Use capitalization ("you MUST", "NEVER") for instructions that absolutely must be followed. This is especially important at smaller model sizes.

5. **Place the most important constraints first and last.** Middle constraints are most likely to be dropped in complex prompts.

6. **Set context window adequately.** The default `num_ctx` in Ollama (2048 or 4096) may be too small. Set it to at least 8192 for conversations with system prompts, and higher for RAG workflows.

7. **Use recommended generation parameters:**
   - Temperature: 0.7
   - Top_p: 0.8
   - Repetition penalty: 1.05

8. **For guaranteed structured output (JSON), combine system prompt instructions with guided decoding.** Do not rely on the system prompt alone for format compliance in production.

9. **If system prompts fail in Ollama with RAG, move them to the user message position** as a workaround.

10. **For roleplay with content restrictions:** The base instruct models have strong safety filters that will override persona instructions. Use community fine-tunes if you need unrestricted creative output.

### Quick Reference: What Qwen2.5 Does Well vs. Poorly with System Prompts

**Strengths:**
- Structured data understanding and JSON output
- XML tag parsing and structured prompt comprehension
- Multilingual instruction following (86.98 on multilingual IFEval at 72B)
- Role-play persona assignment (at 14B+)
- Long-text generation under system prompt constraints (up to 8K tokens)

**Weaknesses:**
- Small model sizes (below 7B) have poor system prompt adherence
- Safety alignment can break persona/character consistency
- Serving layer template bugs frequently cause false "ignores system prompt" reports
- Slightly weaker than Llama-3.1-8B on raw IFEval at comparable size (7B)
- Requires more parameter tuning than Claude or GPT-4 for optimal system prompt behavior
- Instruction drift in long multi-turn conversations at smaller model sizes

---

## Sources

### Official Documentation
- [Qwen2.5 Blog: A Party of Foundation Models](https://qwenlm.github.io/blog/qwen2.5/)
- [Qwen2.5-LLM: Extending the Boundary of LLMs](https://qwenlm.github.io/blog/qwen2.5-llm/)
- [Qwen2.5 Technical Report (arXiv)](https://arxiv.org/abs/2412.15115)
- [Qwen System Prompt Examples](https://github.com/QwenLM/Qwen/blob/main/examples/system_prompt.md)
- [Qwen ReadTheDocs: Key Concepts](https://qwen.readthedocs.io/en/latest/getting_started/concepts.html)
- [Qwen ReadTheDocs: Quickstart](https://qwen.readthedocs.io/en/latest/getting_started/quickstart.html)
- [Qwen Function Calling](https://qwen.readthedocs.io/en/latest/framework/function_call.html)
- [Qwen-Agent GitHub](https://github.com/QwenLM/Qwen-Agent)

### GitHub Issues
- [ollama/ollama#6873: System prompt does not work on qwen2.5](https://github.com/ollama/ollama/issues/6873)
- [ollama/ollama#10980: Ollama ignores system prompts with Qwen](https://github.com/ollama/ollama/issues/10980)
- [langgenius/dify#8629: Qwen 2.5 doesn't work with prompt](https://github.com/langgenius/dify/issues/8629)
- [QwenLM/qwen-code#494: Qwen Code CLI ignores instructions](https://github.com/QwenLM/qwen-code/issues/494)

### HuggingFace Discussions
- [Qwen2.5-0.5B: System Prompt Ignored](https://huggingface.co/Qwen/Qwen2.5-0.5B/discussions/6)
- [Qwen2.5-14B-UpToDate: RP and Censorship Discussion](https://huggingface.co/CultriX/Qwen2.5-14B-UpToDate/discussions/1)
- [Qwen2.5-7B-Instruct: JSON Output Discussion](https://huggingface.co/Qwen/Qwen2.5-7B-Instruct/discussions/14)
- [Qwen2.5-72B-Instruct Model Card](https://huggingface.co/Qwen/Qwen2.5-72B-Instruct)

### Community Resources
- [awesome-qwen-prompt-insight (GitHub)](https://github.com/XiaomingX/awesome-qwen-prompt-insight)
- [Qwen AI Prompting Cheat Sheet](https://1337skills.com/cheatsheets/qwen-prompting/)
- [Promptfoo: Qwen vs Llama vs GPT Benchmark Guide](https://www.promptfoo.dev/docs/guides/qwen-benchmark/)
- [HuggingFace Blog: Qwen-3 Chat Template Deep Dive](https://huggingface.co/blog/qwen-3-chat-template-deep-dive)

### Discussion Forums
- [Hacker News: Qwen models and system prompt performance](https://news.ycombinator.com/item?id=43828875)
- [Frustrations with Qwen Coder 2.5](https://yomotherboard.com/question/frustrations-with-qwen-coder-2-5-whats-going-wrong/)

### Model Comparisons
- [GPT-4o vs DeepSeek-R1 vs Claude 3.5 vs Qwen 2.5 Max (Medium)](https://medium.com/@Hammad_Hassan61/the-great-ai-model-showdown-qwen-2-5-max-vs-gpt-4o-vs-claude-3-5-sonnet-vs-deepseek-r1-4adb9c49ee40)
- [Open-Source vs Commercial Coding Assistants (PhilArchive)](https://philarchive.org/archive/JOSOVC)
- [Qwen 2.5 vs GPT-4o for Coding (Bind AI)](https://blog.getbind.co/2024/10/16/qwen-2-5-vs-gpt-4o-comparison/)
- [EVA Qwen 2.5 for Roleplay (PrivateLLM)](https://privatellm.app/blog/eva-qwen-uncensored-ai-role-play-iphone-ipad-mac)
- [Qwen2.5-32b-RP-Ink (HuggingFace)](https://huggingface.co/allura-org/Qwen2.5-32b-RP-Ink)
