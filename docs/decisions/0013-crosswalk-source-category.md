# ADR 0013 — Crosswalk keyed on scientific name and source category

Date: November 22, 2026. Status: implemented and measured against seven references; publication remains blocked.

## Decision

The historical EBD crosswalk is keyed on the pair (source scientific name, source `CATEGORY`), not on the scientific name alone. Decisions are explicit per pair: exact scientific-name agreement with the pinned eBird authority is accepted; an infraspecific pair rolls to an exactly matching species parent; species-group (`spuh`), slash and hybrid categories stay unresolved with no inferred detection; a domestic/feral category is accepted only when the source reports that name in no other category, and is excluded when a species-level category of the same name exists.

## Evidence

Two measured facts decided this rather than assumption. Rock Pigeon is delivered in Indiana only as a domestic-category concept, and the public county barchart publishes its species row, so a blanket domestic exclusion would delete a real published signal. Mallard is delivered as both `species` and `domestic`; counting both inflated exactly 29 frequency cells and keying on the category removed all of them. After the change, 23,657 of 23,657 comparable frequency cells across 99 species agree with the owner-supplied references at 7-decimal precision.

## Consequences

The detection population is now reproducible from the crosswalk alone, and a name-keyed ambiguity cannot silently merge or drop a published species row. Crosswalk files require a `source_category` column and the engine requires `CATEGORY` in the observation table; older synthetic fixtures were updated. Every crosswalk row records the source category and a rationale, so a reviewer can see why a pair was accepted, held or excluded. Raw observations, the crosswalk body and its per-name evidence stay private; only aggregate decision counts are published.

This does not authorize publication. Denomination parity, the approval grant and public-use permission remain separate gates documented in [the Phase Eight continuation](../phase-eight-continuation.md#delivered-ebdsed-pair--measured-processing-november-22-2026).
