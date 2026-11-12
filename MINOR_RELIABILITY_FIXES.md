# Minor reliability fixes

1. Optional diversification can no longer discard a verified plan. The original
   candidate is independently copied and retained if repair raises, mutates input,
   returns unsafe/incomplete data, or returns a valid but worse-scoring plan.
   Repair failure is disclosed without exposing exception/debug details. The trace
   now records the warnings of the candidate actually retained after repair.
2. A successful generation, next-week generation, Preferences generation, swap or
   day edit clears obsolete planning feedback. An unread previous failure or old
   "restore day, then regenerate" instruction cannot contradict the latest result.
   Failures also replace the opposite stale error channel before showing a new one.
3. The closest-plan banner no longer claims "latest options" when saved preferences
   differ from the displayed calendar. The older-plan notice remains visible.
4. Daily calorie differences and protein shortfalls are null when meals eaten
   elsewhere make that day's full nutrition unknown. Planned nutrient amounts are
   retained, and completely planned days still get numerical comparisons.
5. Legacy plans without preference signatures now compare saved diet, preparation
   and kitchen/lifestyle fields too. This fixes missed diet/equipment changes while
   preserving history. Fields never recorded in an older plan cannot be reconstructed.

Validation: 15 new checks passed across the focused regression run and the final
message-state check; 18 existing generation/Preferences cases and 44 DOM tests also
passed. No paid AI calls were made. The full Python suite and real-browser workflows
were not rerun for this small follow-up. No environment or schema changes are needed.
The cumulative bundle includes all previous updates; already-installed commits are
recognized by Git. Nothing has been pushed by this update.
