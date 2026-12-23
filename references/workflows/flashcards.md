# Flashcards Workflow

Create cards from verified lesson claims, recurring misconceptions, or decisions worth retrieving. Follow `references/output-contract.md` and use stable card/topic/source IDs.

During review, show one front, collect an answer, judge correctness, reveal the back, then collect confidence. Record each card right after its answer with `card` of `scripts/tutor.py` (`references/state-contract.md`, *Recording commands*); it schedules the next review from objective correctness and the spacing policy of the study. Confidence informs difficulty but cannot turn a wrong answer into a correct one.

`.ai-tutor/cards.json` is the canonical registry. Create a card, change its text, or suspend it there, never its schedule; then run the explicit projection sync when the readable deck should change. A card response becomes learning evidence only when it independently satisfies an evidence task defined for the topic. Objective correctness and learner confidence remain separate fields.
