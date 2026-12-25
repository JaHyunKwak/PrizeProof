"""PrizeProof: one local review at a time. No hosted model or API key is used."""
import os
import sys
import json
import re
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

# Trace data remains in memory. This demo has no remote model or exporter.
os.environ["FI_AUTO_INSTRUMENT"] = "false"
os.environ["LITELLM_LOCAL_MODEL_COST_MAP"] = "True"
os.environ["DO_NOT_TRACK"] = "1"
os.environ["LITELLM_TELEMETRY"] = "False"
os.environ["HF_HUB_OFFLINE"] = "1"


def only_local(event, args):
    if event in ("socket.connect", "socket.sendto"):
        if isinstance(args[1], tuple) and args[1][0] in ("127.0.0.1", "::1"):
            return
        raise PermissionError("External connections disabled for this demo.")
    if event in ("socket.getaddrinfo", "socket.gethostbyname", "socket.gethostbyaddr"):
        if args[0] not in ("localhost", "127.0.0.1", "::1"):
            raise PermissionError("No external lookups in this demo.")


sys.addaudithook(only_local)
from fi_instrumentation import FITracer, TraceConfig
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import SimpleSpanProcessor
from opentelemetry.sdk.trace.export.in_memory_span_exporter import InMemorySpanExporter
from fi.evals.otel.enrichment import disable_auto_enrichment
from fi.evals.local import LocalEvaluator, LocalEvaluatorConfig
from agent import Ledger, check

disable_auto_enrichment()
provider = TracerProvider(shutdown_on_exit=False)
cache = InMemorySpanExporter()
provider.add_span_processor(SimpleSpanProcessor(cache))
tracer = FITracer(provider.get_tracer("PrizeProof"), TraceConfig(
    hide_inputs=True, hide_outputs=True, hide_error_details=True))
assessor = LocalEvaluator(LocalEvaluatorConfig(fail_on_unsupported=True))


class TracedLedger(Ledger):
    def scan(self, source, doc):
        with tracer.start_as_current_span("Read rules" if source == "rules" else "Review FAQ"):
            return super().scan(source, doc)

    def finish(self):
        with tracer.start_as_current_span("Resolve evidence"):
            return super().finish()


def compare(value, expected):
    fmt = lambda obj: json.dumps(obj, sort_keys=True, ensure_ascii=True)
    sample = {"response": fmt(value), "expected_response": fmt(expected)}
    score = assessor.evaluate("equals", [sample], config={"case_sensitive": True})
    if score.errors or score.skipped or not score.executed_locally or len(score.results.eval_results) != 1:
        raise RuntimeError("No complete local evaluation")
    return float(score.results.eval_results[0].output) == 1.0


def audit(out, text, faq):
    """Consistency checks on a live unknown input. These do not assert truth."""
    amount, unit = out["usd"], out["unit"]
    evidence = out["events"]
    sources = {"rules": text, "faq": faq}
    literal = all(e["quote"] and e["quote"] in sources.get(e["source"], "") for e in evidence)
    typed = ((amount is None and unit is None) or
             (type(amount) is int and 0 < amount < 2**53 and unit in ("team", "person", "unspecified")))
    found = amount is None or any(
        re.search(r"(?<![0-9])" + str(amount) + r"(?![0-9])", e["quote"].replace(",", ""))
        and re.search(r"(?:USD|US\$|U\.?S\.? dollars?)", e["quote"], re.I) for e in evidence)
    state = out["steps"][-1] == ("Hold for review" if amount is None else "Draft for human approval")
    checks = dict(schema=typed, quotes=literal, amount_supported=found, disposition=state)
    return {k: compare(bool(v), True) for k,v in checks.items()}


def inspect(text, faq=""):
    cache.clear()
    try:
        with tracer.start_as_current_span("Review notice"):
            out = check(text, faq, ledger=TracedLedger())
            with tracer.start_as_current_span("Future AGI local checks"):
                checks = audit(out, text, faq)
            out["evaluation"] = dict(passed=sum(checks.values()), total=len(checks), checks=checks)
            if not all(checks.values()):
                out.update(usd=None, unit=None, reason="A local consistency check failed. Recheck the source.")
                out["steps"].append("Stop before approval")
        out["trace"] = [
            dict(step=s.name, ms=round((s.end_time - s.start_time) / 1e6, 3))
            for s in cache.get_finished_spans()]
        return out
    finally:
        cache.clear()


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def reply(self, code, content, mime="application/json"):
        self.send_response(code)
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Content-Length", str(len(content)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; frame-ancestors 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(content)

    def allowed(self):
        host = self.headers.get("Host")
        return host in {f"127.0.0.1:{self.server.server_port}", f"localhost:{self.server.server_port}"} and (
            "Origin" not in self.headers or self.headers.get("Origin") == "http://"+host)

    def do_GET(self):
        if self.path != "/" or not self.allowed():
            return self.reply(404, b'{}')
        self.reply(200, Path(__file__).with_name("index.html").read_bytes(), "text/html")

    def do_POST(self):
        if self.path != "/api/check" or not self.allowed():
            return self.reply(403, b'{}')
        try:
            if self.headers.get_content_type() != "application/json":
                raise ValueError
            size = int(self.headers["Content-Length"])
            if not 0 < size <= 32000:
                raise ValueError
            data = json.loads(self.rfile.read(size).decode("utf8"))
            if not isinstance(data, dict):
                raise ValueError
            text, faq = data.get("text"), data.get("faq", "")
            if not all(isinstance(s, str) and len(s) <= 6000 for s in [text, faq]) or not text.strip():
                raise ValueError
        except (ValueError, TypeError, KeyError):
            return self.reply(400, b'{"error":"Use short public excerpts."}')
        try:
            out = json.dumps(inspect(text, faq), allow_nan=False).encode()
        except Exception:
            return self.reply(500, b'{"error":"Review unavailable. Check manually."}')
        return self.reply(200, out)


if __name__ == "__main__":
    with HTTPServer(("127.0.0.1", int(os.environ.get("PRIZEPROOF_PORT", "8765"))), Handler) as httpd:
        print(f"PrizeProof is ready at http://127.0.0.1:{httpd.server_port}/", flush=True)
        try:
            httpd.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            provider.shutdown()
