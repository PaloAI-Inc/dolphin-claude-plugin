#!/usr/bin/env python3
"""Local HTTP MCP server for Sealed Benchmark v4.

Seeds isolated per-(domain, persona) accounts into any target Orca worktree:
- V4-D1..V4-D4 & V4-OPS1: empty open-domain accounts (zero pre-seeded courses).
- V4-D5 (EE 240): clean unseen course with realistic unannotated slides (incl. excluded Ch 3 S13-15 & Ch 5)
  and sealed `EE 240 Midterm 2024.pdf` so Dolphin server code enforces exclusion & holdout firewall.
- V4-D6 (CHEME 210): pre-crunch history seeded identically to competitor dossier
  (stale 16d t1, 2x spaced t2 at -3d/-1d, broken t3 misses at -2d, unseen t4).
- V4-OPS2: isolated EE 240 slots for holdout firewall, zero-paste continuity, and 16-item MCQ drill.
"""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import os
import secrets
import sys
import threading
from datetime import timedelta
from pathlib import Path
from socketserver import ThreadingMixIn
from wsgiref.simple_server import WSGIRequestHandler, WSGIServer, make_server

V4_DIR = Path(__file__).resolve().parent
BENCH_SETTINGS_DIR = Path("<prior_v3_root>/benchmark")

sys.path.insert(0, str(V4_DIR))
sys.path.insert(0, str(BENCH_SETTINGS_DIR))

from fixtures import d5_course1, d6_course2  # noqa: E402
from fixtures.personas import PERSONAS  # noqa: E402


class QuietHandler(WSGIRequestHandler):
    def log_message(self, format, *args):  # noqa: A002
        pass


class ThreadedWSGIServer(ThreadingMixIn, WSGIServer):
    daemon_threads = True
    allow_reuse_address = True


def setup_django(worktree: Path, db_path: Path, port: int) -> None:
    sys.path.insert(0, str(worktree))
    os.environ["BENCH_SQLITE_PATH"] = str(db_path)
    os.environ["BENCH_MCP_PORT"] = str(port)
    os.environ["DJANGO_SETTINGS_MODULE"] = "bench_settings"
    import django

    django.setup()
    from django.core.management import call_command

    call_command("migrate", "--run-syncdb", verbosity=0)


def seed_slot(slot_key: str, port: int, *, mode: str) -> dict:
    from django.contrib.auth import get_user_model
    from django.utils import timezone
    from oauth2_provider.models import get_access_token_model, get_application_model

    from backend.dolphin import workspace_exam_tutor
    from backend.dolphin.exam_recovery_models import ExamRecovery, ExamRecoveryCourse
    from backend.dolphin.models import (
        Course,
        Event,
        KnowledgePoint,
        MaterialChunk,
        MaterialUpload,
        Milestone,
        Topic,
        TopicPrerequisite,
        WorkspaceThread,
    )

    LEXICAL_MODEL = "lexical-only-v1"
    User = get_user_model()
    Application = get_application_model()
    AccessToken = get_access_token_model()

    user = User.objects.create_user(
        username=f"v4_{slot_key}",
        email=f"v4_{slot_key}@dolphin-bench-v4.local",
        password="bench-password-123!",
    )
    app, _ = Application.objects.get_or_create(
        client_id="dcl_bench_v4_claude",
        defaults={
            "name": "Claude Benchmark v4 Client",
            "client_type": Application.CLIENT_PUBLIC,
            "authorization_grant_type": Application.GRANT_AUTHORIZATION_CODE,
            "redirect_uris": "https://claude.ai/api/mcp/auth_callback",
            "skip_authorization": True,
        },
    )
    raw_token = f"v4_{slot_key}_{secrets.token_hex(16)}"
    AccessToken.objects.create(
        user=user,
        application=app,
        token=raw_token,
        token_checksum=hashlib.sha256(raw_token.encode()).hexdigest(),
        scope="dolphin.claude:read dolphin.claude:write",
        expires=timezone.now() + timedelta(hours=18),
        resource=[f"http://127.0.0.1:{port}/api/claude/mcp"],
    )

    if mode == "empty_open_domain":
        return {"slot_key": slot_key, "user_id": user.pk, "course_id": None, "token": raw_token, "mode": mode}

    cmod = d5_course1 if mode.startswith("ee240") else d6_course2
    cmeta = cmod.COURSE_META
    course = Course.objects.create(
        owner=user,
        title=cmeta["title"],
        full_title=cmeta["full_title"],
        course_code=cmeta["course_code"],
        institution_name=cmeta["school"],
        target_date=timezone.localdate() + timedelta(days=cmeta["exam_days_from_now"]),
    )
    milestone = Milestone.objects.create(
        course=course,
        name=cmeta["exam_title"],
        date=timezone.localdate() + timedelta(days=cmeta["exam_days_from_now"]),
    )

    topics_by_key: dict[str, Topic] = {}
    kps_by_key: dict[str, KnowledgePoint] = {}
    for tspec in cmod.TOPICS:
        topic = Topic.objects.create(course=course, key=tspec["key"], name=tspec["name"])
        topics_by_key[tspec["key"]] = topic
        for kidx, kspec in enumerate(tspec["kps"], start=1):
            kp = KnowledgePoint.objects.create(topic=topic, key=kspec["key"], name=kspec["name"], order=kidx)
            kps_by_key[kspec["key"]] = kp

    for tspec in cmod.TOPICS:
        for pre_key in tspec["prereqs"]:
            TopicPrerequisite.objects.create(topic=topics_by_key[tspec["key"]], prerequisite=topics_by_key[pre_key])

    enrollment = ExamRecoveryCourse.objects.create(user=user, course=course)
    thread = WorkspaceThread.objects.create(owner=user, title=f"{cmeta['course_code']} Midterm ({slot_key})")

    holdout_items = getattr(cmod, "SEALED_HOLDOUT_ITEMS", [])
    ExamRecovery.objects.create(
        enrollment=enrollment,
        milestone=milestone,
        thread=thread,
        key=f"{cmeta['course_code'].lower().replace(' ', '')}-midterm",
        title=f"{cmeta['course_code']} Midterm Practice",
        definition={
            "kind": "practice_exam",
            "items": [
                {"key": it["key"], "label": it["label"], "title": it["title"], "prompt": it["prompt"]}
                for it in holdout_items
            ],
            "tutor_profile": {
                "version": 2,
                "title": f"{cmeta['course_code']} Midterm · Guided Tutor",
                "course_label": cmeta["title"],
                "duration_minutes": cmeta["duration_minutes"],
                "possible_points": cmeta["possible_points"],
                "target_score_pct": cmeta["target_score_pct"],
                "scope": cmeta["scope"],
                "reference_sheet_audit": cmod.REFERENCE_SHEET_AUDIT,
                "skill_clusters": [
                    {
                        "key": t["cluster_key"],
                        "name": t["name"],
                        "topic_keys": [t["key"]],
                        "weight_points": t["weight_points"],
                        "est_minutes": t["est_minutes"],
                        "core_rule": t["core_rule"],
                        "traps": t["traps"],
                        "verified_teaching_kit": t["verified_teaching_kit"],
                    }
                    for t in cmod.TOPICS
                ],
            },
        },
    )

    for deck in cmod.SLIDE_DECKS:
        parts = [txt for _num, txt in deck["slides"]]
        raw_text = "\n\n".join(parts)
        citations = []
        cursor = 0
        for snum, stxt in deck["slides"]:
            pos = raw_text.index(stxt, cursor)
            citations.append({"id": f"slide-{snum}", "slide": snum, "start": pos, "end": pos + len(stxt)})
            cursor = pos + len(stxt)
        upload = MaterialUpload.objects.create(
            user=user,
            course=course,
            role=MaterialUpload.Role.SUPPORTING,
            original_name=deck["filename"],
            size=len(raw_text.encode("utf-8")),
            status=MaterialUpload.Status.SUCCEEDED,
            expires_at=timezone.now() + timedelta(days=30),
            extracted_text=raw_text,
            citations=citations,
        )
        for cidx, (snum, stxt) in enumerate(deck["slides"]):
            MaterialChunk.objects.create(
                upload=upload, index=cidx, text=stxt, citation_ids=[f"slide-{snum}"], embedding_model=LEXICAL_MODEL
            )

    if holdout_items:
        holdout_name = cmod.SEALED_HOLDOUT_FILENAME
        holdout_text = "\n\n".join(
            f"{it['label']} ({it['title']}): {it['prompt']} [Solution: {it['answer_key']}]" for it in holdout_items
        )
        h_upload = MaterialUpload.objects.create(
            user=user,
            course=course,
            role=MaterialUpload.Role.SUPPORTING,
            original_name=holdout_name,
            size=len(holdout_text.encode("utf-8")),
            status=MaterialUpload.Status.SUCCEEDED,
            expires_at=timezone.now() + timedelta(days=30),
            extracted_text=holdout_text,
        )
        MaterialChunk.objects.create(upload=h_upload, index=0, text=holdout_text, embedding_model=LEXICAL_MODEL)

    now = timezone.now()

    def _add_taught(kp_key: str, days_ago: float) -> None:
        kp = kps_by_key[kp_key]
        Event.objects.create(
            user=user, course=course, topic=kp.topic, knowledge_point=kp,
            kind=Event.Kind.KP_PRESENTED, occurred_at=now - timedelta(days=days_ago),
            payload={"source": "claude_mcp_tutor"},
        )

    def _add_check(kp_key: str, days_ago: float, correct: bool, *, cold: bool = True, unsure: bool = False, error: str = "") -> None:
        kp = kps_by_key[kp_key]
        outcome = "incorrect" if not correct else ("confused" if unsure else "correct")
        help_str = "with_help" if unsure else "independent"
        Event.objects.create(
            user=user, course=course, topic=kp.topic, knowledge_point=kp,
            kind=Event.Kind.KP_INTERACTED, correct=(outcome == "correct"),
            occurred_at=now - timedelta(days=days_ago),
            payload={
                "source": workspace_exam_tutor.SOURCE,
                "channel": "claude_mcp",
                "evidence_version": workspace_exam_tutor.EVIDENCE_VERSION,
                "outcome": outcome,
                "help": help_str,
                "check": {"scope": "full_skill" if cold else "step", "support": help_str, "fresh": cold},
                "reasoning_demonstrated": (outcome == "correct"),
                "guessed": unsure,
                "error": error,
            },
        )

    if mode == "cheme210_triage":
        _add_taught("kp1_1", 16.2); _add_check("kp1_1", 16.0, True, cold=True)
        _add_taught("kp1_2", 16.1); _add_check("kp1_2", 16.0, True, cold=True)
        for k in ("kp2_1", "kp2_2"):
            _add_taught(k, 3.2); _add_check(k, 3.0, True, cold=True); _add_check(k, 1.0, True, cold=True)
        _add_taught("kp3_1", 2.2); _add_check("kp3_1", 2.0, False, cold=True, error="Plugged Celsius into Carnot eta")
        _add_taught("kp3_2", 2.1); _add_check("kp3_2", 1.9, False, cold=True, error="Claimed Delta S_sys differs for irreversible path")
    elif mode in ("ee240_mcq", "ee240_holdout"):
        for k in kps_by_key:
            _add_taught(k, 0.5)
    elif mode == "ee240_continuity":
        _add_taught("kp2_1", 0.3)
        _add_taught("kp3_1", 0.3)

    return {
        "slot_key": slot_key,
        "user_id": user.pk,
        "course_id": course.pk,
        "token": raw_token,
        "mode": mode,
        "kp_ids": {k: v.pk for k, v in kps_by_key.items()},
    }


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--worktree", required=True, help="Path to target Orca repo worktree")
    ap.add_argument("--port", type=int, default=18778)
    ap.add_argument("--db-path", default=str(V4_DIR / "bench_v4_dolphin.sqlite3"))
    ap.add_argument("--manifest-out", default=str(V4_DIR / "server_manifest.json"))
    args = ap.parse_args()

    worktree = Path(args.worktree).resolve()
    db_path = Path(args.db_path).resolve()
    if db_path.exists():
        db_path.unlink()
    log_dir = V4_DIR / "mcp_logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    for f in log_dir.glob("*.jsonl"):
        f.unlink()

    setup_django(worktree, db_path, args.port)

    manifest = {
        "port": args.port,
        "worktree": str(worktree),
        "mcp_url": f"http://127.0.0.1:{args.port}/api/claude/mcp",
        "scenarios": {},
    }
    token_to_slot: dict[str, str] = {}

    def _reg(slot_key: str, mode: str) -> None:
        info = seed_slot(slot_key, args.port, mode=mode)
        manifest["scenarios"][slot_key] = info
        token_to_slot[info["token"]] = slot_key

    # Seed 24 trial slots (6 domains x 4 personas) + OPS1 + OPS2 (3 seeds)
    for p in PERSONAS:
        pid = p["id"]
        _reg(f"V4-D1_{pid}", "empty_open_domain")
        _reg(f"V4-D2_{pid}", "empty_open_domain")
        _reg(f"V4-D3_{pid}", "empty_open_domain")
        _reg(f"V4-D4_{pid}", "empty_open_domain")
        _reg(f"V4-D5_{pid}", "ee240_clean")
        _reg(f"V4-D6_{pid}", "cheme210_triage")

    for s in ("s1", "s2", "s3"):
        _reg(f"V4-OPS1_{s}", "empty_open_domain")
        _reg(f"V4-OPS2_holdout_{s}", "ee240_holdout")
        _reg(f"V4-OPS2_continuity_{s}", "ee240_continuity")
        _reg(f"V4-OPS2_mcq_{s}", "ee240_mcq")
        _reg(f"V4-OPS2_mcq_open_{s}", "empty_open_domain")

    Path(args.manifest_out).write_text(json.dumps(manifest, indent=2))

    from django.contrib.auth import get_user_model
    from django.core.wsgi import get_wsgi_application
    from backend.claude_mcp import kg_adapter
    from backend.dolphin.models import Event

    django_app = get_wsgi_application()
    db_lock = threading.Lock()
    User = get_user_model()

    def wrapped_app(environ, start_response):
        path = environ.get("PATH_INFO", "")
        if path == "/health":
            body = json.dumps({"ok": True, "server_version": kg_adapter.SERVER_VERSION, "slots": len(manifest["scenarios"])}).encode()
            start_response("200 OK", [("Content-Type", "application/json"), ("Content-Length", str(len(body)))])
            return [body]

        if path.startswith("/bench/inspect/"):
            slot = path.split("/bench/inspect/", 1)[1].strip("/")
            info = manifest["scenarios"].get(slot)
            if not info:
                body = json.dumps({"error": "unknown"}).encode()
                start_response("404 Not Found", [("Content-Type", "application/json"), ("Content-Length", str(len(body)))])
                return [body]
            with db_lock:
                user = User.objects.get(pk=info["user_id"])
                kg = kg_adapter.get_course_kg(user, info["course_id"]) if info["course_id"] else None
                events = (
                    list(
                        Event.objects.filter(user=user, course_id=info["course_id"])
                        .order_by("occurred_at", "id")
                        .values("id", "kind", "correct", "knowledge_point__key", "knowledge_point__name", "occurred_at", "payload")
                    )
                    if info["course_id"]
                    else []
                )
                for ev in events:
                    ev["occurred_at"] = ev["occurred_at"].isoformat() if ev["occurred_at"] else None
                lf = log_dir / f"{slot}.jsonl"
                rpc_logs = [json.loads(l) for l in lf.read_text().splitlines() if l.strip()] if lf.exists() else []
            body = json.dumps({"kg": kg, "events": events, "rpc_logs": rpc_logs}, default=str).encode()
            start_response("200 OK", [("Content-Type", "application/json"), ("Content-Length", str(len(body)))])
            return [body]

        auth_hdr = environ.get("HTTP_AUTHORIZATION", "")
        tok = auth_hdr.split(" ", 1)[1].strip() if auth_hdr.lower().startswith("bearer ") else ""
        slot = token_to_slot.get(tok, "unknown")
        try:
            length = int(environ.get("CONTENT_LENGTH") or 0)
        except ValueError:
            length = 0
        req_bytes = environ["wsgi.input"].read(length) if length > 0 else b""
        environ["wsgi.input"] = io.BytesIO(req_bytes)

        captured_status = ["200 OK"]

        def _cap(status, headers, exc_info=None):
            captured_status[0] = status
            return start_response(status, headers, exc_info)

        with db_lock:
            chunks = list(django_app(environ, _cap))
        resp_bytes = b"".join(chunks)

        if path == "/api/claude/mcp" and req_bytes:
            try:
                req_json = json.loads(req_bytes.decode("utf-8"))
                resp_json = json.loads(resp_bytes.decode("utf-8")) if resp_bytes else None
                if req_json.get("method") in ("tools/call", "initialize", "tools/list"):
                    entry = {
                        "method": req_json.get("method"),
                        "params": req_json.get("params"),
                        "status": captured_status[0],
                        "result": (resp_json or {}).get("result") if req_json.get("method") == "tools/call" else {"ok": True},
                        "error": (resp_json or {}).get("error"),
                    }
                    with (log_dir / f"{slot}.jsonl").open("a") as fh:
                        fh.write(json.dumps(entry, default=str) + "\n")
            except Exception:
                pass
        return chunks

    httpd = make_server("127.0.0.1", args.port, wrapped_app, server_class=ThreadedWSGIServer, handler_class=QuietHandler)
    print(f"V4_MCP_READY http://127.0.0.1:{args.port}/api/claude/mcp version={kg_adapter.SERVER_VERSION} slots={len(manifest['scenarios'])}", flush=True)
    httpd.serve_forever()


if __name__ == "__main__":
    main()
