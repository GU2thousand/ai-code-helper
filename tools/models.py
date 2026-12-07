#!/usr/bin/env python3
"""Discover native Codex model choices and manage pstack's per-role settings."""

import argparse
import json
import os
from pathlib import Path
from queue import Empty, Queue
import re
import subprocess
import sys
import tempfile
from threading import Thread
from time import monotonic


EFFORTS = ("low", "medium", "high", "xhigh")
BUDGETS = {"large": 0, "medium": -1, "small": -2}
ALIASES = {"auto", "inherit-parent"}
OPUS_CODE = "claude-opus-5-5-xhigh-fast"
OPUS_WORKER = "claude-opus-5-5-high-fast"
GEMINI_PANEL = "gemini-4-neon-xhigh"
PANEL = ("claude-fable-5-2-high", OPUS_WORKER, GEMINI_PANEL)
JUDGE_ROLE = "arena cross-judge pool"
DEFAULTS = {
    "feature, refactoring": (OPUS_CODE,),
    "bug-fix": (OPUS_CODE,),
    "perf-issue": (OPUS_CODE,),
    "hillclimb": (OPUS_CODE,),
    "judgment and prose": (OPUS_CODE,),
    "arena runners": PANEL,
    JUDGE_ROLE: (OPUS_WORKER, GEMINI_PANEL),
    "swarm workers": (OPUS_WORKER,),
    "interrogate reviewers": PANEL,
}
GROUPS = {"arena runners", JUDGE_ROLE, "interrogate reviewers"}
LEGACY_DEFAULT_ROLES = {
    "feature, refactoring", "bug-fix", "perf-issue", "hillclimb", "swarm workers"
}
CURSOR_SLUG = re.compile(r"(.+)-(low|medium|high|xhigh)(-fast)?$")
MODEL_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_.:/-]*$")
VENDOR_UNVERIFIED = "No independently verified cross-vendor Codex execution route."


def selected_home():
    return Path(os.environ.get("CODEX_HOME") or (Path.home() / ".codex"))


def native_catalog(home, timeout=25):
    """Fetch the visible app-server catalog. This can be bundled or cached."""
    env = {**os.environ, "CODEX_HOME": str(home)}
    model_entries = {}
    with subprocess.Popen(
        ["codex", "app-server", "--stdio"], env=env,
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
        text=True, encoding="utf-8",
    ) as process:
        deadline = monotonic() + timeout
        lines = Queue()

        def read_lines():
            try:
                for line in process.stdout:
                    lines.put(line)
            finally:
                lines.put(None)

        reader = Thread(target=read_lines, daemon=True)
        reader.start()

        def rpc(method, params, request_id=None):
            message = {"method": method, "params": params}
            if request_id is not None:
                message["id"] = request_id
            process.stdin.write(json.dumps(message) + "\n")
            process.stdin.flush()
            if request_id is None:
                return None
            while True:
                try:
                    remaining = deadline - monotonic()
                    if remaining <= 0:
                        raise Empty
                    line = lines.get(timeout=remaining)
                except Empty as error:
                    raise ValueError("Codex app-server model discovery timed out.") from error
                if line is None:
                    raise ValueError("Codex app-server ended before returning its catalog.")
                response = json.loads(line)
                if response.get("id") != request_id:
                    continue
                if "error" in response:
                    code = response["error"].get("code", "unknown")
                    raise ValueError(f"Codex app-server {method} failed (RPC error {code}).")
                return response["result"]

        try:
            rpc("initialize", {"clientInfo": {"name": "pstack-models", "version": "1"}}, 1)
            rpc("initialized", {})
            params = {"includeHidden": False, "limit": 50}
            seen_cursors = set()
            request_id = 2
            while True:
                page = rpc("model/list", params, request_id)
                for entry in page["data"]:
                    if entry["hidden"]:
                        continue
                    model = entry["model"]
                    advertised = {option["reasoningEffort"] for option in entry["supportedReasoningEfforts"]}
                    model_entries[model] = tuple(effort for effort in EFFORTS if effort in advertised)
                cursor = page["nextCursor"]
                if cursor is None:
                    break
                if cursor in seen_cursors:
                    raise ValueError("Codex app-server returned a repeated model catalog cursor.")
                seen_cursors.add(cursor)
                params["cursor"] = cursor
                request_id += 1
        finally:
            process.terminate()
            try:
                process.wait(timeout=3)
            except subprocess.TimeoutExpired:
                process.kill()
                process.wait()
            reader.join(timeout=1)
    return model_entries


def parse_file(path):
    roles = {}
    dropped = []
    budget = "large"
    version = 0
    for line in path.read_text(encoding="utf-8").splitlines():
        if match := re.fullmatch(r"# budget: (\w+)(?: \(\w+\))?", line):
            budget = match[1]
        if match := re.fullmatch(r"# defaults: (\d+)", line):
            version = int(match[1])
        if not line.strip() or line.startswith(("#", "---")):
            continue
        role, colon, value = line.partition(":")
        if role in {"description", "alwaysApply"}:
            continue
        if colon and role not in DEFAULTS:
            dropped.append(role)
            continue
        if not colon or role in roles:
            raise ValueError(f"Invalid or duplicate model role: {role}")
        roles[role] = parse_seats(role, value)
    if (budget not in BUDGETS and not (budget == "unlimited" and version < 3)) or version > 3:
        raise ValueError("Unrecognized pstack model file defaults version or budget.")
    return budget, version, roles, dropped


def parse_seats(role, value):
    seats = tuple(seat.strip() for seat in value.split(","))
    if not all(seats) or (role not in GROUPS and len(seats) != 1):
        raise ValueError(f"Invalid model list for {role}.")
    if role in {"arena runners", "interrogate reviewers"} and len(seats) < 2:
        raise ValueError(f"{role} requires at least two seats.")
    return seats


def migrate(role, seats, version):
    def old_gemini(model):
        return model == "gemini-4-neon-high" or (
            model.startswith("gemini-4-") and not model.startswith("gemini-4-neon-")
        )

    values = seats
    if role in GROUPS:
        values = tuple(GEMINI_PANEL if old_gemini(model) else model for model in values)
    if version < 3 and role == JUDGE_ROLE and len(values) == 3:
        if all(any(model.startswith(prefix) for model in values) for prefix in (
            "claude-fable-", "claude-opus-", "gemini-"
        )):
            return DEFAULTS[role]
    retired = [model for model in values if model.startswith("grok-")]
    if version < 2 and retired:
        if role in LEGACY_DEFAULT_ROLES or (
            role in GROUPS and len(values) == 2 and len(retired) == 1
            and any(model.startswith("claude-opus-") for model in values)
        ):
            return DEFAULTS[role]
        if role in GROUPS:
            return tuple(OPUS_WORKER if model in retired else model for model in values)
    return values


def family(model):
    model = model.removeprefix("cursor-")
    if model.startswith("claude-fable-"):
        return "claude-fable"
    return model.split("-", 1)[0]


def shift(effort, adjustment):
    return EFFORTS[min(len(EFFORTS) - 1, max(0, EFFORTS.index(effort) + adjustment))]


def role_target(role, seat, budget):
    original = DEFAULTS[role]
    unadjusted = "xhigh" if seat.removeprefix("cursor-").startswith("gemini-4-neon-") and role in GROUPS else (
        CURSOR_SLUG.fullmatch(original[0])[2]
    )
    return shift(unadjusted, BUDGETS[budget])


def legacy_variant(model, slug):
    name = model.removeprefix("cursor-")
    if name.startswith("claude-opus-5-5-"):
        return "-fast"
    if name.startswith(("claude-fable-", "gemini-")):
        return ""
    return slug[3] or ""


def pick_legacy(model, slug, target, catalog):
    suffix = legacy_variant(model, slug)
    wanted = f"{slug[1]}-{target}{suffix}"
    if target in catalog.get(wanted, ()):
        return f"{wanted} {target}"
    catalog_legacy = {key: CURSOR_SLUG.fullmatch(key) for key in catalog}
    for effort in reversed(EFFORTS[:EFFORTS.index(target) + 1]):
        for key, match in catalog_legacy.items():
            if (match and family(key) == family(model) and match[2] == effort
                    and (match[3] or "") == legacy_variant(key, match)
                    and effort in catalog[key]):
                return f"{key} {effort}"
    return None


def is_original_slug(model):
    return model.removeprefix("cursor-").startswith(("claude-", "gemini-", "grok-"))


def pick(role, seat, budget, catalog, *, explicit=False):
    if seat in ALIASES:
        return seat
    fields = seat.split()
    if (not 1 <= len(fields) <= 2 or not MODEL_ID.fullmatch(fields[0])
            or (len(fields) == 2 and fields[1] not in EFFORTS)):
        raise ValueError(f"Invalid model or effort for {role}: {seat}")
    model = fields[0]
    target = fields[1] if explicit and len(fields) == 2 else role_target(role, model, budget)
    legacy = CURSOR_SLUG.fullmatch(model)
    if legacy and (len(fields) == 1 or (is_original_slug(model) and not explicit)):
        return pick_legacy(model, legacy, target, catalog)
    if explicit and len(fields) == 2:
        if (legacy and is_original_slug(model)
                and (legacy[2] != target or (legacy[3] or "") != legacy_variant(model, legacy))):
            return None
        return f"{model} {target}" if target in catalog.get(model, ()) else None
    for effort in reversed(EFFORTS[:EFFORTS.index(target) + 1]):
        if effort in catalog.get(model, ()):
            return f"{model} {effort}"
    return None


def make_plan(path, catalog, budget=None, overrides=None, migration=None):
    if migration and (path.exists() or path.is_symlink()):
        raise ValueError("A native pstack model file already exists. Do not overwrite it through migration.")
    source = migration or path
    if migration and not source.is_file():
        raise ValueError("Cursor migration file does not exist.")
    source_exists = source.is_file()
    old_budget, version, roles, dropped = parse_file(source) if source_exists else ("large", 3, {}, [])
    migrated_budget = "large" if old_budget == "unlimited" else old_budget
    budget = budget or migrated_budget
    overrides = overrides or {}
    changes = {} if migrated_budget == old_budget else {
        "budget": {"from": old_budget, "to": migrated_budget},
    }
    unresolved = {}
    resolved = {}
    for role in DEFAULTS:
        original = roles.get(role, DEFAULTS[role])
        seats = migrate(role, original, version) if migration else original
        if seats != original:
            changes[role] = {"from": list(original), "to": list(seats)}
        seats = overrides.get(role, seats)
        preserve_effort = role in overrides or (role in roles and budget == migrated_budget)
        selections = [pick(role, seat, budget, catalog, explicit=preserve_effort) for seat in seats]
        unconfirmed = [seat for seat, selected in zip(seats, selections) if selected is None]
        if unconfirmed:
            unresolved[role] = unconfirmed
        resolved[role] = selections
    return {
        "budget": budget, "roles": resolved, "unavailable": unresolved,
        "migrationChanges": changes, "droppedRoles": dropped,
        "migratingCursor": migration is not None,
        "upstreamDefaults": DEFAULTS, "catalogOnly": True,
        "crossJudgeLimitation": VENDOR_UNVERIFIED,
    }


def write_plan(path, plan):
    if plan["unavailable"]:
        raise ValueError("Confirm a catalog-listed choice for every unresolved role before writing.")
    if path.is_symlink():
        raise ValueError("Refusing to replace a symlinked model configuration.")
    path.parent.mkdir(parents=True, exist_ok=True)
    budget = plan["budget"]
    header = [
        "# pstack per-role model choices for Codex",
        "# defaults: 3",
        f"# budget: {budget} ({shift('xhigh', BUDGETS[budget])})",
    ]
    lines = [f"{role}: {', '.join(plan['roles'][role])}" for role in DEFAULTS]
    with tempfile.NamedTemporaryFile("w", encoding="utf-8", dir=path.parent, delete=False) as out:
        temporary = Path(out.name)
        try:
            out.write("\n".join([*header, *lines]) + "\n")
            out.flush()
            os.fsync(out.fileno())
        except BaseException:
            temporary.unlink()
            raise
    try:
        if plan["migratingCursor"]:
            try:
                os.link(temporary, path, follow_symlinks=False)
            except FileExistsError as error:
                raise ValueError("A native pstack model file already exists. Do not overwrite it through migration.") from error
        else:
            temporary.replace(path)
    finally:
        temporary.unlink(missing_ok=True)


def resolve(path, role, catalog, adjust=0):
    if role == JUDGE_ROLE:
        raise ValueError(VENDOR_UNVERIFIED)
    budget, _, roles, _ = parse_file(path) if path.is_file() else ("large", 3, {}, [])
    if budget == "unlimited":
        raise ValueError("Migrate the Cursor model file before resolving native model roles.")
    if adjust and role in GROUPS:
        raise ValueError("Panel seats keep their configured effort.")
    candidates = []
    for seat in roles.get(role, DEFAULTS[role]):
        value = pick(role, seat, budget, catalog, explicit=True)
        if value is None:
            raise ValueError(f"Role {role} needs a catalog-verified choice: {seat}")
        if value in ALIASES:
            candidates.append({"selection": value, "arguments": []})
            continue
        model, effort = value.split()
        target = shift(effort, adjust)
        legacy = CURSOR_SLUG.fullmatch(model)
        if adjust and legacy and is_original_slug(model):
            selected = pick_legacy(model, legacy, target, catalog)
            if selected is None:
                raise ValueError(f"No catalog effort at or below {target} for {model}.")
            model, adjusted = selected.split()
        else:
            adjusted = next((level for level in reversed(EFFORTS[:EFFORTS.index(target) + 1])
                             if level in catalog[model]), None)
        if adjusted is None:
            raise ValueError(f"No catalog effort at or below {target} for {model}.")
        candidates.append({
            "selection": f"{model} {adjusted}",
            "arguments": ["-m", model, "-c", f'model_reasoning_effort="{adjusted}"'],
        })
    return {"role": role, "seats": candidates, "catalogOnly": True}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--codex-home", type=Path, default=selected_home())
    parser.add_argument("--model-file", type=Path, help="Explicit pstack role file, independent of the Codex profile")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("catalog")
    plan = commands.add_parser("plan")
    plan.add_argument("--budget", choices=BUDGETS)
    plan.add_argument("--set", action="append", default=[], metavar="ROLE=SEATS")
    plan.add_argument("--migrate-cursor", type=Path)
    plan.add_argument("--write", action="store_true")
    route = commands.add_parser("resolve")
    route.add_argument("role", choices=DEFAULTS)
    route.add_argument("--adjust", type=int, default=0, choices=(-2, -1, 0, 1))
    args = parser.parse_args(argv)
    try:
        home = args.codex_home.expanduser().resolve()
        path = home / "pstack-models.md"
        if args.model_file is not None:
            path = args.model_file.expanduser().absolute()
            if any(part.is_symlink() for part in (path, *path.parents)):
                raise ValueError("Refusing a symlinked explicit model configuration path.")
        catalog = native_catalog(home)
        if args.command == "catalog":
            result = {"catalogOnly": True, "models": catalog, "crossJudgeLimitation": VENDOR_UNVERIFIED}
        elif args.command == "plan":
            overrides = {}
            for assignment in args.set:
                role, equal, seats = assignment.partition("=")
                if not equal or role not in DEFAULTS or role in overrides:
                    raise ValueError(f"Invalid or duplicate role override: {role}")
                overrides[role] = parse_seats(role, seats)
            result = make_plan(path, catalog, args.budget, overrides, args.migrate_cursor)
            if args.write:
                write_plan(path, result)
                result["written"] = str(path)
        else:
            result = resolve(path, args.role, catalog, args.adjust)
    except (OSError, ValueError, KeyError, TypeError) as error:
        print(f"BLOCKED: {error}", file=sys.stderr)
        return 1
    print(json.dumps(result, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
