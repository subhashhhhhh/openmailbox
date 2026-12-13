"""Open Mailbox push relay.

Watches IMAP mailboxes with IDLE and wakes the phone through UnifiedPush (ntfy) when new mail lands.
The push carries no mail data: the phone gets a bare wake-up and fetches the mail from IMAP itself.

Config: JSON file (RELAY_CONFIG, default ./config.json):
{
  "endpoints": ["https://ntfy.sh/upAbc123?up=1"],
  "accounts": [
    {"name": "gmail", "host": "imap.gmail.com", "user": "you@gmail.com", "password_env": "GMAIL_PASSWORD"}
  ]
}
Optional account keys: port (993), folders (["INBOX"]), password (inline, not recommended),
ca_file (extra CA to trust, for self-signed servers).
Needs Python 3.14+ (imaplib IDLE).
"""

from __future__ import annotations

import imaplib
import json
import logging
import os
import ssl
import threading
import time
import urllib.request

IDLE_SECONDS = 25 * 60  # RFC 2177: re-issue IDLE before 29 minutes.
PUSH_GAP_SECONDS = 3
MAX_BACKOFF_SECONDS = 300

log = logging.getLogger("relay")


class Pusher:
    def __init__(self, endpoints: list[str]):
        self.endpoints = endpoints
        self.lock = threading.Lock()
        self.last_push = 0.0

    def wake(self, reason: str) -> None:
        with self.lock:
            if time.monotonic() - self.last_push < PUSH_GAP_SECONDS:
                return
            self.last_push = time.monotonic()
        for endpoint in self.endpoints:
            try:
                # The body must not be empty: the UnifiedPush connector drops empty messages.
                request = urllib.request.Request(endpoint, data=b"new-mail", method="POST")
                with urllib.request.urlopen(request, timeout=15) as response:
                    log.info("push %s -> %s (%s)", reason, response.status, endpoint.split("?")[0][-12:])
            except Exception as error:  # noqa: BLE001
                log.warning("push failed for %s: %s", endpoint.split("?")[0][-12:], error)


def password_of(account: dict) -> str:
    if "password_env" in account:
        value = os.environ.get(account["password_env"])
        if not value:
            raise RuntimeError(f"env {account['password_env']} is not set")
        return value
    return account["password"]


def count_of(data) -> int:
    """Reads the last number from an IMAP response datum (bytes or a list of bytes)."""
    if isinstance(data, (list, tuple)):
        data = data[-1] if data else None
    try:
        return int(data) if data is not None else 0
    except (TypeError, ValueError):
        return 0


def items_of(data) -> int:
    return len(data) if isinstance(data, (list, tuple)) else 1


def watch(account: dict, folder: str, pusher: Pusher, stop: threading.Event) -> None:
    label = f"{account.get('name', account['user'])}/{folder}"
    backoff = 5
    while not stop.is_set():
        imap = None
        try:
            context = ssl.create_default_context(cafile=account.get("ca_file"))
            imap = imaplib.IMAP4_SSL(account["host"], account.get("port", 993), ssl_context=context, timeout=60)
            imap.login(account["user"], password_of(account))
            if b"IDLE" not in b" ".join(c.encode() for c in imap.capabilities):
                raise RuntimeError("server has no IDLE")
            typ, data = imap.select(f'"{folder}"', readonly=True)
            if typ != "OK":
                raise RuntimeError(f"select failed: {data}")
            exists = count_of(data)
            log.info("%s: watching (%d messages)", label, exists)
            backoff = 5
            while not stop.is_set():
                new_mail = False
                with imap.idle(duration=IDLE_SECONDS) as idler:
                    for kind, values in idler:
                        if kind == "EXISTS":
                            count = count_of(values)
                            if count > exists:
                                new_mail = True
                            exists = count
                        elif kind == "EXPUNGE":
                            exists = max(exists - items_of(values), 0)
                        if new_mail:
                            break
                if new_mail:
                    pusher.wake(label)
                imap.noop()
        except Exception as error:  # noqa: BLE001
            log.warning("%s: %s; retrying in %ds", label, error, backoff)
            stop.wait(backoff)
            backoff = min(backoff * 2, MAX_BACKOFF_SECONDS)
        finally:
            if imap is not None:
                try:
                    imap.logout()
                except Exception:  # noqa: BLE001
                    pass


def main() -> None:
    logging.basicConfig(level=os.environ.get("LOG_LEVEL", "INFO"), format="%(asctime)s %(levelname)s %(message)s")
    with open(os.environ.get("RELAY_CONFIG", "config.json")) as handle:
        config = json.load(handle)
    pusher = Pusher(config["endpoints"])
    stop = threading.Event()
    threads = []
    for account in config["accounts"]:
        for folder in account.get("folders", ["INBOX"]):
            thread = threading.Thread(target=watch, args=(account, folder, pusher, stop), daemon=True)
            thread.start()
            threads.append(thread)
    try:
        while any(thread.is_alive() for thread in threads):
            time.sleep(5)
    except KeyboardInterrupt:
        stop.set()


if __name__ == "__main__":
    main()
