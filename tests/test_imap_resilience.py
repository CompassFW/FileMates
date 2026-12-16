"""A stalled or dropped mail connection must be retried, then reported: never hang, never traceback."""
import imaplib

import pytest
import fetch_attachments as fa
from test_main_integration import FakeServer, _write_config
from test_known_mail_ledger import _mail

RAW = _mail(("a.pdf", b"%PDF-1 a"))


@pytest.fixture
def setup(monkeypatch, tmp_path):
    monkeypatch.setattr(fa.time, "sleep", lambda s: None)
    monkeypatch.setattr(fa, "imap_login", lambda *a, **k: "FAKE")
    (tmp_path / "R").mkdir()
    monkeypatch.setattr(fa.sys, "argv", ["f", "--config", str(_write_config(tmp_path)),
                                         "--folder", str(tmp_path / "R"), "--no-trash"])
    return tmp_path


def test_connection_has_a_timeout_and_is_retried(setup, monkeypatch):
    seen = []

    def connect(*a, **k):
        seen.append(k.get("timeout"))
        if len(seen) < 3:
            raise TimeoutError("timed out")
        return FakeServer(RAW)

    monkeypatch.setattr(fa.imaplib, "IMAP4_SSL", connect)
    assert fa.main() == 0
    assert seen == [fa.IMAP_TIMEOUT] * 3 and 0 < fa.IMAP_TIMEOUT <= 60


def test_unreachable_server_is_a_clean_error(setup, monkeypatch):
    def connect(*a, **k):
        raise OSError("no route")
    monkeypatch.setattr(fa.imaplib, "IMAP4_SSL", connect)
    with pytest.raises(SystemExit) as e:
        fa.main()
    assert "not reachable" in str(e.value)


def test_connection_dropped_during_fetch_reconnects(setup, monkeypatch):
    servers = []

    class Dropping(FakeServer):
        def uid(self, command, *args):
            if command == "FETCH" and len(servers) == 1:
                raise imaplib.IMAP4.abort("socket error: EOF")
            return super().uid(command, *args)

    monkeypatch.setattr(fa.imaplib, "IMAP4_SSL",
                        lambda *a, **k: servers.append(Dropping(RAW)) or servers[-1])
    assert fa.main() == 0
    assert len(servers) == 2
    assert len(list((setup / "R").glob("*.pdf"))) == 1


def test_connection_lost_for_good_still_reports_what_was_filed(setup, monkeypatch, capsys):
    fetched = []

    class DiesOnSecond(FakeServer):
        def uid(self, command, *args):
            if command == "SEARCH":
                return "OK", [b"1 2"]
            if command == "FETCH":
                if fetched:
                    raise imaplib.IMAP4.abort("socket error: EOF")
                fetched.append(1)
            return super().uid(command, *args)

    monkeypatch.setattr(fa.imaplib, "IMAP4_SSL", lambda *a, **k: DiesOnSecond(RAW))
    assert fa.main() == 1                                  # never counts as a successful run
    out = capsys.readouterr().out
    assert "filed: a.pdf" in out and "mail connection lost" in out


def test_wrong_credentials_are_not_retried(setup, monkeypatch):
    tries = []

    def login(*a, **k):
        tries.append(1)
        raise imaplib.IMAP4.error("AUTHENTICATIONFAILED")
    monkeypatch.setattr(fa.imaplib, "IMAP4_SSL", lambda *a, **k: FakeServer(RAW))
    monkeypatch.setattr(fa, "imap_login", login)
    with pytest.raises(SystemExit):
        fa.main()
    assert len(tries) == 1


def test_dropped_logout_does_not_fail_a_finished_run(setup, monkeypatch):
    class BadLogout(FakeServer):
        def logout(self):
            raise imaplib.IMAP4.abort("socket error: EOF")
    monkeypatch.setattr(fa.imaplib, "IMAP4_SSL", lambda *a, **k: BadLogout(RAW))
    assert fa.main() == 0


def test_token_network_error_is_transient_but_revoked_token_is_not(monkeypatch, tmp_path):
    tok = tmp_path / "t.json"
    tok.write_text('{"refresh_token": "x"}')
    monkeypatch.setattr(fa, "OAUTH_TOKEN_FILE", tok)
    monkeypatch.setattr(fa.urllib.request, "urlopen",
                        lambda *a, **k: (_ for _ in ()).throw(ConnectionResetError("closed")))
    with pytest.raises(ConnectionError):
        fa.oauth_access_token({})
    monkeypatch.setattr(fa, "_post_token", lambda p: {"error": "invalid_grant"})
    with pytest.raises(RuntimeError):
        fa.oauth_access_token({})
