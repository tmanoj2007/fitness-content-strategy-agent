# AI Social Media Content Strategy Agent

A Streamlit app that generates fitness content strategies and remembers everything across sessions using Hindsight semantic memory. Built for HackWithHyderabad.

## Description

This project is a personal content-strategy assistant for fitness creators. It combines a Groq-hosted language model with a persistent memory bank so that every strategy it produces is shaped by the creator's profile, the topics already covered, and the feedback received on past content. Instead of starting from scratch each time, the agent gets smarter the more it is used.

## Problem being solved

Fitness creators posting on social media repeatedly face three problems:

- **Generic advice.** Most AI tools do not remember who the creator is, so every suggestion sounds the same and ignores their brand voice and audience.
- **Repeated ideas.** Without memory, the same topics and hooks keep coming back, which makes content feel stale.
- **No learning loop.** Feedback on what actually performed is usually lost, so the next strategy does not improve on the last one.

This app solves those problems by placing Hindsight memory at the centre of the workflow: it recalls relevant context before generating and saves new context afterwards.

## Features

- **Creator profile memory** — save niche, audience, goals, brand voice, and content preferences once; the agent reuses them.
- **Personalised strategy generation** — five content ideas, three hooks, an on-brand caption, hashtags, and a 7-day plan.
- **Topic tracking** — every generated topic is remembered so the agent can avoid repeating itself.
- **Feedback loop** — rate a strategy and add notes; that feedback is stored and used in later strategies.
- **Visible proof of learning** — a "Memory used (proof)" panel shows exactly which memories were recalled, and each strategy includes a "How this used memory" section.
- **Memory dashboard** — browse saved profiles, covered topics, and feedback history at any time.
- **Secure key handling** — keys are read from `.env` or Streamlit secrets and are never printed.

## How Hindsight memory works

[Hindsight](https://hindsight.ai) is a semantic memory service. This app uses one memory bank named `social-media-agent` and three SDK operations:

- **`retain(...)`** — writes a memory into the bank. Memories are stored with a `context` label, `tags`, and `metadata` so they can be found later.
- **`recall(...)`** — searches the bank for memories matching a query and tags. The app recalls three kinds of memory before generating a strategy: profile/brand voice, topics already covered, and past feedback/performance.
- **`reflect(...)`** — asks the memory service to summarise stored memories (used by the test script).

The app stores four types of memory, distinguished by tags and metadata:

| Memory type | Tags | Purpose |
| --- | --- | --- |
| `creator_profile` | `profile`, `brand_voice`, `preferences` | Remember voice, niche, audience, and preferences. |
| `generated_strategy` | `generated_strategy`, `topics_covered` | Remember what was generated. |
| `topic_covered` | `topics_covered` | Track topics so they are not repeated. |
| `feedback` | `feedback`, `performance` | Remember what worked and what did not. |

The flow on every generation is:

1. Recall profile, topic, and feedback memories from Hindsight.
2. Inject those memories into the prompt sent to Groq.
3. Generate the strategy.
4. Save the strategy and the covered topic back to Hindsight via `retain`.

This is what makes the "learning" real: the next generation reads what the previous one wrote.

## Technology stack

- **Python** — verified with Python 3.12.10 (Python 3.10+ recommended).
- **Streamlit** — web UI.
- **Groq Python SDK** — calls the `openai/gpt-oss-120b` model for strategy generation.
- **python-dotenv** — loads API keys from `.env` into environment variables.
- **hindsight-client** (`hindsight_client`) — persistent semantic memory.

Exact dependency versions are listed in `requirements.txt`.

## Installation instructions (Windows)

1. Install Python 3.10 or newer from [python.org](https://www.python.org/downloads/windows/). During setup, tick **Add Python to PATH**.
2. Open PowerShell in the project folder.
3. Create and activate a virtual environment:

   ```powershell
   py -m venv .venv
   .venv\Scripts\activate
   ```

   If activation is blocked by your execution policy, run `Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass` first.

4. Install the dependencies:

   ```powershell
   python -m pip install -r requirements.txt
   ```

## Configure `.env` using `.env.example`

1. Copy the example file:

   ```powershell
   copy .env.example .env
   ```

2. Open `.env` in a text editor and replace the placeholders with your own keys:

   ```text
   GROQ_API_KEY=your_groq_api_key_here
   HINDSIGHT_API_KEY=your_hindsight_api_key_here
   ```

3. Save the file. `.env` is listed in `.gitignore`, so it will not be committed. Never share your real keys.

Alternatively, the app also reads keys from Streamlit secrets (`.streamlit/secrets.toml`) if they are not in `.env`.

## How to run the application

With the virtual environment activated and `.env` configured:

```powershell
streamlit run app.py
```

Streamlit prints a local URL (usually `http://localhost:8501`) and opens the app in your browser.

## How to run the Hindsight test

The standalone smoke test checks that Hindsight retain, recall, and reflect work with your key:

```powershell
python test_hindsight.py
```

It saves one tagged test memory, recalls it, and prints a short reflection. It requires `HINDSIGHT_API_KEY` in `.env` and makes live network calls.

## Memory-learning demonstration

The best way to see the learning is to generate twice and compare. The "Memory used (proof)" panel shows the memories retrieved for each generation, and the strategy itself includes a "How this used memory" section.

**Step 1 — save a profile.** In the sidebar, set brand voice to *"Friendly, motivating, simple words"* and preferences to *"Short reels with strong hooks"*, then click **Save profile to memory**.

**Step 2 — first generation.** Ask for ideas on *"beginner home workouts"*. The agent generates a strategy and saves the topic to memory. There is no past feedback yet, so the "Memory used" panel shows the profile but empty topics and feedback.

**Step 3 — add feedback.** Rate the strategy **Good** and write: *"Audience loved short reels with a hook; the long caption underperformed."* Click **Save feedback to memory**.

**Step 4 — second generation.** Ask for ideas on *"beginner home workouts"* again. This time the "Memory used" panel shows the saved profile, the previously covered topic, and the feedback. The new strategy avoids repeating the earlier topic, leans into short reels with hooks, and drops the long caption. Its "How this used memory" section explains those choices.

The difference between step 2 and step 4 is the demonstration: the only thing that changed is what Hindsight remembered, and the second strategy reflects it.
