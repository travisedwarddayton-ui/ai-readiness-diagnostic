#!/usr/bin/env python3
"""Drive one conversation against the live local model, in process, and print
what the visitor would see. A scripted visitor with realistic free text."""
import asyncio, json, sys, time
sys.path.insert(0, ".")
from app.chat.graph import conversation
from app.graph import catalogue

OPENER = ("We run a 60 room hotel. We bought a chatbot for bookings last year because the vendor showed a great demo, "
          "but nobody decided what it had to achieve and honestly nobody owns it now.")
ANSWERS = {  # realistic free text per catalogue item, so the visitor answers what was actually asked
    "decision_owner": "Nobody really. The GM signed it off but it is not in anyone's objectives.",
    "go_no_go": "No, nothing was written down about results or a decision date.",
    "current_cost_known": "We think it costs us about 20 hours a week of reception time but that is a guess, not measured.",
    "number_dispute": "When the PMS and the spreadsheet disagree it takes days to settle which is right, several people get involved.",
    "where_information_lives": "Mostly in the PMS, but a lot lives in a shared drive and in people's inboxes.",
    "find_without_asking": "Sometimes you can find things without asking, but for anything about groups you have to ask Maria.",
    "review_blocked": "It never went through any review, we just switched it on.",
    "maintainer": "We would struggle. The person who set it up left, we could keep it going with difficulty.",
    "process_written_down": "Only the happy path is written down, exceptions live in people's heads.",
    "entity_conflict": "Yes, some, the same guest can appear twice with different names and someone reconciles it by hand.",
    "how_long_running": "About a year now, well over six months.",
    "owner_has_time": "Nobody has time set aside, it sits on top of everything else.",
    "data_flow_written": "Not written anywhere, a couple of people know it informally.",
    "exception_rate": "Roughly half the bookings need some manual fix.",
    "reverted_to_spreadsheets": "Some people went back to the spreadsheet, yes.",
    "rework_visible": "Occasionally we notice rework, it is not measured.",
    "tool_or_problem_first": "The tool came first, honestly. We are still finding the best use for it.",
    "business_case_before_buying": "No, it was more of a strategic decision by the owner.",
    "people_affected": "Three to six people.", "hours_lost": "Two to five hours a week each.",
    "salary_band": "Around forty thousand a year.", "workaround_spend": "Five to twenty thousand on workarounds.",
}

async def main():
    cat = catalogue()
    state = {"session_id": "live", "turn_seq": 0, "sector": "hotel", "currency": "EUR", "history": [],
             "observations": [], "pending": None, "question_asked": "", "prev_posterior": {}, "claims": [], "events": []}
    t0 = time.time(); i = 0
    while True:
        pending = state.get("pending")
        msg = OPENER if i == 0 else ANSWERS.get(pending, "I do not know.")
        i += 1
        state = {**state, "message": msg, "turn_seq": i, "claims": [], "events": []}
        t = time.time()
        state = await conversation.ainvoke(state)
        ev = [e for e in state["events"] if e["type"] == "evidence"]
        hy = [e for e in state["events"] if e["type"] == "hypotheses"][-1]
        print(f"\n[{i}] visitor: {msg[:90]}")
        for e in ev: print(f"     heard: {e['evidence_id']} = {e['label']}  ({'\"'+e['quote'][:50]+'\"' if e['quote'] else 'unknown'})")
        print(f"     board: " + ", ".join(f"{r['id']} {r['probability']:.2f}" for r in hy["ranked"][:3]) + f" | against leader: {len(hy['against_leader'])} | dropped: {[d['why'] for d in state.get('dropped', [])]}")
        print(f"     assistant ({time.time()-t:.1f}s, wording tries {state.get('wording_attempt')}, reply tries {state.get('reply_attempt')}): {state['reply'][:300]}")
        if state.get("finished"):
            break
        if i > 30: print("!! did not finish"); break
    v = state["verdict"]
    print(f"\nDONE in {time.time()-t0:.0f}s, {v['questions_asked']} items, stop: {v['stop_reason']}")
    print("primary:", v["primary"]["id"], v["primary"]["probability"], "| co:", (v["co_travelling"] or {}).get("id"))
    print("against leader:", [(a["evidence_id"], a["ratio"]) for a in v["ach"]["against_leader"]])
    print("narration tries:", state.get("narration_attempt"), "findings:", state.get("narration_findings"))
    print("\nFINAL:\n" + state["reply"])

asyncio.run(main())
