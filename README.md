# Promptfoo SDLC Evaluation Framework

A Promptfoo-based evaluation framework designed to benchmark, validate, and compare AI-generated Software Development Life Cycle (SDLC) artifacts such as Product Requirement Documents (PRDs), Epics, User Stories, Acceptance Criteria, and Gherkin Test Scenarios.

The project helps measure prompt quality, model performance, requirement coverage, and overall output readiness for Agile software development workflows.

---

## Features

- Prompt benchmarking and comparison
- Multi-model evaluation
- Automated quality assessment
- User Story validation
- Acceptance Criteria validation
- Gherkin (Given/When/Then) compliance checks
- LLM rubric-based evaluation
- Custom weighted scoring
- Evaluation reports and scorecards
- SDLC artifact quality measurement

---

## Supported Providers

Promptfoo supports a wide range of AI providers and models.

### Commercial Providers

- OpenAI
- Anthropic
- Google Gemini
- Azure OpenAI
- AWS Bedrock
- Mistral AI
- Cohere
- AI21 Labs
- Together AI
- OpenRouter
- Snowflake Cortex
- GitHub Models
- MiniMax
- Alibaba Qwen

### Open Source & Local Models

- Ollama
- Llama
- DeepSeek
- Gemma
- Mixtral
- Hugging Face Models

### OpenAI Compatible APIs

- Groq
- Perplexity
- DeepSeek API
- Enterprise AI Gateways
- Custom OpenAI-Compatible Endpoints

---

## Evaluation Techniques

### String Assertions

Validate expected content within generated outputs.

Example:

```yaml
assert:
  - type: contains
    value: "As a"
```

### LLM Rubric Evaluation

Evaluate generated outputs using predefined quality criteria.

Example:

```yaml
assert:
  - type: llm-rubric
    value: "Check whether the generated user stories are clear, testable, and based only on the PRD."
```

### JavaScript Assertions

Perform custom validation logic.

Example:

```yaml
assert:
  - type: javascript
    value: output.includes("Given") && output.includes("When") && output.includes("Then")
```

### Custom Python Evaluators

Support weighted scoring and advanced evaluation logic.

Example dimensions:

| Metric | Weight |
|----------|----------|
| Requirement Coverage | 40% |
| User Story Quality | 25% |
| Acceptance Criteria | 20% |
| Gherkin Compliance | 15% |

---

## SDLC Use Cases

This framework can be used for:

- PRD → Epic Generation
- PRD → User Story Generation
- User Story Refinement
- Acceptance Criteria Validation
- Gherkin Scenario Generation
- Requirements Traceability
- Prompt Benchmarking
- Model Comparison
- Regression Testing for Prompt Changes

---

## Project Structure

```text
promptfoo-sdlc/
│
├── prompts/
│   ├── prompt-v1.txt
│   ├── prompt-v2.txt
│
├── evaluators/
│   └── weighted_scorer.py
│
├── test/
│
├── promptfooconfig.yaml
├── package.json
├── result.json
├── results.json
└── README.md
```

---

## Installation

### Prerequisites

- Node.js 18+
- Python 3.10+
- Promptfoo
- API Keys for supported providers

### Install Dependencies

```bash
npm install
```

### Install Promptfoo

```bash
npm install -g promptfoo
```

---

## Running Evaluations

Run evaluation:

```bash
promptfoo eval
```

Using a specific configuration file:

```bash
promptfoo eval -c promptfooconfig.yaml
```

Using environment variables:

```bash
promptfoo eval -c promptfooconfig.yaml --env-file .env
```

View results dashboard:

```bash
promptfoo view
```

---

## Evaluation Metrics

The framework evaluates generated outputs based on:

- Requirement Coverage
- User Story Quality
- Acceptance Criteria Quality
- Gherkin Compliance
- Traceability
- Consistency
- Testability
- Development Readiness
- QA Readiness

---

## Benefits

- Faster prompt iteration
- Objective quality measurement
- Automated output validation
- Easy model benchmarking
- Reduced manual review effort
- Improved Agile artifact quality
- Reproducible evaluation process

---

## Future Enhancements

- DeepEval Integration
- G-Eval Scoring
- AQuA-Style Scoring
- Hallucination Detection
- RAG Evaluation
- Multi-Agent Benchmarking
- CI/CD Integration

---

## References

- https://www.promptfoo.dev/docs/
- https://www.promptfoo.dev/docs/providers/
- https://github.com/promptfoo/promptfoo
