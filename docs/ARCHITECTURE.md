# Architecture

## The split that defines the product

The graph diagnoses. The language model converses. If the model chose the next
question it would choose confirmatory ones, which is the exact failure Heuer
wrote the book about, and building it into a tool sold as bias resistant would
be self defeating.

    deterministic (engine/)                  model (app/)
    ---------------------------------------  --------------------------------
    which question to ask next               how to word it
    what an answer implies                   which option an answer means
    when to stop
    ranking, sensitivity, cost value

`engine/` has no dependency on `app/` and never imports an LLM client. It can be
driven headless with scripted answers, which is how the scenario tests run.

## The engine is domain agnostic

It takes a hypothesis set and an evidence catalogue and returns a ranked
posterior with a sensitivity report. AI readiness is `catalogues/ai_readiness_v1.yaml`.
Architecture forensics, technical due diligence and client research are other
catalogues against the same code.

## Method

Analysis of Competing Hypotheses, Heuer, *Psychology of Intelligence Analysis*
(CSI 1999) ch. 8. US Government work, so it can be cited by name in a client
report.

Classic ACH is retrospective: the analyst already holds the evidence, and
diagnosticity is bookkeeping used to discard the useless. Here evidence is
acquired one question at a time against a finite budget of the visitor's
patience, so diagnosticity becomes the rule for choosing the next action.
Selection is expected information gain over the posterior. That is the step
Heuer did not need, and it is why a fourteen question interview beats a sixty
item form.

Steps 1 to 4 are authoring time and live in the catalogue. Steps 5 to 8 run at
interview time in `engine/controller.py` and `engine/sensitivity.py`.

## Valuation

Cost value only, from Laney, *Infonomics* (Routledge 2018). Of the six models,
only cost value survives a free self reported interview, and only inverted: not
what the information is worth, but what is already being spent because it is
defective. Performance and economic value need the client's actual figures and
belong behind the paid boundary. Intrinsic and business value are non financial
indexes, redundant with the diagnosis itself. Market value is irrelevant to a
company that is not a data broker. See `engine/cvi.py`.

Every input is a band, so the output is a band by construction. There is no
arithmetic path to a single confident figure. Nothing anywhere converts currency.

## The eight hard rules

1. **Idempotency.** The posterior is a pure function of the observation log.
   Replay is exact, order does not matter, a session resumes from any point, and
   lakehouse writes are keyed on a content hash. Tested.
2. **Scalability.** Stateless engine; session state is a list of small dicts.
   The binding constraint is the single 4090, so concurrency is capped and rate
   limits are per client. A clicked option costs no model call at all.
3. **Modularity.** Catalogue is data. The model is one adapter behind `chat()`.
   `engine/` and `app/` are separable.
4. **LangGraph first.** `app/graph.py` is the imperative API with two model
   tasks that fail independently, and deterministic work between them.
5. **No bandaids.** The YAML boolean trap is fixed by a loader guard that
   rejects the whole class, not by quoting one id. Correlated evidence is
   corrected in the likelihoods, not special cased in the update.
6. **Security.** Sessions are unguessable and isolated. Free text answers are
   never persisted, only the discrete state. IPs are salted and hashed. The
   likelihood matrix is never served to a browser.
7. **Operationalisation.** systemd user unit with Restart=always, `/health`
   reporting whether the 4090 is actually serving.
8. **Microservice.** One HTTP contract, four endpoints. The page and the service
   deploy independently.

## Failure posture

- Elicitation fails closed to the authored question. The rewrite is a courtesy.
- Interpretation fails closed to the item's unknown state, which moves the
  posterior by nothing.
- A completed diagnostic is a lead, so the lakehouse write comes first and a
  failure is a 503. A cheerful 200 over a lost lead is how the sibling service
  ended up with zero rows for three weeks.
