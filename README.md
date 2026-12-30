# Pharma Research Agent

An AI research assistant designed to investigate scientific questions in pharmaceutical R&D by combining large language models (LLMs), biomedical knowledge graphs and computational tools.

The project explores how agentic AI can support biomedical research, with a particular focus on drug repurposing, molecular mechanisms and disease–target relationships.

## Features

- **Research planning:** Decomposes complex scientific questions into structured research tasks.
- **Autonomous tool calling:** Selects and executes computational tools based on research objectives.
- **Knowledge graph retrieval:** Queries [PrimeKG](https://zitniklab.hms.harvard.edu/projects/PrimeKG/) to explore relationships between drugs, diseases, proteins and other biomedical entities.
- **Evidence management:** Stores retrieved evidence and tracks its origin throughout the research process.
- **Report generation:** Synthesizes collected evidence into a scientific report.

## Example Research Query

> Investigate the potential of repurposing metformin for liver fibrosis.
>
> Identify known indications of metformin, its molecular targets, proteins associated with liver fibrosis and potential shared molecular mechanisms.

## Technology Stack

- **Python** — Core implementation
- **Ollama** — Local LLM inference and tool calling
- **Pydantic** — Structured outputs and data validation
- **PrimeKG** — Biomedical knowledge graph
- **uv** — Dependency and environment management

## Getting Started

Clone the repository and install dependencies.

```bash
git clone https://github.com/GiannosL/pharma-research-agent.git
cd pharma-research-agent
uv sync
```

Install [Ollama](https://ollama.com/) and download the default model.

```bash
ollama pull qwen3.5:0.8b
```

Download the PrimeKG dataset and place `kg.csv` in `data/primekg/`.

Run the agent.

```bash
uv run main.py
```

The research query and model configuration can be modified in `main.py`.

## Roadmap

- Graph-based Retrieval-Augmented Generation (GraphRAG).
- Integration of scientific literature and clinical trial databases.
- Iterative research planning and self-evaluation.
- Identification of supporting and contradictory scientific evidence.
- Automated citation generation and evidence quality assessment.

## Project Status

Under active development. This project is intended for research and educational purposes.