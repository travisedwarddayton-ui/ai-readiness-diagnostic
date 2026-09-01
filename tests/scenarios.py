"""Planted cause scenarios used to check the catalogue recovers what was put in.

These are synthetic and prove only that the arithmetic works end to end. They
are NOT calibration. Calibration is the backtest against six engagements
already delivered, which is the gate before this is shown to a prospect.
"""

VALUATION = {
    "people_affected": "3_6",
    "hours_lost": "2_5",
    "salary_band": "35000_55000",
    "workaround_spend": "5000_20000",
}

SCENARIOS = {
    "tool_before_problem": {
        "tool_or_problem_first": "tool", "business_case_before_buying": "none",
        "current_cost_known": "estimated", "decision_owner": "named_person",
        "go_no_go": "informal", "number_dispute": "hours",
        "where_information_lives": "few_systems", "find_without_asking": "sometimes",
        "review_blocked": "no_review", "maintainer": "with_difficulty",
        "process_written_down": "happy_path", "entity_conflict": "some",
        "how_long_running": "three_to_six", "owner_has_time": "on_top",
        "data_flow_written": "known_informally", "exception_rate": "about_half",
        "reverted_to_spreadsheets": "some", "rework_visible": "occasionally",
    },
    "no_baseline": {
        "current_cost_known": "no", "go_no_go": "none",
        "business_case_before_buying": "none", "how_long_running": "over_six",
        "tool_or_problem_first": "problem", "decision_owner": "named_person",
        "number_dispute": "hours", "where_information_lives": "one_system",
        "find_without_asking": "yes", "review_blocked": "passed",
        "maintainer": "yes_team", "process_written_down": "documented",
        "entity_conflict": "no", "owner_has_time": "allocated",
        "data_flow_written": "written", "exception_rate": "most",
        "reverted_to_spreadsheets": "no", "rework_visible": "no",
    },
    "no_decision_owner": {
        "decision_owner": "nobody", "owner_has_time": "nobody",
        "go_no_go": "none", "how_long_running": "over_six",
        "current_cost_known": "estimated", "tool_or_problem_first": "problem",
        "business_case_before_buying": "costed", "number_dispute": "minutes",
        "where_information_lives": "one_system", "find_without_asking": "yes",
        "review_blocked": "passed", "maintainer": "yes_team",
        "process_written_down": "documented", "entity_conflict": "no",
        "data_flow_written": "written", "exception_rate": "most",
        "reverted_to_spreadsheets": "no", "rework_visible": "no",
    },
    "definitions_disagree": {
        "number_dispute": "never", "entity_conflict": "yes", "rework_visible": "routinely",
        "where_information_lives": "few_systems", "find_without_asking": "sometimes",
        "decision_owner": "named_person", "go_no_go": "written",
        "current_cost_known": "measured", "tool_or_problem_first": "problem",
        "business_case_before_buying": "costed", "maintainer": "yes_team",
        "process_written_down": "documented", "review_blocked": "passed",
        "how_long_running": "under_three", "owner_has_time": "allocated",
        "data_flow_written": "written", "exception_rate": "most",
        "reverted_to_spreadsheets": "no",
    },
    "governance_blocks": {
        "review_blocked": "blocked", "data_flow_written": "no",
        "how_long_running": "over_six", "decision_owner": "named_person",
        "go_no_go": "written", "current_cost_known": "measured",
        "number_dispute": "minutes", "entity_conflict": "no",
        "where_information_lives": "one_system", "find_without_asking": "yes",
        "maintainer": "yes_team", "process_written_down": "documented",
        "tool_or_problem_first": "problem", "business_case_before_buying": "costed",
        "owner_has_time": "allocated", "exception_rate": "most",
        "reverted_to_spreadsheets": "no", "rework_visible": "no",
    },
    "process_not_instrumented": {
        "where_information_lives": "heads_and_paper", "process_written_down": "no",
        "exception_rate": "few", "reverted_to_spreadsheets": "mostly",
        "decision_owner": "named_person", "go_no_go": "informal",
        "current_cost_known": "estimated", "number_dispute": "hours",
        "entity_conflict": "some", "find_without_asking": "no",
        "review_blocked": "no_review", "maintainer": "with_difficulty",
        "tool_or_problem_first": "together", "business_case_before_buying": "directional",
        "how_long_running": "three_to_six", "owner_has_time": "on_top",
        "data_flow_written": "known_informally", "rework_visible": "occasionally",
    },
    "no_operating_model": {
        "maintainer": "no", "owner_has_time": "nobody",
        "reverted_to_spreadsheets": "mostly", "find_without_asking": "no",
        "decision_owner": "named_person", "go_no_go": "written",
        "current_cost_known": "measured", "number_dispute": "minutes",
        "entity_conflict": "no", "where_information_lives": "one_system",
        "process_written_down": "documented", "tool_or_problem_first": "problem",
        "business_case_before_buying": "costed", "review_blocked": "passed",
        "how_long_running": "three_to_six", "data_flow_written": "written",
        "exception_rate": "most", "rework_visible": "no",
    },
    "data_not_retrievable": {
        "where_information_lives": "drives_inboxes", "find_without_asking": "no",
        "number_dispute": "days", "rework_visible": "routinely",
        "entity_conflict": "some", "decision_owner": "named_person",
        "go_no_go": "written", "current_cost_known": "estimated",
        "maintainer": "with_difficulty", "process_written_down": "documented",
        "tool_or_problem_first": "problem", "business_case_before_buying": "costed",
        "review_blocked": "no_review", "how_long_running": "three_to_six",
        "owner_has_time": "allocated", "data_flow_written": "known_informally",
        "exception_rate": "most", "reverted_to_spreadsheets": "no",
    },
}
