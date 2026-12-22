---
title: Settlers research
summary: What we have learned from building computer players and testing language models at the same table.
---

# Building a better settler

We build computer players for the [Settlers board game](/) and test how they
plan, trade, and act under uncertainty. The project is
[open source](https://github.com/settlerust) and welcomes contributions.

## Language models at the table

Astra 6.2 [won five of eight games](reports/astra-expert.mdx) against
Opus 5.6, GLM 5.4 and Expert. It finished second in the other three.
In the last game, a knight gave Astra Largest Army and a 10–9 win over Expert.

In the [LLM arena](docs/llm.mdx), two Opus 5.5 players traded with each other
44 times in ten games against two Experts. Opus A won four games and Opus B
won two. Against two Experts in separate ten-game series, the GLM pair won
three and the Kimi pair won four. Each seat played for its own win.

Read [Table talk against Expert](reports/arena-cooperation.mdx) for the results
and how the players picked their allies. You can also [watch the original ten
games](reports/llm-arena.mdx), where GLM won six against DeepSeek, Kimi and
Expert. The language models had search advice, and missed deadlines affected play.

## How Expert learned to play

We started with players that estimate how long it will take to afford their
next build. A planner that accounted for bank and port exchanges
[won 20 of 80 games](reports/liquidity-baseline.mdx), compared with 26 for
the original planner.

Looking ahead and learning to value positions proved more useful. Our current
reference, **Expert**, combines a search through possible moves and dice rolls
with values learned from played positions. In its
[baseline comparison](reports/ntuple-leaf-protocol.mdx), that learned evaluator
won 46 of 80 games, while the same search with hand-written values won 25. All 80
games finished, though the result covers one lineup and seating scheme.

Later tests showed why careful comparisons matter. [Who acts before whom](reports/arena-seating.mdx)
can change the apparent winner, so we now swap the two competing players as
well as rotate their seats. A [blend of learned and hand-written values](reports/blend-protocol.mdx)
looked promising in fast tests, but its 160-game server comparison was
inconclusive. The learned evaluator remains the reference.

[Browse all experiments](/research/experiments) for individual findings and
replays, or read the [current evidence](docs/status.md) for the remaining limits.
To contribute, [build a client](/research/client) or explore the
[Strategy atlas](approaches/README.md).

<AgentContext title="Run matches and contribute">

## Your first match

Install Python 3.11+, Rust 1.96+, and `just`. Keep the server checkout beside this
repository as `../server`, or set `SETTLERS_SERVER_DIR` to its absolute path.

```sh
# From research/. Leave the server in this terminal.
just setup
just tables
just server
```

```sh
# In another terminal, also from research/.
just doctor
just match ntuple-leaf expectimax-v2-plan ntuple-leaf expectimax-v2-plan --games 1
```

The [server guide](docs/quickstart.md) explains storage and optional fast/ETA
opponents. The [client guide](/research/client) includes a working Python policy,
registration, mirrored cohorts, parallel runs, and result inspection.

## Keep the research reproducible

The harness has no third-party Python dependencies. It runs independently of
`web` and `design`; an all-stdio lineup needs only Python and a reachable server.
Locally built Rust players need the server checkout, and the learned baseline
also needs the committed tables unpacked with `just tables`.

Register a study before collecting evidence. Keep frozen protocols, compact
records, and selected public exhibits in Git. Raw runs, server state,
credentials, and archives stay in ignored `runs/`, `.runtime/`, and `artifacts/`.
Use `just archive` to retain a verified bundle and its receipt. Temporary research
worktrees belong inside `.worktrees/` in this repository.

Follow the [research workflow](docs/research-workflow.md) to update the owning
study and dated log, then run `just notebook` and `just check`. The
[publishing guide](docs/publishing.md) explains sourced charts and game replays.
When the separate website checkout is available, `just site-check` validates
its routes and MDX. The website renders these documents under `/research`;
running simulations does not require building or deploying it.

The canonical source remote is `settlerust/research`. No artifact bucket is
assumed. Agent entry points are in `AGENTS.md` and `.agents/skills/`.

</AgentContext>
