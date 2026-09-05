"""The conversation graph. Wiring only; behaviour lives in nodes.py."""
from __future__ import annotations

from langgraph.graph import END, StateGraph

from . import nodes
from .state import ChatState


def build():
    g = StateGraph(ChatState)
    g.add_node("ingest", nodes.ingest)
    g.add_node("scope", nodes.scope)
    g.add_node("classify", nodes.classify)
    g.add_node("verify", nodes.verify)
    g.add_node("ground_gate", nodes.ground_gate)
    g.add_node("refine_extract", nodes.refine_extract)
    g.add_node("commit", nodes.commit)
    g.add_node("ach_update", nodes.ach_update)
    g.add_node("decide", nodes.decide)
    g.add_node("word_question", nodes.word_question)
    g.add_node("wording_gate", nodes.wording_gate)
    g.add_node("compose_reply", nodes.compose_reply)
    g.add_node("reply_gate", nodes.reply_gate)
    g.add_node("conclude", nodes.conclude)
    g.add_node("narrate", nodes.narrate)
    g.add_node("narration_gate", nodes.narration_gate)
    g.add_node("persist", nodes.persist)

    g.set_entry_point("ingest")
    g.add_edge("ingest", "scope")
    g.add_conditional_edges("scope", nodes.fan_out, ["classify", "verify"])
    g.add_edge("classify", "verify")
    g.add_edge("verify", "ground_gate")
    g.add_conditional_edges("ground_gate", nodes.after_ground, {"refine_extract": "refine_extract", "commit": "commit"})
    g.add_edge("refine_extract", "ground_gate")
    g.add_edge("commit", "ach_update")
    g.add_edge("ach_update", "decide")
    g.add_conditional_edges("decide", nodes.after_decide, {"conclude": "conclude", "word_question": "word_question"})
    g.add_edge("word_question", "wording_gate")
    g.add_conditional_edges("wording_gate", nodes.after_wording, {"compose_reply": "compose_reply", "word_question": "word_question"})
    g.add_edge("compose_reply", "reply_gate")
    g.add_conditional_edges("reply_gate", nodes.after_reply, {"persist": "persist", "compose_reply": "compose_reply"})
    g.add_edge("conclude", "narrate")
    g.add_edge("narrate", "narration_gate")
    g.add_conditional_edges("narration_gate", nodes.after_narration, {"persist": "persist", "narrate": "narrate"})
    g.add_edge("persist", END)
    return g.compile()


conversation = build()
