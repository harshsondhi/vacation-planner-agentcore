# Vacation Planner — AWS Bedrock AgentCore + CrewAI

A multi-agent vacation planning application built with [CrewAI](https://crewai.com) and deployed on [AWS Bedrock AgentCore](https://aws.amazon.com/bedrock/agentcore/).

## Architecture

```
User Request
    │
    ▼
BedrockAgentCoreApp (entrypoint)
    │
    ▼
VacationPlanner Crew (CrewAI)
    ├── vacation_researcher  ──► SerperDev (web search)
    │                       ──► get_travel_package (MCP gateway tool)
    └── itinerary_planner   ──► Synthesizes research into a travel plan
```

The `get_travel_package` tool authenticates via Cognito OAuth2 and calls a Bedrock AgentCore MCP gateway that exposes real travel package data.

## Prerequisites

- Python 3.10–3.13
- [uv](https://docs.astral.sh/uv/) — `pip install uv`
- AWS account with Bedrock AgentCore access
- Docker (for building the container image)

## Setup

```bash
cd vacation_planner
cp .env.example .env        # fill in your real values
uv sync                     # install dependencies
```

## Running Locally

```bash
cd vacation_planner
uv run python src/vacation_planner/crew.py   # runs via __main__ on port 8080
```

Or test without AgentCore:

```bash
uv run python -c "from vacation_planner.crew import test_local; test_local()"
```

## Building & Deploying to Bedrock AgentCore

```bash
# Authenticate with ECR
aws ecr get-login-password --region us-west-2 | \
  docker login --username AWS --password-stdin \
  <YOUR_AWS_ACCOUNT_ID>.dkr.ecr.us-west-2.amazonaws.com

# Build and push
docker buildx build --platform linux/arm64 \
  -t <YOUR_AWS_ACCOUNT_ID>.dkr.ecr.us-west-2.amazonaws.com/vacation-planner01:latest \
  --push vacation_planner/
```

## Configuration

All secrets and environment-specific values are loaded from environment variables. Copy `.env.example` to `.env` and fill in real values — **never commit `.env`**.

| Variable | Description |
|---|---|
| `GATEWAY_URL` | Bedrock AgentCore MCP gateway endpoint |
| `CLIENT_ID` | Cognito app client ID for gateway auth |
| `CLIENT_SECRET` | Cognito app client secret for gateway auth |
| `TOKEN_URL` | Cognito OAuth2 token endpoint |
| `SERPER_API_KEY` | SerperDev API key for web search |
| `MODEL` | Bedrock model ID (default: `bedrock/us.amazon.nova-pro-v1:0`) |
| `AWS_REGION_NAME` | AWS region |

## Project Structure

```
vacation_planner/
├── Dockerfile
├── pyproject.toml
├── .env.example
└── src/vacation_planner/
    ├── crew.py          # Agents, tasks, tools, and entrypoint
    ├── main.py
    └── config/
        ├── agents.yaml
        └── tasks.yaml
```
