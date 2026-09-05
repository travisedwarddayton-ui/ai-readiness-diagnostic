"""Register this service's tables in the shared RealtimeData catalogue.

The catalogue is read before any lakehouse query, so a table missing from it is
a table nobody finds. Structure is introspected live from Lance; semantics are
curated in MODEL below so they cannot drift from the tables they describe.

Non destructive by construction: this is a `merge_insert` keyed on `entity`, so
it upserts only the rdx_ rows and leaves every other service's rows untouched.
The sibling ask service writes its own rows the same way, and neither clobbers
the other.

    .venv/bin/python etl/catalog.py
"""

from __future__ import annotations

import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import lancedb

from app.config import settings

CATALOG = "re_catalog"

MODEL = {
    "rdx_sessions": {
        "layer": "1-fact",
        "grain": "one row per completed readiness diagnostic",
        "role": "The spine. rdx_answers hangs off session_id.",
        "answers": (
            "Which root causes real companies actually land on, how confident the "
            "engine was, what the symptoms cost them, and how many questions it took."
        ),
        "gotchas": (
            "posterior_json holds the full ranked posterior, not just the winner: it is "
            "there so the authored priors can be recalibrated from real completions, "
            "which is the point of collecting this at all. ip_hash is a salted SHA256 "
            "truncated to 32 chars and cannot be joined back to a person. Rows only "
            "appear for FINISHED diagnostics, so this undercounts visitors who dropped."
        ),
    },
    "rdx_answers": {
        "layer": "2-detail",
        "grain": "one row per question answered, ordered by seq",
        "role": "What was asked and what state the answer resolved to.",
        "answers": (
            "Which questions carry the diagnosis in practice, which get abstained on "
            "most, and whether people click or type."
        ),
        "gotchas": (
            "Verbatim answer text is deliberately NOT stored, only the discrete state, "
            "because free text is where a visitor accidentally names a client or a "
            "colleague. answered_free_text records only that they typed rather than "
            "clicked. state_id 'unknown' means an abstention, which moved the posterior "
            "by nothing and is a finding rather than missing data."
        ),
    },
    "rdx_chat_turns": {
        "layer": "2-detail",
        "grain": "one row per assistant turn of the ACH diagnosis conversation, ordered by seq",
        "role": "The conversation channel of the same diagnostic: what the assistant said and which evidence each turn produced.",
        "answers": (
            "How many turns a conversation takes, how much evidence free text yields per "
            "turn versus the form, and where people stop."
        ),
        "gotchas": (
            "The visitor's own words are NOT stored, same rule as rdx_answers; only the "
            "assistant text and the evidence ids committed that turn (evidence_ids_json). "
            "A conversation session ALSO has its rdx_sessions and rdx_answers rows "
            "(written at the verdict), joined on session_id; rows here exist only for "
            "finished conversations. The homepage box has used this channel since "
            "2026-09-05; the /diagnostic form does not write here."
        ),
    },
}


def main() -> None:
    db = lancedb.connect(settings.lakehouse_uri)
    existing = set(db.table_names(limit=1000)) if 'limit' in db.table_names.__code__.co_varnames else set(db.table_names())

    rows = []
    for name, meta in MODEL.items():
        if name not in existing:
            print(f"skip {name}: not created yet")
            continue
        t = db.open_table(name)
        rows.append({
            "entity": name,
            "layer": meta["layer"],
            "status": "built",
            "implemented_by": f"{settings.lakehouse_uri}/{name}.lance",
            "grain": meta["grain"],
            "role": meta["role"],
            "answers": meta["answers"],
            "gotchas": meta["gotchas"],
            "row_count": t.count_rows(),
        })

    if not rows:
        print("nothing to register")
        return

    if CATALOG in existing:
        cat = db.open_table(CATALOG)
        (cat.merge_insert("entity")
            .when_matched_update_all()
            .when_not_matched_insert_all()
            .execute(rows))
    else:
        db.create_table(CATALOG, rows)

    total = db.open_table(CATALOG).count_rows()
    print(f"registered {len(rows)} entities; {CATALOG} now holds {total}")


if __name__ == "__main__":
    main()
