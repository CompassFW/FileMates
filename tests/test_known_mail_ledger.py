"""Mails never change, so a mail whose documents are all filed must not be downloaded again.

Real waste 2026-12: one mail was fetched in 53 scheduled runs, because (a) a dry-run said
"would file" even for documents that were long filed and (b) nothing remembered a finished
mail. The ledger is only ever a shortcut: every claim is re-verified against the file on disk.
"""
import json
from email.mime.application import MIMEApplication
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

import pytest
import fetch_attachments as fa
from test_main_integration import FakeServer, _write_config

GID = "1a2b3c4d5e6f7081"


def _mail(*docs, disposition="attachment"):
    m = MIMEMultipart()
    m["From"], m["Subject"], m["Date"] = "a@vendor.example", "Docs", "Tue, 15 Dec 2026 10:00:00 +0000"
    m.attach(MIMEText("hi"))
    for name, payload in docs:
        part = MIMEApplication(payload, _subtype="pdf")
        part.add_header("Content-Disposition", disposition, filename=name)
        m.attach(part)
    return m.as_bytes()


@pytest.fixture
def drive(monkeypatch, tmp_path, capsys):
    """Run main() against `raw`; returns (rc, output, number of mail connections)."""
    cfg = _write_config(tmp_path)
    for d in ("Rechnungen", "Andere"):
        (tmp_path / d).mkdir()

    def run(raw, *extra, folder="Rechnungen", gid=GID, trash=False):
        connects = []
        monkeypatch.setattr(fa.imaplib, "IMAP4_SSL",
                            lambda *a, **k: connects.append(1) or FakeServer(raw))
        monkeypatch.setattr(fa, "imap_login", lambda *a, **k: "FAKE")
        argv = ["fetch-attachments.py", "--config", str(cfg), "--folder", str(tmp_path / folder),
                "--gmail-id", gid, "--name", "<original>", *extra]
        monkeypatch.setattr(fa.sys, "argv", argv if trash else [*argv, "--no-trash"])
        capsys.readouterr()
        rc = fa.main()
        return rc, capsys.readouterr().out, len(connects)

    run.dir = tmp_path
    return run


def _known(monkeypatch, capsys, tmp_path, ids):
    monkeypatch.setattr(fa.imaplib, "IMAP4_SSL", lambda *a, **k: pytest.fail("must stay offline"))
    monkeypatch.setattr(fa.sys, "argv", ["f", "--config", str(tmp_path / "config.local.md"),
                                         "--known", ids])
    capsys.readouterr()
    rc = fa.main()
    return rc, capsys.readouterr().out


def test_dry_run_says_already_filed_instead_of_would_file(drive):
    raw = _mail(("a.pdf", b"%PDF-1 a"))
    drive(raw)
    fa.FILED_LEDGER.unlink()                              # force the real path, not the shortcut
    rc, out, connects = drive(raw, "--dry-run")
    assert (rc, connects) == (0, 1)
    assert "already filed" in out and "would file" not in out


def test_second_fetch_of_a_filed_mail_needs_no_connection(drive):
    raw = _mail(("a.pdf", b"%PDF-1 a"))
    assert drive(raw)[2] == 1
    for extra in ((), ("--dry-run",)):
        rc, out, connects = drive(raw, *extra)
        assert (rc, connects) == (0, 0)
        assert "already filed (identical, skipped): a.pdf" in out
    assert len(list((drive.dir / "Rechnungen").glob("*.pdf"))) == 1


def test_deleted_file_is_fetched_again(drive):
    raw = _mail(("a.pdf", b"%PDF-1 a"))
    drive(raw)
    next((drive.dir / "Rechnungen").glob("*.pdf")).unlink()
    rc, out, connects = drive(raw)
    assert connects == 1 and "filed: a.pdf" in out
    assert len(list((drive.dir / "Rechnungen").glob("*.pdf"))) == 1


def test_selective_fetch_does_not_hide_the_other_document(drive, monkeypatch, capsys):
    raw = _mail(("Rechnung.pdf", b"%PDF-1 r"), ("Lohn.pdf", b"%PDF-1 l"))
    drive(raw, "--attachment", "Rechnung")
    assert drive(raw, "--attachment", "Rechnung")[2] == 0
    assert drive(raw)[2] == 1                              # whole mail: Lohn.pdf was still missing
    _, out = _known(monkeypatch, capsys, drive.dir, GID)
    assert f"FILED: 1 Mail(s): {GID}" in out


def test_partly_filed_mail_is_not_reported_as_filed(drive, monkeypatch, capsys):
    drive(_mail(("Rechnung.pdf", b"%PDF-1 r"), ("Lohn.pdf", b"%PDF-1 l")), "--attachment", "Rechnung")
    rc, out = _known(monkeypatch, capsys, drive.dir, f"{GID},ffffffffffffffff")
    assert rc == 0
    assert "FILED: 0" in out and f"FETCH: 2 Mail(s): {GID}, ffffffffffffffff" in out


def test_other_target_folder_is_not_short_circuited(drive):
    raw = _mail(("a.pdf", b"%PDF-1 a"))
    drive(raw)
    assert drive(raw, folder="Andere")[2] == 1


def test_run_that_may_trash_the_mail_is_never_short_circuited(drive):
    raw = _mail(("a.pdf", b"%PDF-1 a"))
    drive(raw)
    assert drive(raw, trash=True)[2] == 1


def test_inline_document_keeps_the_mail_unfinished(drive, monkeypatch, capsys):
    raw = _mail(("a.pdf", b"%PDF-1 a"), disposition="inline")
    drive(raw)
    assert drive(raw)[2] == 1
    _, out = _known(monkeypatch, capsys, drive.dir, GID)
    assert "FILED: 0" in out


def test_filed_document_does_not_hide_an_unfileable_sibling(drive):
    # a.pdf is filed, b.pdf is inline and needs a human: the report must keep saying so.
    m = MIMEMultipart()
    m["From"], m["Subject"], m["Date"] = "a@vendor.example", "Docs", "Tue, 15 Dec 2026 10:00:00 +0000"
    for name, disposition in (("a.pdf", "attachment"), ("b.pdf", "inline")):
        part = MIMEApplication(b"%PDF-1 " + name.encode(), _subtype="pdf")
        part.add_header("Content-Disposition", disposition, filename=name)
        m.attach(part)
    drive(m.as_bytes())
    _, out, connects = drive(m.as_bytes())
    assert connects == 1 and "inline: b.pdf" in out


def test_two_attachments_with_the_same_name_are_never_remembered(drive):
    raw = _mail(("a.pdf", b"%PDF-1 a"), ("a.pdf", b"%PDF-1 b"))
    drive(raw)
    assert drive(raw)[2] == 1


def test_mail_without_documents_is_remembered(drive, monkeypatch, capsys):
    drive(_mail())
    _, out = _known(monkeypatch, capsys, drive.dir, GID)
    assert f"FILED: 1 Mail(s): {GID}" in out


def test_broken_ledger_is_ignored_not_trusted(drive):
    raw = _mail(("a.pdf", b"%PDF-1 a"))
    drive(raw)
    for junk in ("{not json", "[]", json.dumps({"mails": {GID: {"docs": 3}}})):
        fa.FILED_LEDGER.write_text(junk)
        rc, out, connects = drive(raw)
        assert (rc, connects) == (0, 1) and "already filed" in out


# --- documents sorted into a subfolder after filing --------------------------------------- #
# Real duplicate 2026-12-19: annual accounts are filed into one folder and then moved into a
# subfolder per fiscal year (tools/move-files.py takes the sidecar along). The next run looked
# only in the folder itself, so it filed all four documents a second time.
def _move_to_subfolder(root, name, new_name, sub="2025"):
    (root / sub).mkdir(exist_ok=True)
    src, dst = root / name, root / sub / new_name
    side = fa._payload_md5_sidecar(src)
    src.rename(dst)
    side.rename(fa._payload_md5_sidecar(dst))
    return dst


def test_document_moved_into_a_subfolder_still_counts_as_filed(drive, monkeypatch, capsys):
    raw = _mail(("a.pdf", b"%PDF-1 a"))
    drive(raw)
    _move_to_subfolder(drive.dir / "Rechnungen", "a.pdf", "Accounts_2025.pdf")
    rc, out = _known(monkeypatch, capsys, drive.dir, GID)
    assert rc == 0 and "FILED: 1" in out and "FETCH: 0" in out


def test_document_moved_into_a_subfolder_is_not_filed_again(drive):
    raw = _mail(("a.pdf", b"%PDF-1 a"))
    drive(raw)
    root = drive.dir / "Rechnungen"
    _move_to_subfolder(root, "a.pdf", "Accounts_2025.pdf")
    fa.FILED_LEDGER.unlink()                              # the real path must hold on its own
    rc, out, connects = drive(raw)
    assert (rc, connects) == (0, 1)
    assert "already filed" in out
    assert [p.relative_to(root).as_posix() for p in root.rglob("*.pdf")] == ["2025/Accounts_2025.pdf"]


def test_sidecar_without_its_document_in_a_subfolder_does_not_count(drive):
    raw = _mail(("a.pdf", b"%PDF-1 a"))
    drive(raw)
    root = drive.dir / "Rechnungen"
    _move_to_subfolder(root, "a.pdf", "gone.pdf").unlink()
    drive(raw)
    assert (root / "a.pdf").exists()


def test_new_version_is_filed_although_the_old_one_sits_in_a_subfolder(drive):
    root = drive.dir / "Rechnungen"
    drive(_mail(("a.pdf", b"%PDF-1 a")))
    _move_to_subfolder(root, "a.pdf", "a.pdf")
    drive(_mail(("a.pdf", b"%PDF-1 a, corrected")), gid="1a2b3c4d5e6f7082")
    assert (root / "a.pdf").read_bytes() == b"%PDF-1 a, corrected"


def test_copy_in_the_folder_itself_wins_over_one_in_a_subfolder(tmp_path):
    for p in (tmp_path / "2025" / "a.pdf", tmp_path / "z.pdf"):
        p.parent.mkdir(exist_ok=True)
        p.write_bytes(b"x")
        fa.write_payload_md5(p, "0" * 32)
    assert fa.find_filed_by_payload(tmp_path, "0" * 32) == tmp_path / "z.pdf"
