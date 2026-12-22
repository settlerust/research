"""Publish compact competition metadata from the standalone arena's frozen evidence."""
import argparse
from hashlib import sha256
import json
from pathlib import Path

if __package__:
    from .llm_arena_audit import ASTRA_SERIES, competition_games, digest, entrant_key, winner_seat
else:
    from llm_arena_audit import ASTRA_SERIES, competition_games, digest, entrant_key, winner_seat

MODELS = {
    "deepseek-ai/DeepSeek-V4-Pro-0813": "deepseek",
    "moonshotai/Kimi-K3": "kimi",
    "zai-org/GLM-5.3": "glm",
    "claude-opus-5": "opus-5",
    "claude-opus-5-5": "opus-55",
    "claude-sonnet-5": "sonnet-5",
    "gpt-6.2-astra": "astra-62",
    "claude-opus-5-6": "opus-56",
    "zai-org/GLM-5.4": "glm-54",
    "expert-ntuple": "expert",
}

EXHIBITS = {
    ASTRA_SERIES: (
        "2026-12-22",
        "Each player started twice in each position. The first eight games count. "
        "Two later games lost model access and are excluded.",
    ),
    "kimi-glm-deepseek-expert-text-2026-09-17": (
        "2026-09-17",
        "Ten scheduled games on distinct boards with counterbalanced starting positions. "
        "Expert uses learned n-tuple expectimax; the other three players use the same LLM harness.",
    ),
    "anthropic-alliances-2026-09-25": (
        "2026-09-25",
        "Three language models played ten boards against Expert with fresh memory and no standings from earlier games.",
    ),
    "opus-pair-cooperation-2026-09-25": (
        "2026-09-25",
        "Each seat played for its own win. The two Opus seats could talk and trade but kept separate hands and notes.",
    ),
}


def participant_id(player):
    return player.get("entrantId") or MODELS[player["model"]]


def verified_replay(viewer, public, source_hash):
    """Check a later export without changing the original arena plan or results."""
    viewer_hash = digest(viewer)
    if viewer_hash == source_hash:
        raise ValueError("Refusing to publish a full research archive as a viewer copy")
    if digest(public) != viewer_hash:
        raise ValueError("Published replay differs from the compact viewer copy")
    return dict(sha256=viewer_hash, bytes=public.stat().st_size)


def exhibit(series, replay_directory=None):
    plan = json.loads((series / "plan.json").read_text())
    date, caption = EXHIBITS[plan["id"]]
    state = json.loads((series / "state.json").read_text())
    config = plan["games"][0]["config"]
    roster = {participant_id(p): p for p in config["players"]}
    if len(roster) != 4:
        raise ValueError("Repeated models need distinct entrant IDs")
    checkpoint = json.loads((series / "runtime/vendor/manifest.json").read_text())["model"]["rawSha256"]
    participants = []
    for player in sorted(config["players"], key=lambda p: (list(MODELS).index(p["model"]), participant_id(p))):
        participant = dict(id=participant_id(player), name=player["name"], model=player["model"],
                           provider=player.get("provider", "local"), input="text-and-image" if player["vision"] else "text",
                           kind=player["kind"])
        if player["kind"] == "expert":
            participant["search"] = dict(depth=player["depth"], milliseconds=player["searchMs"],
                                         nodeBudget=player["nodeBudget"], checkpointSha256=checkpoint)
        participants.append(participant)
    rounds = []
    for scheduled, recorded in competition_games(plan, state):
        game = scheduled["config"]
        seats = [participant_id(p) for p in game["players"]]
        if len(seats) != 4 or dict(zip(seats, game["players"])) != roster:
            raise ValueError("Round does not match the frozen roster")
        if any(game[k] != v for k, v in config.items() if k not in {"id", "seed", "players"}):
            raise ValueError("Round conditions changed")
        status = recorded["status"]
        outcome = {"status": status}
        source = series / (game["id"] + ".parquet")
        if status == "completed" or recorded.get("published"):
            if digest(source) != recorded["parquetSha256"]:
                raise ValueError("Recording hash disagrees with the audited source")
        if status == "completed":
            summary = recorded["summary"]
            players = sorted(summary["players"], key=lambda p: p["seat"])
            for seat, (player, planned) in enumerate(zip(players, game["players"], strict=True)):
                if (player["seat"] != seat or player["entrantId"] != entrant_key(planned)
                        or player["name"] != planned["name"]):
                    raise ValueError("Summary does not match scheduled seats")
            if summary["status"] != "completed":
                raise ValueError("A completed game needs one audited engine winner")
            outcome.update(winnerSeat=winner_seat(summary), points=[p["points"] for p in players],
                           turns=summary["turn"], durationSeconds=summary["elapsedSeconds"])
        elif status in ("failed", "incomplete"):
            outcome["reason"] = recorded.get("error") or "The game ended without an engine-recorded winner."
        elif status not in ("pending", "running"):
            raise ValueError("Unexpected match status")
        replay = None
        if recorded.get("published"):
            public = Path(plan["publishDirectory"]) / source.name
            public_bytes = public.read_bytes()
            public_hash = sha256(public_bytes).hexdigest()
            if public_hash != recorded["replaySha256"]:
                raise ValueError("Replay hash disagrees with the published projection")
            if len(public_bytes) != recorded["replayBytes"]:
                raise ValueError("Published replay size changed")
            replay = dict(sha256=public_hash, bytes=len(public_bytes))
        elif replay_directory is not None and status == "completed":
            replay = verified_replay(series / (game["id"] + ".viewer.parquet"),
                                     replay_directory / source.name, recorded["parquetSha256"])
        rounds.append(dict(number=scheduled["ordinal"], gameId=game["id"], seed=game["seed"],
                           seats=seats,
                           openingOrder=scheduled["turnOrder"], turnOrder=scheduled["turnOrder"],
                           outcome=outcome, replay=replay))
    conditions = {name: config[key] for name, key in {
        "pointsToWin": "points", "turnSeconds": "turnSeconds", "spectatorSeconds": "spectatorSeconds",
        "spectateEveryTurns": "spectateEveryTurns", "contextWindowMoves": "contextWindowMoves",
        "contextRecentMoves": "contextRecentMoves", "contextMaxChars": "contextMaxChars",
        "searchMilliseconds": "searchMs", "maxTurns": "maxTurns", "maxRequests": "maxRequests",
        "maxTokens": "maxTokens", "reasoningEffort": "reasoningEffort", "turnTokenBudget": "turnTokenBudget",
        "spectatorTokenBudget": "spectatorTokenBudget", "turnRequestLimit": "turnRequestLimit",
    }.items()}
    conditions["concurrency"] = plan["concurrency"]
    return dict(schema=1, kind="competition", id=plan["id"], title=config["title"], date=date, caption=caption,
                runtimeSha256=plan["runtimeHash"], replayBaseUrl="/replay", conditions=conditions,
                participants=participants, rounds=rounds)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("series", type=Path)
    parser.add_argument("asset", type=Path)
    parser.add_argument("--replays", type=Path,
                        help="Verify later exports against the compact viewer files in the series directory")
    args = parser.parse_args()
    value = exhibit(args.series.resolve(), args.replays)
    temporary = args.asset.with_suffix(".tmp")
    temporary.write_text(json.dumps(value, indent=2) + "\n")
    temporary.replace(args.asset)
    print(json.dumps({"asset": str(args.asset), "rounds": len(value["rounds"]),
                      "completed": sum(r["outcome"]["status"] == "completed" for r in value["rounds"])}))
