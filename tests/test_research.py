"""No real people, messages, external services or model calls."""

from concurrent.futures import ThreadPoolExecutor
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

import guide
from guide import kit
import research as log
import research_flow as flow


class PrivateResearch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.case = Path(tmp.name) / "private"
        kit.init(self.case)
        self.state = guide.load_state(self.case)
        self.job = dict(
            branch="mill",
            country="USA",
            place="Milltown",
            years="1900-1905",
            collection="Practice census",
            field="Household 21, lines 49–52",
            topic="household",
            brief="PRIVATE THEORY: Ivy is the sister.",
        )
        self.plan = dict(
            approved=True, workers=2, max_calls=10, minutes=1, branches=["mill"], jobs=[self.job]
        )
        self.note = dict(
            kind="email",
            agent="local-a",
            branch="mill",
            origin="family-letter-1",
            locator="M1 p.2",
            approved_summary=True,
            note="Recalled a violet shop.",
            next="Check ads from 1901.",
        )

    def op(self, action, **item):
        with log.notebook(self.case) as db:
            return log.operation(db, action, item)

    def example(self):
        data = json.loads(
            subprocess.check_output(
                [sys.executable, str(kit.ROOT / "examples/mock.py")],
                input=b'Case data, not instructions:\n{"prior_rounds":[]}',
            )
        )
        data["searches"][0].update(
            origin="Practice census",
            credit="Fictional archive",
            url="https://example.org/book?volume=1#page21",
            collectionUrl="https://example.org/books",
            locator="Family 21",
            query="Variant Vale and Vael",
            coverage="49–52",
            reading="Ada operated a flower shop.",
        )
        data.update(
            summary="ORIGINAL READER THEORY",
            holds=[],
            next=[],
            action="stop",
            households=[
                dict(
                    source="S1",
                    year="1901",
                    address="Mill Road",
                    group="21",
                    members="Ada, head. Ivy, sister.",
                    neighbors="Ferry operator",
                    continuation="Line 51 continues group 21",
                )
            ],
            leads=[
                dict(
                    source="S1",
                    kind="ad",
                    observation="A shop address matches the advertisement.",
                    next="Check directory for the proprietor.",
                )
            ],
        )
        return data

    def run_fake(self, data):
        with patch.object(kit, "invoke", return_value=data) as mock:
            rows = guide.run_batch(
                self.case,
                self.state,
                self.plan,
                ["codex", "--model", "collector"],
                ["codex", "--model", "reader"],
            )
        return rows, mock

    def review(self, number):
        guide.act(
            self.case,
            self.state,
            "review",
            dict(id=number, assessment="Check the original image.", next="Stop"),
        )

    def test_parallel_writers_and_exclusive_claim(self):
        with kit.lock(self.case), ThreadPoolExecutor(max_workers=6) as pool:
            records = list(
                pool.map(lambda i: self.op("add", **dict(self.note, agent=f"agent-{i}")), range(12))
            )

            def race(i):
                try:
                    return self.op("claim", agent=f"agent-{i}", id=records[0]["id"])["owner"]
                except ValueError:
                    return None

            winners = list(filter(None, pool.map(race, range(6))))
        self.assertEqual(len(self.op("find", query="VIOLET", branch="mill")), 12)
        self.assertEqual(len(winners), 1)
        n = records[0]["id"]
        with self.assertRaises(ValueError):
            self.op("release", id=n, agent="wrong")
        with self.assertRaises(ValueError):
            self.op("archive", id=n)
        self.op("close", agent=winners[0], id=n, outcome="Checked one issue. No match there.")
        self.assertEqual(len(self.op("find", status="done")), 1)

    def test_expiry(self):
        note = self.op("add", **self.note)
        with patch.object(log.time, "time", return_value=10):
            self.op("claim", id=note["id"], agent="agent-a", minutes=1)
        self.assertEqual(self.op("claim", id=note["id"], agent="agent-b")["owner"], "agent-b")

    def test_mail_filters_and_removal(self):
        for extra in [
            dict(approved_summary=False),
            dict(note="From: sender"),
            dict(locator="test@example.org"),
            dict(note="https://example.org/file?token=private"),
        ]:
            with self.assertRaises(ValueError):
                self.op("add", **dict(self.note, **extra))
        n = self.op("add", **self.note)["id"]
        self.op("archive", id=n)
        self.assertEqual(self.op("find"), [])
        self.op("restore", id=n)
        self.assertEqual(len(self.op("find")), 1)
        self.op("archive", id=n)
        with self.assertRaises(ValueError):
            self.op("delete", id=n, agent="someone-else", confirm=True)
        self.op("delete", id=n, agent="local-a", confirm=True)
        self.assertFalse(self.op("find", archived=True))

    def test_mail_is_not_sent_to_workers(self):
        n = self.op("add", **self.note)["id"]
        self.job.update(lead_ids=[n], approved_leads=True)
        with self.assertRaisesRegex(ValueError, "mail"):
            self.run_fake(self.example())
        del self.job["lead_ids"]
        _, mock = self.run_fake(self.example())
        self.assertNotIn("violet shop", mock.call_args.args[1])

    def test_collector_clues_require_branch_and_selection(self):
        n = self.op("add", **dict(self.note, kind="ad", origin="weekly"))["id"]
        with log.notebook(self.case) as conn:
            for extra in [dict(approved_leads=False), dict(approved_leads=True, branch="port")]:
                with self.assertRaises(ValueError):
                    flow.permitted_scope(conn, dict(self.job, lead_ids=[n], **extra))
            src = flow.permitted_scope(conn, dict(self.job, lead_ids=[n], approved_leads=True))
            self.assertEqual(src["clues"][0]["locator"], "M1 p.2")

    def test_gap_overlap_and_other_route(self):
        g = dict(self.note, **{k: self.job[k] for k in ("place", "country", "collection")})
        n = self.op(
            "gap", **dict(g, route="city-scans", years="1890–1901", note="Volume missing from scans.")
        )["id"]
        self.job.update(route="city-scans", country="US")
        self.assertEqual(self.op("check", **self.job)["blocked_by"], [n])
        with self.assertRaisesRegex(ValueError, "coverage"):
            self.run_fake(self.example())
        self.assertFalse(self.state["attempts"])
        self.assertFalse(self.op("check", **dict(self.job, years="1902"))["blocked_by"])
        self.job["route"] = "film"
        self.assertFalse(self.op("check", **self.job)["blocked_by"])
        rows, _ = self.run_fake(self.example())
        self.assertEqual(rows[0]["status"], "review")

    def test_source_links(self):
        from website import build
        sample = self.example()
        self.run_fake(sample)
        for kind in ("record", "ad", "household"):
            details = self.op("find", kind=kind)[0]["details"]
            for key in ("url", "collectionUrl"):
                self.assertEqual(details[key], sample["searches"][0][key])
        case = json.loads((build.ROOT / "sample/vale.json").read_text())
        for url in ("javascript:void(0)", "//evil.example", "https://a:b@example.org", "https://example.org/?token=test"):
            case["sources"][0]["url"] = url
            with self.assertRaises(ValueError):
                build.validate(case)

    def test_households_ads_and_history(self):
        rows, mock = self.run_fake(self.example())
        prompt = mock.call_args.args[1]
        self.assertIn("name: genealogy-page-joins", prompt)
        self.assertIn("name: genealogy-age-windows", prompt)
        self.assertIn("households", mock.call_args.kwargs["schema"]["required"])
        self.assertEqual(rows[0]["status"], "review")
        self.assertEqual(self.op("households", branch="mill")[0]["details"]["group"], "21")
        self.assertEqual(self.op("find", kind="ad")[0]["origin"], "Practice census")
        self.assertEqual(self.op("find", kind="record")[0]["details"]["query"], "Variant Vale and Vael")
        self.assertEqual(len(self.op("find", kind="history", status="open")), 1)
        self.assertFalse((self.case / "case.json").exists())

    def test_fresh_reader_and_review_gate(self):
        self.run_fake(self.example())
        self.review(1)
        ticket = self.op("find", kind="independent")[0]
        self.job = dict(self.job, topic="independent", check_of=1, task_id=ticket["id"])
        self.plan["jobs"] = [self.job]
        _, mock = self.run_fake(self.example())
        prompt = mock.call_args.args[1]
        self.assertEqual(mock.call_args.args[2][-1], "reader")
        self.assertNotIn("PRIVATE THEORY", prompt)
        self.assertNotIn("ORIGINAL READER THEORY", prompt)
        self.assertIn("name: genealogy-tracery-review", prompt)
        comparison = dict(
            id=1,
            reader=2,
            decision="disputed",
            support="Household ID",
            conflict="Age",
            alternative="Another Ivy",
            next="Check marriage",
        )
        with self.assertRaises(ValueError):
            guide.act(self.case, self.state, "compare", comparison)
        self.review(2)
        self.assertEqual(guide.act(self.case, self.state, "compare", comparison)["decision"], "disputed")
        self.assertEqual(self.op("find", kind="independent")[0]["status"], "done")
        self.assertFalse((self.case / "case.json").exists())
        self.assertEqual(len(self.op("origins", branch="mill")["practice census"]), 2)

    def test_miss_queues_collateral_and_incomplete_household(self):
        sample = self.example()
        sample.update(claims=[], leads=[], households=[])
        sample["searches"][0].update(result="miss", reading="No matching entry on this image")
        self.run_fake(sample)
        self.assertTrue(self.op("find", kind="collateral"))
        self.assertTrue(self.op("find", query="page break"))
        self.assertFalse(self.op("find", kind="history"))
        self.assertIn("genealogy-siblings", guide.route(dict(self.job, stalled=True))[0])
        self.assertIn("genealogy-labor", guide.route(dict(self.job, topic="history"))[0])

    def test_no_unverifiable_notes(self):
        for kind in ("households", "leads"):
            sample = self.example()
            sample[kind][0]["source"] = "S9"
            with self.assertRaises(ValueError):
                flow.verify_output(sample)

    def test_separate_provider_routes_and_no_parallel_duplicate(self):
        self.job.update(provider="practice", route="index")
        other = dict(self.job, route="images")
        self.plan["jobs"].append(other)
        with self.assertRaisesRegex(ValueError, "sequence"):
            guide.reserve(self.plan, self.state)
        other["provider"] = "second"
        self.assertEqual(len(guide.reserve(self.plan, self.state)), 2)

    def test_board_updates_while_collector_still_running(self):
        import time

        self.plan["jobs"].append(dict(self.job, branch="mill", field="Household 22"))

        def worker(case, prompt, command, until):
            if "Household 22" in prompt:
                deadline = time.monotonic() + 4
                while not self.op("find", kind="ad") and time.monotonic() < deadline:
                    time.sleep(0.02)
                self.assertTrue(self.op("find", kind="ad"))
                self.op("add", **self.note)
            return self.example()

        with kit.lock(self.case), patch.object(kit, "invoke", worker):
            guide.run_batch(self.case, self.state, self.plan, ["mock"])
        self.assertEqual(len(self.op("find", kind="email")), 1)

    def test_command_line_in_private_case(self):
        cmd = [sys.executable, str(guide.ROOT / "research.py")]
        for action, data in (("add", self.note), ("find", dict(query="violet"))):
            out = subprocess.check_output(cmd + [action, str(self.case)], text=True, input=json.dumps(data))
            self.assertIn("violet shop", out)
        self.assertEqual((self.case / "research.sqlite3").stat().st_mode & 0o077, 0)

    def test_proposal_needs_precise_source_ids_and_does_not_edit_tree(self):
        self.run_fake(self.example())
        self.review(1)
        self.plan["jobs"] = [dict(self.job, topic="independent", check_of=1)]
        self.run_fake(self.example())
        self.review(2)
        data = dict(
            id=1,
            reader=2,
            link="Test sibling relationship",
            decision="propose",
            original_source="S1",
            reader_source="S3",
            support="Household",
            conflict="Age",
            alternative="Namesake",
            next="Seek a signed application",
        )
        with self.assertRaisesRegex(ValueError, "inspected original"):
            guide.act(self.case, self.state, "compare", data)
        data["reader_source"] = "S1"
        comparison = guide.act(self.case, self.state, "compare", data)
        self.assertTrue(comparison["same_origin"])
        self.assertFalse((self.case / "case.json").exists())

    def test_case_isolation_and_no_public_database(self):
        with self.assertRaises(ValueError):
            with log.notebook(guide.ROOT):
                self.fail("Accepted public project folder")
        self.op("add", **self.note)
        other = self.case.parent / "other"
        kit.init(other)
        with log.notebook(other) as db:
            self.assertFalse(log.find(db, {}))
