"""Run the E010 buyer journey on installed Edge using frozen public artifacts."""
import argparse
from http.server import HTTPServer
import json
from pathlib import Path
from threading import Thread
from uuid import uuid4

from playwright.sync_api import expect, sync_playwright

from novarithm.copilot.__main__ import load_catalog
from novarithm.copilot.predictions import load_predictions
from novarithm.web.__main__ import Workspace, handler_for
from novarithm.web.artifacts import attach_details
from novarithm.web.journal import Journal


def run(package, submission, details, output):
    run_dir = output / uuid4().hex[:10]
    run_dir.mkdir(parents=True)
    journal = Journal(run_dir / "fixture.jsonl", "rehearsal")
    predictions = attach_details(load_predictions(submission, "B05"), details)
    workspace = Workspace(load_catalog(package), predictions, journal)
    item = "H-000114"
    server = HTTPServer(("127.0.0.1", 0), handler_for(workspace))
    worker = Thread(target=server.serve_forever, daemon=True)
    worker.start()
    errors = []
    report = {"status": "failed", "item": item}
    print(run_dir.resolve(), flush=True)
    try:
        with sync_playwright() as manager:
            browser = manager.chromium.launch(channel="msedge", headless=True)
            report["edge_version"] = browser.version
            context = browser.new_context(viewport={"width": 1480, "height": 1020})
            context.tracing.start(screenshots=True, snapshots=True)
            page = context.new_page()
            page.on("pageerror", lambda error: errors.append(str(error)))
            try:
                page.goto(f"http://127.0.0.1:{server.server_port}/")
                expect(page.locator("#scored")).to_have_text("3,000")
                rows = page.locator("#products tr")
                expect(rows).to_have_count(15)
                ranks = [int(value) for value in page.locator("#products td:first-child").all_text_contents()]
                assert ranks == list(range(1, 16)), ranks
                page.get_by_role("button", name="Next").click()
                expect(rows.first.locator("td").first).to_have_text("16")
                page.screenshot(path=run_dir / "01-ranked-catalog.png")
                page.get_by_role("searchbox").fill(item)
                page.get_by_role("button", name="Search", exact=True).click()
                expect(rows).to_have_count(1)
                page.get_by_role("button", name=item, exact=True).click()
                expect(page.locator("#recommendation")).to_have_text("Recommendation · allow")
                expect(page.locator("#summary")).to_contain_text("0.0230")
                expect(page.locator("#summary")).to_contain_text("Predicted tier")
                page.get_by_label("Ask Copilot").fill("Why did you recommend this?")
                page.get_by_role("button", name="Ask", exact=True).click()
                reply = page.locator("#messages .message").filter(has_text="Why did you recommend this?")
                expect(reply).to_contain_text("Listing materials are marked complete")
                page.get_by_label("Ask Copilot").fill("Check the size chart")
                page.get_by_role("button", name="Ask", exact=True).click()
                expect(page.locator("#recommendation")).to_have_text("Recommendation · abstain")
                page.get_by_label("Reference ID").fill("E010-FIXTURE-FAIL")
                page.get_by_label("Buyer assertion").fill("Scripted finding: US size chart missing.")
                page.get_by_role("button", name="Submit and reassess").click()
                expect(page.locator("#recommendation")).to_have_text("Recommendation · reject")
                expect(page.locator("#messages")).to_contain_text("Overturned")
                page.get_by_label("Finding").select_option("pass")
                page.get_by_label("Reference ID").fill("E010-FIXTURE-PASS")
                page.get_by_label("Buyer assertion").fill("Scripted opposing finding: US size chart exists.")
                page.get_by_role("button", name="Submit and reassess").click()
                expect(page.locator("#recommendation")).to_have_text("Recommendation · abstain")
                page.get_by_role("button", name="Evidence graph").click()
                row = page.locator(".graph-row").filter(has_text="Target-market size chart is present")
                expect(row).to_contain_text("conflict")
                row.get_by_role("button", name="Buyer assertion · contradicts · weak").click()
                expect(page.locator("#inspector")).to_contain_text("E010-FIXTURE-FAIL")
                row.get_by_role("button", name="Buyer assertion · supports · weak").click()
                expect(page.locator("#inspector")).to_contain_text("E010-FIXTURE-PASS")
                page.screenshot(path=run_dir / "02-conflicting-evidence.png")
                page.get_by_role("button", name="Overrides", exact=True).click()
                page.get_by_label("Official reason").select_option("R09")
                page.get_by_label("Rationale").fill("Scripted exception for browser validation.")
                page.get_by_role("button", name="Record override").click()
                expect(page.locator("#history")).to_contain_text("ALLOW")
                expect(page.locator("#recommendation")).to_have_text("Recommendation · abstain")
                expect(page.locator("#evaluation")).to_contain_text("0/20 verified interactions")
                page.screenshot(path=run_dir / "03-override-history.png")
                assert not errors, errors
                reopened = Journal(journal.path, "rehearsal")
                assert sum(event.get("overturned", False) for event in reopened.events) == 1
                assert reopened.events[-1]["override"]["decision"] == "allow"
                assert reopened.counts()["verified"] == 0
                report.update(status="passed", counts=reopened.counts())
            except Exception:
                page.screenshot(path=run_dir / "failure.png", full_page=True)
                raise
            finally:
                context.tracing.stop(path=run_dir / "trace.zip")
                browser.close()
    except Exception as error:
        report["error"] = str(error)
        raise
    finally:
        report["page_errors"] = errors
        (run_dir / "result.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
        server.shutdown()
        server.server_close()
        worker.join()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--package", required=True, type=Path)
    parser.add_argument("--predictions", required=True, type=Path)
    parser.add_argument("--details", required=True, type=Path)
    parser.add_argument("--out", default=Path("logs/e010-edge"), type=Path)
    args = parser.parse_args()
    run(args.package, args.predictions, args.details, args.out)
