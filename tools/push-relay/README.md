# Push relay (UnifiedPush / ntfy)

Gmail-style instant notifications without a long-lived connection on the phone.

```
mail server --IMAP IDLE--> relay (your server) --POST--> ntfy --> ntfy app --> Open Mailbox wakes, syncs, notifies
```

The push only says "new mail". It carries no sender, subject or body. The phone fetches the mail
from IMAP itself, so ntfy.sh never sees any mail data. The relay does hold your IMAP password, so run it
on a machine you trust.

## Setup

1. Install **ntfy** on the phone (F-Droid or Play). Leave it as the UnifiedPush distributor.
2. In Open Mailbox: Settings > Notifications > Instant Delivery on > **Use UnifiedPush (ntfy)** on.
3. Tap **Push Address** to share it. It looks like `https://ntfy.sh/upXXXXXXXXXXXX?up=1`.
4. On the server:
   ```bash
   cp config.example.json config.json   # paste the push address into "endpoints"
   echo 'GMAIL_PASSWORD=your-app-password' > .env
   docker compose up -d --build
   docker compose logs -f
   ```
   Gmail needs an app password (Google Account > Security > App passwords) with IMAP on.
5. Send yourself a mail. The log shows `push gmail/INBOX -> 200`.

One endpoint covers every account: on wake-up the app checks all of them.
Add more `accounts` entries (or `"folders": ["INBOX", "Work"]`) to watch more mailboxes.

## Notes

- Needs Python 3.14+ (stdlib `imaplib` IDLE). No other dependencies.
- ntfy.sh answers `507` until the ntfy app on the phone has subscribed to the topic. Open the ntfy app once.
- The app keeps its 15-minute background check as a safety net if the relay is down.
- Self-hosted ntfy works too: point the ntfy app at your server before registering.
