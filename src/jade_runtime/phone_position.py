"""One foreground device reading per explicit tool call. No location history."""

import asyncio
from collections import OrderedDict
from datetime import datetime, timezone
import math
import secrets
import time


class PhonePosition:
    def __init__(self, *, clock=time.time, timeout=11):
        self.clock, self.timeout = clock, timeout
        self._seen = OrderedDict()
        self._pending = {}

    def heartbeat(self, thread):
        self._seen[thread] = self.clock()
        self._seen.move_to_end(thread)
        if len(self._seen) > 8:
            self._seen.popitem(last=False)
        current = self._pending.get(thread)
        return current[0] if current and not current[1].done() else None

    def choose_thread(self, incoming):
        # Mobile uses the originating tab even if another device is open.
        if incoming.platform == "mobile":
            thread = incoming.channel
        else:
            now = self.clock()
            active = [key for key, seen in self._seen.items() if 0 <= now - seen <= 6]
            if len(active) != 1:
                return None, "plusieurs_appareils" if active else "téléphone_indisponible"
            thread = active[0]
        return (thread, None) if thread else (None, "téléphone_indisponible")

    async def consult(self, incoming, valid):
        thread, error = self.choose_thread(incoming)
        if error:
            return {"status": error}
        if thread in self._pending:
            return {"status": "déjà_en_cours"}
        private = incoming.platform == "mobile" or (
            incoming.platform == "discord" and incoming.private_channel)
        ticket = {"id": secrets.token_hex(16), "display_only": not private}
        receipt = asyncio.get_running_loop().create_future()
        self._pending[thread] = (ticket, receipt)
        try:
            result = await asyncio.wait_for(receipt, self.timeout)
            return result if valid() else {"status": "annulé"}
        except TimeoutError:
            return {"status": "téléphone_indisponible"}
        finally:
            self._pending.pop(thread, None)

    def report(self, thread, report):
        if not isinstance(report, dict) or not isinstance(report.get("id"), str):
            raise ValueError("invalid phone report")
        pending = self._pending.get(thread)
        if not pending or pending[1].done() or pending[0]["id"] != report["id"]:
            return False
        ticket, receipt = pending
        status = report.get("status")
        if status in ("denied", "unavailable", "timeout", "stale") and set(report) == {"id", "status"}:
            result = {"status": status}
        elif ticket["display_only"] and status == "displayed" and set(report) == {"id", "status"}:
            result = {"status": "affiché_sur_le_téléphone", "emplacement": "Config"}
        elif not ticket["display_only"] and status == "ok" and set(report) == {
                "id", "status", "latitude", "longitude", "accuracy_m", "timestamp_ms"}:
            for field, cap in (("latitude", 90), ("longitude", 180), ("accuracy_m", 50_000_000),
                               ("timestamp_ms", 10**13)):
                number = report[field]
                if type(number) not in (int, float) or not -cap <= number <= cap or not math.isfinite(number):
                    raise ValueError("invalid position")
            if report["accuracy_m"] < 0:
                raise ValueError("invalid precision")
            observed = report["timestamp_ms"] / 1000
            age = self.clock() - observed
            if not -15 <= age <= 120:
                result = {"status": "stale"}
            else:
                result = {"status": "ok", "source": "géolocalisation ponctuelle du téléphone",
                          "latitude": report["latitude"], "longitude": report["longitude"],
                          "accuracy_m": report["accuracy_m"], "approximate": report["accuracy_m"] > 100,
                          "observed_at": datetime.fromtimestamp(observed, timezone.utc).isoformat(),
                          "age_seconds": max(0, round(age))}
        else:
            raise ValueError("invalid phone report")
        receipt.set_result(result)
        return True
