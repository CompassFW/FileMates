"""Weekly cleanup of checked-off reminders: what may go, what must stay, and that nothing is
deleted unless the inbox listing is complete and a readable backup is on disk first."""
from datetime import datetime, timezone

import pytest

import reminder_helper as rh

NOW = datetime(2026, 12, 16, 10, 0, tzinfo=timezone.utc)      # a Wednesday


def _rem(rid, gid, completed=True, name="Titel"):
    body = f"recap\n[task:x {rid}]\n[gmail:{gid}]" if gid else "eigene Notiz"
    return rh.Reminder(name=name, body=body, completed=completed, rid=rid)


class FakeRunner:
    """Holds a live list; delete_completed removes by explicit id like the real one."""

    def __init__(self, reminders, backup=None, fail=(), refuse=()):
        self.live, self.deleted, self.fail, self.refuse = list(reminders), [], fail, refuse
        self.backup, self.backup_seen = backup, []

    def list_reminders(self, list_name, with_ids=False):
        assert with_ids, "cleanup must work on real reminder ids"
        return list(self.live)

    def delete_completed(self, list_name, rid):
        if self.backup is not None:
            self.backup_seen.append(self.backup.exists())
        if rid in self.fail:
            raise RuntimeError("osascript failed")
        self.deleted.append(rid)
        if rid not in self.refuse:
            self.live = [r for r in self.live if r.rid != rid]


def _run(tmp_path, runner, *extra, enabled="weekly", ids="", total=0, now=NOW):
    cfg = tmp_path / "config.local.md"
    cfg.write_text(f"- `reminder_cleanup:` {enabled}  <!-- c -->\n", encoding="utf-8")
    args = rh.build_parser().parse_args([
        "cleanup", "--inbox-ids", ids, "--inbox-total", str(total), "--config", str(cfg),
        "--state", str(tmp_path / "state.json"), "--backup", str(tmp_path / "backup.md"),
        "--now", now.isoformat(), *extra])
    return rh.cmd_cleanup(args, runner)


# ── the decision ─────────────────────────────────────────────────────────────
def test_only_checked_off_reminders_whose_mail_left_the_inbox_go():
    gone, still, manual, opened = (_rem("a", "aa1"), _rem("b", "bb2"), _rem("c", None),
                                   _rem("d", "dd4", completed=False))
    plan = rh.plan_cleanup([gone, still, manual, opened], {"bb2"})
    assert [r.rid for r in plan["delete"]] == ["a"]
    assert [r.rid for r in plan["keep_in_inbox"]] == ["b"]
    assert [r.rid for r in plan["keep_manual"]] == ["c"]


def test_reminder_without_id_is_never_planned():
    assert rh.plan_cleanup([_rem(None, "aa1")], set())["delete"] == []


@pytest.mark.parametrize("last, due", [
    (None, True),
    (datetime(2026, 12, 14, 0, 1, tzinfo=timezone.utc), False),   # Monday, same week
    (datetime(2026, 12, 13, 12, 0, tzinfo=timezone.utc), True),   # Sunday before
    (datetime(2025, 12, 17, 12, 0, tzinfo=timezone.utc), True),   # similar week, other year
])
def test_due_once_per_calendar_week(last, due):
    assert rh.cleanup_due(NOW, last) is due


# ── the command ──────────────────────────────────────────────────────────────
def test_deletes_after_backup_and_then_rests_until_next_week(tmp_path, capsys):
    r = FakeRunner([_rem("a", "aa1", name="Rechnung zahlen"), _rem("d", "dd4", completed=False)],
                   backup=tmp_path / "backup.md")
    assert _run(tmp_path, r) == 0
    assert r.deleted == ["a"] and r.backup_seen == [True]
    text = (tmp_path / "backup.md").read_text(encoding="utf-8")
    assert "Rechnung zahlen" in text and "[gmail:aa1]" in text
    assert "deleted: 1" in capsys.readouterr().out
    r.live.append(_rem("e", "ee5"))
    assert _run(tmp_path, r) == 0
    assert r.deleted == ["a"] and "NOOP" in capsys.readouterr().out


def test_backup_is_appended_never_overwritten(tmp_path):
    (tmp_path / "backup.md").write_text("ALT\n", encoding="utf-8")
    assert _run(tmp_path, FakeRunner([_rem("a", "aa1")])) == 0
    assert (tmp_path / "backup.md").read_text(encoding="utf-8").startswith("ALT\n")


def test_incomplete_inbox_listing_deletes_nothing(tmp_path, capsys):
    r = FakeRunner([_rem("a", "aa1")])
    assert _run(tmp_path, r, ids="bb2,cc3", total=3) == 1
    assert r.deleted == [] and not (tmp_path / "state.json").exists()
    assert "3" in capsys.readouterr().err


def test_duplicate_ids_do_not_fake_completeness(tmp_path):
    r = FakeRunner([_rem("a", "aa1")])
    assert _run(tmp_path, r, ids="bb2,bb2", total=2) == 1 and r.deleted == []


@pytest.mark.parametrize("ids", ["nicht-hex", "bb2 cc3", "bb2,,zz9"])
def test_malformed_ids_are_a_usage_error(tmp_path, ids):
    r = FakeRunner([_rem("a", "aa1")])
    assert _run(tmp_path, r, ids=ids, total=2) == 2 and r.deleted == []


@pytest.mark.parametrize("value", ["off", "", "ja", "no"])
def test_off_unless_explicitly_weekly(tmp_path, value):
    r = FakeRunner([_rem("a", "aa1")])
    assert _run(tmp_path, r, enabled=value) == 0 and r.deleted == []


def test_dry_run_changes_nothing_and_shows_titles_even_when_off(tmp_path, capsys):
    r = FakeRunner([_rem("a", "aa1", name="Rechnung zahlen")])
    assert _run(tmp_path, r, "--dry-run", enabled="off") == 0
    assert r.deleted == [] and "Rechnung zahlen" in capsys.readouterr().out
    assert not (tmp_path / "backup.md").exists() and not (tmp_path / "state.json").exists()


def test_unwritable_backup_deletes_nothing(tmp_path):
    (tmp_path / "backup.md").mkdir()
    r = FakeRunner([_rem("a", "aa1")])
    assert _run(tmp_path, r) == 1 and r.deleted == []


def test_one_failed_delete_is_reported_and_retried_next_time(tmp_path, capsys):
    r = FakeRunner([_rem("a", "aa1"), _rem("b", "bb2")], fail=("a",))
    assert _run(tmp_path, r) == 1
    assert r.deleted == ["b"] and "Problems: 1" in capsys.readouterr().out
    assert not (tmp_path / "state.json").exists()


def test_delete_that_did_not_happen_is_noticed(tmp_path, capsys):
    r = FakeRunner([_rem("a", "aa1")], refuse=("a",))
    assert _run(tmp_path, r) == 1
    assert "Problems: 1" in capsys.readouterr().out and not (tmp_path / "state.json").exists()


# ── the AppleScript boundary ─────────────────────────────────────────────────
def test_delete_script_targets_one_explicit_completed_reminder(monkeypatch):
    seen = []
    monkeypatch.setattr(rh.OsascriptRunner, "_run", lambda self, s: seen.append(s) or "")
    rh.OsascriptRunner().delete_completed("Email-Tasks", "x-apple-reminder://AB-12")
    (script,) = seen
    assert 'reminder id "x-apple-reminder://AB-12"' in script and 'list "Email-Tasks"' in script
    assert "whose" not in script and "every" not in script
    assert script.index("completed of theItem is not true") < script.index("delete theItem")


def test_delete_is_never_retried(monkeypatch):
    calls = []

    def boom(self, script):
        calls.append(script)
        raise RuntimeError("osascript failed (rc=1): (-609)")
    monkeypatch.setattr(rh.OsascriptRunner, "_run", boom)
    with pytest.raises(RuntimeError):
        rh.OsascriptRunner().delete_completed("L", "x-apple-reminder://AB-12")
    assert len(calls) == 1


@pytest.mark.parametrize("rid", ["", "x", 'x-apple-reminder://A" & evil', None])
def test_delete_refuses_a_foreign_id_shape(monkeypatch, rid):
    monkeypatch.setattr(rh.OsascriptRunner, "_run", lambda self, s: pytest.fail("must not run"))
    with pytest.raises(ValueError):
        rh.OsascriptRunner().delete_completed("L", rid)


def test_listing_with_ids_keeps_flag_and_body_apart(monkeypatch):
    us, rs = chr(0x1F), chr(0x1E)
    raw = f"x-apple-reminder://A{us}Name{us}true{us}body {us}false{rs}"
    monkeypatch.setattr(rh.OsascriptRunner, "_run", lambda self, s: raw)
    (rem,) = rh.OsascriptRunner().list_reminders("L", with_ids=True)
    assert (rem.rid, rem.name, rem.completed) == ("x-apple-reminder://A", "Name", True)
    assert rem.body == f"body {us}false"


def test_main_wires_cleanup(monkeypatch):
    got = {}
    monkeypatch.setattr(rh, "cmd_cleanup", lambda a, r: got.update(ids=a.inbox_ids, r=r) or 0)
    assert rh.main(["cleanup", "--inbox-ids", "aa1", "--inbox-total", "1"]) == 0
    assert got["ids"] == "aa1" and isinstance(got["r"], rh.OsascriptRunner)


@pytest.mark.parametrize("value, shown", [("weekly", True), ("off", False)])
def test_gate_announces_a_due_cleanup(tmp_path, monkeypatch, capsys, value, shown):
    monkeypatch.setattr(rh, "CLEANUP_STATE_FILE", tmp_path / "none.json")
    cfg = tmp_path / "c.md"
    cfg.write_text(f"- `schedule_enabled:` yes\n- `schedule_times:` 09:00\n- `reminder_cleanup:` {value}\n",
                   encoding="utf-8")
    assert rh.main(["check-catchup", "--config", str(cfg), "--state", str(tmp_path / "s.json"),
                    "--now", NOW.isoformat()]) == 10
    out = capsys.readouterr().out
    assert out.startswith("DUE 1") and ("CLEANUP" in out) is shown
