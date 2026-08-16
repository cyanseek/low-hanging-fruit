# Scientific claim policy

Low-Hanging Fruit helps choose and inspect research opportunities. It does not
turn model output into a scientific result by declaration.

## Three independent gates

Every material result is evaluated along separate axes:

1. **Correctness:** the proof, certificate, construction, program result, or
   experiment withstands an appropriate check.
2. **Statement match:** the artifact answers the exact canonical question,
   including its definitions, quantifiers, assumptions, and exclusions.
3. **Novelty:** a current literature and prior-art review finds no equivalent or
   stronger existing result.

Passing one gate does not imply passing the others. A mechanically valid
certificate can answer the wrong variant; a correct result can already be known.

## Allowed status language

Use the narrowest supported status:

- `unverified`
- `sanity_checked`
- `mechanically_verified`
- `independently_reproduced`
- `statement_matched`
- `novelty_review_pending`
- `expert_review_pending`
- `rejected`

“Candidate” and “initial checks passed” are suitable human-language summaries.
LHF Rank must always be described as a prioritization heuristic, never as a
success probability or scientific confidence score.

## Restricted terms

Use **proved** or **disproved** only when the complete statement and proof or
counterexample have been checked at a level appropriate to the field. Use
**solved** only after correctness and statement match are established and the
relevant research community's status conventions are satisfied. Use **first**,
**novel**, or **discovery** only after a documented, current prior-art review;
training-data independence must not be asserted when it cannot be established.

The software never publishes or contacts third parties on the user's behalf.
Public scientific communication requires explicit human authorization and must
carry the unresolved gates and limitations.

## Corrections

If evidence contradicts a report, preserve the original run, create a new
verification record, change the status conservatively, and link the correction.
Do not silently rewrite evidence history.
