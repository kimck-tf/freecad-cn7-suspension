"""Stream-parse Claude Code session transcripts and extract timeline / work metrics.

Usage: python -I extract.py <out_dir> <label>=<jsonl> [<label>=<jsonl> ...]
Writes <out_dir>/raw_<label>.json (everything) and <out_dir>/dbg_<label>.txt (debug dump).
"""
import json, sys, re, collections, datetime, os

KST = datetime.timezone(datetime.timedelta(hours=9))
GAP_MIN = 20

def parse_ts(s):
    return datetime.datetime.fromisoformat(s.replace("Z", "+00:00"))

def kst(s):
    return parse_ts(s).astimezone(KST).strftime("%Y-%m-%d %H:%M:%S")

# ---- engineering tool patterns (matched on Bash/PowerShell command text) ----
ENG = {
    "calculix_ccx": r"\bccx(?:_static)?(?:\.exe)?\b",
    "prepomax": r"PrePoMax|ppm_knuckle_model|run_fea\.sh|\bpipe\.sh",
    "gmsh": r"\bgmsh\b|make_tets",
    "simp_to_run": r"to_run\.py",
    "reweight_to_reweight": r"to_reweight\.py",
    "eval_to_eval": r"to_eval\.py",
    "cast_to_cast": r"to_cast\.py|cast_pipe\.sh|cast_geom\.sh",
    "check_cast": r"check_cast\.py",
    "freecadcmd": r"freecadcmd",
    "pytest": r"\bpytest\b",
}
ENG_RE = {k: re.compile(v, re.I) for k, v in ENG.items()}

# ---- strict invocation patterns (applied per shell segment, heredoc bodies removed) ----
PYRUN = r'(?:python3?(?:\.exe)?|\$\{?PY\}?)"?\s+(?:[^\s|;&]+\s+){0,3}?"?(?:[^\s"]*[/\\])?'
SHRUN = r'(?:bash|sh)\s+"?(?:[^\s"]*/)?'
DIRECT = {
    "prepomax_cli": r'(?:\$\{?PPM\}?|PrePoMax\.com)"?\s+-f\s',   # a model run (not --help)
    "run_fea.sh": SHRUN + r'run_fea\.sh',
    "pipe.sh": SHRUN + r'pipe\.sh',
    "cast_pipe.sh": SHRUN + r'cast_pipe\.sh',
    "cast_geom.sh": SHRUN + r'cast_geom\.sh',
    "to_run.py": PYRUN + r'to_run\.py',
    "to_reweight.py": PYRUN + r'to_reweight\.py',
    "to_eval.py": PYRUN + r'to_eval\.py',
    "to_cast.py": PYRUN + r'to_cast\.py',
    "check_cast.py": PYRUN + r'check_cast\.py',
    "make_tets.py": PYRUN + r'make_tets\.py',
    "freecadcmd_direct": r'(?:freecadcmd(?:\.exe)?"?|\$\{?FC\}?"?)\s+"?[^\s"]*\.py',
}
DIRECT_RE = {k: re.compile(v, re.I) for k, v in DIRECT.items()}
# wrapper scripts and what they run internally (read from knuckle_opt/scripts/*.sh):
#  run_fea.sh   = headless PrePoMax (PrePoMax.com --script ppm_knuckle_model.py): model build + CalculiX solve
#  pipe.sh      = make_shape -> remesh_mmgs -> freecadcmd make_cad -> make_tets(gmsh) -> run_fea.sh
#  cast_pipe.sh = to_eval (unless 'noeval') -> cast_view -> pipe.sh -> check_cast
#  cast_geom.sh = make_shape -> remesh_mmgs -> freecadcmd make_cad -> check_cast (no FE)
REPORT_CATS = ["calculix_solve", "prepomax_run", "gmsh_mesh", "simp_to_run", "reweight_to_reweight",
               "eval_to_eval", "cast_to_cast_py", "cast_pipe_sh", "cast_geom_sh", "check_cast",
               "freecadcmd", "pytest", "ccx_direct", "gmsh_direct"]

def expand(direct, seg):
    """direct: set of DIRECT keys found in one segment -> (direct report cats, incl-wrapper report cats)."""
    d, inc = set(), set()
    m = {"run_fea.sh": "prepomax_run", "prepomax_cli": "prepomax_run", "to_run.py": "simp_to_run",
         "to_reweight.py": "reweight_to_reweight", "to_eval.py": "eval_to_eval", "to_cast.py": "cast_to_cast_py",
         "cast_pipe.sh": "cast_pipe_sh", "cast_geom.sh": "cast_geom_sh", "check_cast.py": "check_cast",
         "make_tets.py": "gmsh_mesh", "freecadcmd_direct": "freecadcmd", "pytest": "pytest",
         "ccx_direct": "ccx_direct", "gmsh_direct": "gmsh_direct", "pipe.sh": "pipe_sh"}
    for k in direct:
        d.add(m[k])
    inc |= d
    if "ccx_direct" in d:
        inc.add("calculix_solve")
    if "gmsh_direct" in d:
        inc.add("gmsh_mesh")
    if "run_fea.sh" in direct:
        inc |= {"calculix_solve"}
    if "pipe.sh" in direct or "cast_pipe.sh" in direct:
        inc |= {"freecadcmd", "gmsh_mesh", "prepomax_run", "calculix_solve"}
    if "cast_pipe.sh" in direct:
        inc.add("check_cast")
        if "noeval" not in seg:
            inc.add("eval_to_eval")
    if "cast_geom.sh" in direct:
        inc |= {"freecadcmd", "check_cast"}
    d.discard("pipe_sh"); inc.discard("pipe_sh")
    return d, inc

INSPECT = {
    "tail", "cat", "head", "grep", "egrep", "rg", "ls", "wc", "sed", "awk", "ps", "tasklist",
    "get-content", "select-string", "get-process", "get-childitem", "echo", "printf", "git", "find",
    "du", "stat", "rm", "cp", "mv", "mkdir", "sleep", "until", "while", "nvidia-smi", "type", "test",
    "[", "[[", "wait", "kill", "taskkill", "stop-process", "sort", "uniq", "cut", "tr", "xargs",
    "diff", "cmp", "md5sum", "sha256sum", "dir", "where", "which", "file", "touch", "chmod", "basename",
    "dirname", "realpath", "readlink", "date", "true", "false", "exit", "return", "if", "fi", "else",
    "elif", "for", "done", "case", "esac", "write-output", "write-host", "out-file", "set-content",
    "test-path", "remove-item", "copy-item", "move-item", "measure-object", "format-table",
    "select-object", "where-object", "foreach-object", "get-item", "get-itemproperty", "get-ciminstance",
    "get-wmiobject", "start-sleep", "export", "local", "declare", "read", "column", "tee", "less", "more",
    "jq", "od", "xxd", "strings", "nl", "fold", "comm", "join", "paste", "split", "zip", "unzip", "tar",
    "7z", "#", "wmic", "pgrep", "pkill", "get-counter",
}
PREFIX_STRIP = {"do", "then", "nohup", "time", "exec", "&", "env", "start", "call", "else", "{", "(", "!"}
SEG_SPLIT = re.compile(r"\n|&&|(?<!\\)\|\|?|;")   # escaped \| (grep alternation) is not a pipe

def first_token(seg):
    toks = seg.strip().split()
    i = 0
    while i < len(toks):
        t = toks[i].lower()
        if t in PREFIX_STRIP or re.match(r"^[A-Za-z_][A-Za-z0-9_]*=", toks[i]):
            i += 1
            continue
        if t == "timeout" and i + 1 < len(toks):
            i += 2
            continue
        if t == "cd" and i + 1 < len(toks):
            # cd X && ... is split already; plain 'cd X' segment
            return "cd"
        return t.strip("\"'(")
    return ""

HEREDOC_RE = re.compile(r"<<-?\s*['\"]?([A-Za-z_][A-Za-z0-9_]*)['\"]?")

def strip_heredocs(cmd):
    """Drop heredoc bodies (inline python patch scripts, cat > file) so their text is not taken as launches."""
    out, tag = [], None
    for ln in cmd.split("\n"):
        if tag is not None:
            if ln.strip() == tag:
                tag = None
            continue
        out.append(ln)
        m = HEREDOC_RE.search(ln)
        if m:
            tag = m.group(1)
    return "\n".join(out)

FOR_RE = re.compile(r"\bfor\s+\w+\s+in\s+([^;\n]+?)\s*;\s*do\b(.*?)\bdone\b", re.S)

def loop_extra(cmd):
    """Extra runs from literal for-loops: (items-1) x invocations found in the loop body (incl. wrappers)."""
    extra = collections.Counter()
    for m in FOR_RE.finditer(strip_heredocs(cmd)):
        lst = m.group(1)
        if "$(" in lst or "`" in lst or "*" in lst or "{" in lst:
            continue                      # non-literal list: leave as 1
        n = len(lst.split())
        if n <= 1:
            continue
        _, _, ic_body = launch_kinds(m.group(2), with_loops=False)
        for k, v in ic_body.items():
            extra[k] += (n - 1) * v
    return extra

def launch_kinds(cmd, with_loops=True):
    """Return (mentioned set, direct Counter, incl-wrapper Counter) for one command string.
    Counters count invocations = shell segments (a for-loop body counts once)."""
    mentioned = {k for k, r in ENG_RE.items() if r.search(cmd)}
    dc, ic = collections.Counter(), collections.Counter()
    if not mentioned:
        return mentioned, dc, ic
    for seg in SEG_SPLIT.split(strip_heredocs(cmd)):
        ft = first_token(seg)
        if ft in INSPECT or ft == "cd" or ft == "":
            continue
        found = {k for k, r in DIRECT_RE.items() if r.search(seg)}
        ftb = ft.replace("\\", "/").rsplit("/", 1)[-1].strip("\"'")
        toks = seg.split()
        # a real solver/mesher call has an argument after the executable (input file / flag)
        has_arg = len(toks) >= 2 and re.match(r"^[-\w./\"$]", toks[-1] if len(toks) == 2 else toks[1]) is not None \
            and not re.search(r"['\"]\s*\}?\s*$", seg.strip()[:len(ft) + 3])
        if re.fullmatch(r"ccx(_static|_dynamic|_mt)?(\.exe)?", ftb) and has_arg:
            found.add("ccx_direct")
        if re.fullmatch(r"gmsh(\.exe)?", ftb) and has_arg and "--version" not in seg:
            found.add("gmsh_direct")
        if re.search(r"\bpytest\b", seg) and (ftb == "pytest" or re.search(r"-m\s+pytest|uv\s+run\b[^\n]*pytest", seg)):
            found.add("pytest")
        if not found:
            continue
        d, inc = expand(found, seg)
        dc.update(d)
        ic.update(inc)
    return mentioned, dc, ic

def text_of_content(c):
    if isinstance(c, str):
        return c
    out = []
    if isinstance(c, list):
        for b in c:
            if isinstance(b, dict):
                if b.get("type") == "text":
                    out.append(b.get("text", ""))
    return "\n".join(out)

def has_tool_result(c):
    return isinstance(c, list) and any(isinstance(b, dict) and b.get("type") == "tool_result" for b in c)

def tool_result_text(b):
    c = b.get("content")
    if isinstance(c, str):
        return c
    if isinstance(c, list):
        return "\n".join(x.get("text", "") for x in c if isinstance(x, dict) and x.get("type") == "text")
    return ""

NONHUMAN_PREFIX = ("<command-name>", "<local-command-stdout>", "<local-command-caveat>",
                   "<task-notification>", "<system-reminder>", "Caveat:", "[Request interrupted")

def union_hours(intervals):
    iv = sorted(intervals)
    tot, cur = 0.0, None
    for a, b in iv:
        if cur is None or a > cur[1]:
            if cur:
                tot += (cur[1] - cur[0]).total_seconds()
            cur = [a, b]
        else:
            cur[1] = max(cur[1], b)
    if cur:
        tot += (cur[1] - cur[0]).total_seconds()
    return round(tot / 3600, 2)

def analyse(label, path, out_dir, cutoff=None, start=None):
    ts_all = []                       # timestamps of conversation events
    tool_counts = collections.Counter()
    tool_err = collections.Counter()
    eng_mention = collections.Counter()
    eng_launch = collections.Counter()
    eng_implied = collections.Counter()
    eng_launch_inv = collections.Counter()
    eng_implied_inv = collections.Counter()
    eng_implied_events = collections.defaultdict(list)
    eng_loop_extra = collections.Counter()
    git_results = {}
    eng_launch_events = collections.defaultdict(list)   # cat -> [(ts, desc, cmd[:200])]
    bash_bg = 0
    human_prompts = []
    other_user_text = []
    compactions = []
    compact_summaries = 0
    turn_durations = []
    away_summaries = 0
    assistant_msg_ids = set()
    assistant_events = 0
    assistant_text_blocks = 0
    writes = []                       # (ts, tool, path)
    edits_per_file = collections.Counter()
    git_cmds = []
    git_ids = set()
    slash_commands = []
    bg_launch = {}                    # tool_use_id -> (ts, desc)
    bg_notifications = []
    cost_state = None
    tool_id_to_name = {}
    docs = []                         # (ts, kind, text) for milestone scanning
    models = collections.Counter()
    sidechain_events = 0
    first_ts = last_ts = None
    agent_calls = []

    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            try:
                e = json.loads(line)
            except Exception:
                continue
            t = e.get("type")
            ts = e.get("timestamp")
            if t == "cost-state":
                cost_state = {k: v for k, v in e.items() if k not in ("type",)}
            if not ts:
                continue
            if cutoff and ts >= cutoff:
                continue
            if start and ts < start:
                continue
            if t == "queue-operation":
                c = e.get("content") or ""
                if isinstance(c, str) and "<task-notification>" in c:
                    m = re.search(r"<summary>(.*?)</summary>", c, re.S)
                    st = re.search(r"<status>(.*?)</status>", c)
                    tid = re.search(r"<task-id>(.*?)</task-id>", c)
                    tuid = re.search(r"<tool-use-id>(.*?)</tool-use-id>", c)
                    bg_notifications.append((ts, st.group(1) if st else "", (m.group(1) if m else "")[:300],
                                             tid.group(1) if tid else "", tuid.group(1) if tuid else ""))
            if t in ("user", "assistant", "system", "attachment"):
                if e.get("isSidechain"):
                    sidechain_events += 1
                ts_all.append(ts)
                if first_ts is None or ts < first_ts:
                    first_ts = ts
                if last_ts is None or ts > last_ts:
                    last_ts = ts
            if t == "system":
                st = e.get("subtype")
                if st == "compact_boundary":
                    cm = e.get("compactMetadata") or {}
                    compactions.append({"ts": ts, "kst": kst(ts), "trigger": cm.get("trigger"),
                                        "preTokens": cm.get("preTokens"), "postTokens": cm.get("postTokens")})
                elif st == "turn_duration":
                    turn_durations.append({"ts": ts, "ms": e.get("durationMs"), "messageCount": e.get("messageCount")})
                elif st == "away_summary":
                    away_summaries += 1
                continue
            msg = e.get("message")
            if not isinstance(msg, dict):
                continue
            content = msg.get("content")
            if t == "user":
                if e.get("isCompactSummary"):
                    compact_summaries += 1
                    continue
                if has_tool_result(content):
                    for b in content:
                        if isinstance(b, dict) and b.get("type") == "tool_result":
                            nm = tool_id_to_name.get(b.get("tool_use_id"), "?")
                            if b.get("is_error"):
                                tool_err[nm] += 1
                            txt = tool_result_text(b)
                            if b.get("tool_use_id") in git_ids:
                                git_results[b.get("tool_use_id")] = txt[:1500]
                            if txt:
                                docs.append((ts, "result:" + nm, txt[:4000]))
                    continue
                txt = text_of_content(content)
                if not txt.strip():
                    continue
                origin = e.get("origin") or {}
                rec = {
                    "ts": ts, "kst": kst(ts),
                    "isMeta": bool(e.get("isMeta")),
                    "origin": origin.get("kind") if isinstance(origin, dict) else str(origin),
                    "promptSource": e.get("promptSource"),
                    "turnOrigin": e.get("turnOrigin"),
                    "visibleOnly": bool(e.get("isVisibleInTranscriptOnly")),
                    "text": txt,
                }
                stripped = txt.lstrip()
                m = re.search(r"<command-name>(.*?)</command-name>", txt)
                if m and not rec["isMeta"]:
                    a = re.search(r"<command-args>(.*?)</command-args>", txt, re.S)
                    rec["command"] = m.group(1)
                    rec["args"] = (a.group(1) if a else "").strip()[:200]
                    del rec["text"]
                    slash_commands.append(rec)
                    continue
                is_human = (not rec["isMeta"] and not rec["visibleOnly"]
                            and not stripped.startswith(NONHUMAN_PREFIX)
                            and rec["origin"] in ("human", None, ""))
                (human_prompts if is_human else other_user_text).append(rec)
                if is_human:
                    docs.append((ts, "human", txt))
            elif t == "assistant":
                assistant_events += 1
                mid = msg.get("id")
                if mid:
                    assistant_msg_ids.add(mid)
                if msg.get("model"):
                    models[msg.get("model")] += 1
                if not isinstance(content, list):
                    continue
                for b in content:
                    if not isinstance(b, dict):
                        continue
                    bt = b.get("type")
                    if bt == "text":
                        assistant_text_blocks += 1
                        docs.append((ts, "assistant_text", b.get("text", "")))
                    elif bt in ("tool_use", "server_tool_use"):
                        name = b.get("name", "?")
                        tool_counts[name] += 1
                        tool_id_to_name[b.get("id")] = name
                        inp = b.get("input") or {}
                        docs.append((ts, "tool:" + name, json.dumps(inp, ensure_ascii=False)[:6000]))
                        if name in ("Write", "Edit", "NotebookEdit", "MultiEdit"):
                            fp = inp.get("file_path") or inp.get("notebook_path") or ""
                            if name == "Write":
                                writes.append({"ts": ts, "kst": kst(ts), "path": fp})
                            else:
                                edits_per_file[fp] += 1
                        if name in ("Agent", "Task"):
                            agent_calls.append({"ts": ts, "kst": kst(ts), "description": inp.get("description"),
                                                "subagent_type": inp.get("subagent_type")})
                        if name in ("Bash", "PowerShell"):
                            cmd = inp.get("command") or ""
                            desc = inp.get("description") or ""
                            if inp.get("run_in_background"):
                                bash_bg += 1
                                bg_launch[b.get("id")] = (ts, desc)
                            mentioned, dc, ic = launch_kinds(cmd)
                            for k in mentioned:
                                eng_mention[k] += 1
                            if ic:
                                for k, v in loop_extra(cmd).items():
                                    eng_loop_extra[k] += v
                            for k, n in dc.items():
                                eng_launch[k] += 1            # commands
                                eng_launch_inv[k] += n        # invocations (segments)
                                eng_launch_events[k].append({"ts": ts, "kst": kst(ts), "desc": desc[:160],
                                                             "n": n, "bg": bool(inp.get("run_in_background")),
                                                             "cmd": strip_heredocs(cmd)[:300]})
                            for k, n in ic.items():
                                eng_implied[k] += 1
                                eng_implied_inv[k] += n
                                if k not in dc:
                                    eng_implied_events[k].append({"ts": ts, "kst": kst(ts), "desc": desc[:160], "n": n})
                            if re.search(r"\bgit\b[^\n]*\bcommit\b", cmd):
                                git_cmds.append({"ts": ts, "kst": kst(ts), "desc": desc, "tool_use_id": b.get("id"),
                                                 "cmd": cmd[:1500]})
                                git_ids.add(b.get("id"))

    for g in git_cmds:
        g["result"] = git_results.get(g["tool_use_id"], "")
    ts_sorted = sorted(parse_ts(x) for x in ts_all)
    active = 0.0
    gaps_big = []
    conv_iv = []
    for a, b in zip(ts_sorted, ts_sorted[1:]):
        d = (b - a).total_seconds()
        if d < GAP_MIN * 60:
            active += d
            conv_iv.append((a, b))
        else:
            gaps_big.append((a.astimezone(KST).strftime("%m-%d %H:%M"), b.astimezone(KST).strftime("%m-%d %H:%M"), round(d / 3600, 2)))
    wall = (ts_sorted[-1] - ts_sorted[0]).total_seconds()
    # background shell jobs: launch (tool_use with run_in_background) -> first completion notification
    bg_jobs = {}
    for nts, st, summ, tid, tuid in bg_notifications:
        if tuid in bg_launch and tuid not in bg_jobs:
            lts, desc = bg_launch[tuid]
            bg_jobs[tuid] = {"start_kst": kst(lts), "end_kst": kst(nts), "status": st, "desc": desc[:160],
                             "hours": round((parse_ts(nts) - parse_ts(lts)).total_seconds() / 3600, 3),
                             "_iv": (parse_ts(lts), parse_ts(nts))}
    bg_iv = [j.pop("_iv") for j in bg_jobs.values()]
    bg_status = collections.Counter(j["status"] for j in bg_jobs.values())
    uniq_notif = {}
    for nts, st, summ, tid, tuid in bg_notifications:
        uniq_notif.setdefault(tid or (summ + nts), (nts, st, summ))

    res = {
        "label": label, "file": path,
        "first_event_utc": first_ts, "first_event_kst": kst(first_ts),
        "last_event_utc": last_ts, "last_event_kst": kst(last_ts),
        "wall_clock_hours": round(wall / 3600, 2),
        "active_hours_gap_lt_20min": round(active / 3600, 2),
        "cutoff_utc": cutoff,
        "idle_gaps_ge_20min": gaps_big,
        "background_jobs_launched": len(bg_launch),
        "background_jobs_with_completion": len(bg_jobs),
        "background_jobs_status": dict(bg_status),
        "background_jobs_sum_hours": round(sum((b - a).total_seconds() for a, b in bg_iv) / 3600, 2),
        "background_jobs_union_hours": union_hours(bg_iv),
        "active_incl_background_union_hours": union_hours(conv_iv + bg_iv),
        "background_jobs": sorted(bg_jobs.values(), key=lambda j: j["start_kst"]),
        "slash_commands": slash_commands,
        "n_timestamped_conversation_events": len(ts_all),
        "sidechain_events": sidechain_events,
        "compactions": compactions,
        "compact_summary_messages": compact_summaries,
        "turn_durations": turn_durations,
        "turn_duration_sum_hours": round(sum((x["ms"] or 0) for x in turn_durations) / 3.6e6, 2),
        "away_summaries": away_summaries,
        "assistant_api_responses_unique_msg_id": len(assistant_msg_ids),
        "assistant_events_content_blocks": assistant_events,
        "assistant_text_blocks": assistant_text_blocks,
        "models": dict(models),
        "tool_counts": dict(tool_counts.most_common()),
        "tool_calls_total": sum(tool_counts.values()),
        "tool_errors": dict(tool_err.most_common()),
        "bash_run_in_background": bash_bg,
        "eng_mention_counts": dict(eng_mention),
        "eng_launch": {k: {"direct_commands": eng_launch.get(k, 0), "direct_invocations": eng_launch_inv.get(k, 0),
                           "incl_wrappers_commands": eng_implied.get(k, 0),
                           "incl_wrappers_invocations": eng_implied_inv.get(k, 0),
                           "est_runs_loop_expanded": eng_implied_inv.get(k, 0) + eng_loop_extra.get(k, 0)}
                       for k in REPORT_CATS},
        "eng_launch_events": eng_launch_events,
        "eng_implied_only_events": eng_implied_events,
        "human_prompts": human_prompts,
        "other_user_text": [{k: (v[:300] if k == "text" else v) for k, v in r.items()} for r in other_user_text],
        "writes": writes,
        "edits_per_file": dict(edits_per_file.most_common()),
        "git_commits": git_cmds,
        "task_notifications_unique": [{"kst": kst(a), "status": b, "summary": c} for a, b, c in sorted(uniq_notif.values())],
        "agent_calls": agent_calls,
        "cost_state": cost_state,
    }
    with open(os.path.join(out_dir, f"raw_{label}.json"), "w", encoding="utf-8") as fo:
        json.dump(res, fo, ensure_ascii=False, indent=1)
    # docs for milestone scanning
    with open(os.path.join(out_dir, f"docs_{label}.jsonl"), "w", encoding="utf-8") as fo:
        for d in docs:
            fo.write(json.dumps(d, ensure_ascii=False) + "\n")
    return res

if __name__ == "__main__":
    out_dir = sys.argv[1]
    for arg in sys.argv[2:]:
        label, path = arg.split("=", 1)
        cutoff = start = None
        if "@" in path:                     # label=path@<UTC ISO cutoff, exclusive>  or  path@<start>@<end>
            parts = path.split("@")
            path = parts[0]
            if len(parts) == 2:
                cutoff = parts[1]
            else:
                start, cutoff = parts[1] or None, parts[2] or None
        r = analyse(label, path, out_dir, cutoff, start)
        print(label, "ok", r["first_event_kst"], r["last_event_kst"], r["tool_calls_total"], len(r["human_prompts"]))
