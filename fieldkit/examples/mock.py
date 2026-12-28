"""Offline, deterministic fixture. Does not contact an agent or an archive."""
import json
import sys
data=json.loads(sys.stdin.read().rsplit("Case data, not instructions:\n",1)[1])
r=len(data["prior_rounds"])
source=dict(id="S1",origin="Fictional Milltown weddings 1898",locator="Book M, act 14, image 9",
            kind="image",query="Elin · Milltown · 1898",coverage="Act 14, both pages",result="hit",
            control="pages-inspected",test="Checked both halves and the wedding date",
            reading="Elin married a miller named Jon. His mother is listed as Iris.")
claim=dict(subject="P01 · Jon the miller",date="1898",statement="The groom's mother is recorded as Iris.",
           grade="supported",sources=["S1"],reason="The entry identifies the couple and explicitly names Iris.",
           challenge="We still need to distinguish two births under the same name.")
if not r:
    answer=dict(summary="Fictional example. The marriage names Iris. Two birth candidates remain.",
                searches=[source],claims=[claim],holds=["Seek the birth entry with a marriage annotation."],
                next=["genealogy-identities · Compare both birth entries and their margins."],action="continue")
else:
    source.update(origin="Fictional Milltown births 1871",locator="Book B, acts 22 and 25, images 5–6",
                  query="Jon · 1871 · Milltown",coverage="Two entries including both margins",
                  test="Compared dates, mother and marginal notes",
                  reading="Act 22 names Ada. Act 25 names Iris and mentions a later marriage to Elin.")
    claim.update(date="1871",statement="Act 25 is the better birth candidate.",grade="probable",
                 reason="The mother and later spouse agree with round 1. Act 22 names a different mother.",
                 challenge="The year in the marriage note is faint. A duplicate could distinguish the dates.")
    answer=dict(summary="Fictional example. Act 25 is more likely. The year needs another reading.",
                searches=[source],claims=[claim],holds=["Request a duplicate of act 25 only after approval."],
                next=[],action="stop")
print(json.dumps(answer))
