"""Bounded, authenticated staging of large JSON recipe imports.

No SQLite write occurs during upload. A completed transfer is decoded in the
executor and passed to the existing single transaction import operation.
"""
import json
import secrets
import time

# Allow a little framing beyond the accepted 8 MiB input file.
MAX_TRANSFER_BYTES = 8 * 1024 * 1024 + 65536
MAX_CHUNK_BYTES = 1024 * 1024
MAX_CHUNKS = 64
MAX_SESSIONS = 4
TRANSFER_TTL = 300


class ImportTransfers:
    """Event-loop owned, memory-bounded transfer registry for one household."""

    def __init__(self, clock=time.monotonic):
        self._clock = clock
        self._sessions = {}

    def _prune(self):
        now = self._clock()
        for token, session in list(self._sessions.items()):
            if session["expires"] <= now:
                del self._sessions[token]

    def _session(self, owner, week, token):
        self._prune()
        if not isinstance(token, str):
            raise ValueError("Ungültige Import-Sitzung.")
        session = self._sessions.get(token)
        if session is None or session["owner"] != owner or session["week"] != week:
            raise ValueError("Import-Sitzung fehlt oder ist abgelaufen. Bitte Import neu starten.")
        return session

    def begin(self, owner, week, expected_bytes):
        self._prune()
        if type(expected_bytes) is not int or not 1 <= expected_bytes <= MAX_TRANSFER_BYTES:
            raise ValueError("Importdatei zu groß oder ungültig (maximal 8 MiB).")
        if len(self._sessions) >= MAX_SESSIONS:
            raise ValueError("Zu viele laufende Importe. Bitte kurz warten oder einen Import abbrechen.")
        token = secrets.token_urlsafe(24)
        self._sessions[token] = {"owner": owner, "week": week, "expected": expected_bytes,
                                 "received": 0, "parts": [], "expires": self._clock() + TRANSFER_TTL}
        return {"token": token}

    def append(self, owner, week, token, index, fragment):
        session = self._session(owner, week, token)
        if type(index) is not int or index != len(session["parts"]) or index >= MAX_CHUNKS:
            raise ValueError("Import-Pakete fehlen oder sind in falscher Reihenfolge.")
        if not isinstance(fragment, str) or not fragment:
            raise ValueError("Leeres oder ungültiges Import-Paket.")
        try:
            size = len(fragment.encode("utf-8"))
        except UnicodeError:
            raise ValueError("Ungültige Zeichen im Import-Paket.") from None
        if size > MAX_CHUNK_BYTES or session["received"] + size > session["expected"]:
            raise ValueError("Import-Paket oder Gesamtimport zu groß.")
        session["parts"].append(fragment)
        session["received"] += size
        session["expires"] = self._clock() + TRANSFER_TTL
        return {"received": session["received"], "next": index + 1}

    def finish(self, owner, week, token):
        session = self._session(owner, week, token)
        if session["received"] != session["expected"]:
            raise ValueError("Import ist noch nicht vollständig übertragen.")
        del self._sessions[token]
        return session["parts"]

    def cancel(self, owner, week, token):
        self._prune()
        session = self._sessions.get(token) if isinstance(token, str) else None
        if session and session["owner"] == owner and session["week"] == week:
            del self._sessions[token]
        return {"cancelled": True}


def commit_transfer(store, week, parts):
    """Run in the executor; the store commits the entire collection atomically."""
    try:
        data = json.loads("".join(parts))
    except (ValueError, RecursionError):
        raise ValueError("Die übertragene JSON-Datei ist ungültig.") from None
    if not isinstance(data, dict) or not isinstance(data.get("recipes"), list):
        raise ValueError("Ungültige Rezept-Sammlung.")
    return store.request("import_recipes", week, data)
