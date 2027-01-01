# PvE campaign — content design proposal

**Status:** content design only. No campaign map, encounter loader, enemy AI profiles, reward tables, boss logic or save integration is implemented. This proposal is not a claim that any stage is playable.

## Campaign structure

The first campaign is a linear, offline sequence of chapters. Each chapter teaches one combat idea, then tests it in a boss encounter. The first content pass should be small enough to balance thoroughly before adding more chapters.

| Chapter | Theme | Teaching focus | Boss concept |
|---|---|---|---|
| 1. Greenwake | Overgrown ruins | Basic attacks, target priority, healing | Rootbound Guardian |
| 2. Emberfall | Volcanic foundry | Shields, burn and defensive timing | Furnace Colossus |
| 3. Shiverdeep | Frozen observatory | Speed order, freeze and stun counterplay | The Pale Warden |

Each chapter is proposed to contain:
- A short introduction encounter.
- Two standard encounters with different enemy compositions.
- One encounter that combines the chapter's mechanics.
- One boss encounter.
- A chapter completion reward and a clear next-step preview.

## Encounter composition principles

- Standard encounters use five enemy slots to match the intended five-versus-five format.
- Do not fill every encounter with five damage dealers. Mix attacker, defender, support and control roles.
- Reuse a small set of readable enemy archetypes with different stat budgets before adding many unique mechanics.
- Introduce only one unfamiliar mechanic at a time in early encounters.
- The player should be able to inspect enemy role and visible status before choosing an action.
- Avoid encounters that require one exact starter creature to win.

## Enemy archetypes

| Archetype | Behavior | Counterplay |
|---|---|---|
| Striker | Focuses a vulnerable ally | Defend, shield or remove it quickly |
| Bulwark | Protects itself or a nearby ally | Switch targets or use sustained damage |
| Medic | Restores the most wounded enemy | Prioritize or interrupt the support unit |
| Hexer | Applies a limited damage-over-time effect | Heal, defend or defeat it before repeated casts |
| Disruptor | Applies a one-turn control effect | Track turn order and avoid control chains |

These are design roles, not implemented AI behaviors. The current prototype AI's lowest-HP targeting is not yet a substitute for these archetypes.

## Boss encounter rules

Every boss needs:
- A distinct visual identity and readable role.
- A telegraphed special action shown before it resolves.
- A clear response window, such as defend, shield, heal, or focus a support add.
- A limited number of control-resistant turns or explicit diminishing returns, so freeze and stun cannot lock the encounter indefinitely.
- A phase transition that changes priorities, not merely a large HP increase.
- A retry path that does not remove previously earned XP, currency or equipment.

### Boss concepts

**Rootbound Guardian — Chapter 1**
- Role: defender/support.
- Telegraph: roots mark one lane before a heavy strike.
- Response: defend the marked ally or remove the small healer supporting the boss.
- Phase change: at low HP, the boss protects itself less and summons a support unit.

**Furnace Colossus — Chapter 2**
- Role: slow heavy attacker.
- Telegraph: begins charging a furnace blast one turn before release.
- Response: use Defend or BRUM's shield; the attack should be survivable when answered correctly.
- Phase change: periodically applies a short burn hazard, with a clear duration indicator.

**The Pale Warden — Chapter 3**
- Role: control specialist.
- Telegraph: marks the next unit in the turn order for a freeze attempt.
- Response: plan around the shared speed queue and remove the Warden's support.
- Phase change: gains a temporary shield but does not chain-control the same creature indefinitely.

## Difficulty and fairness

Difficulty should be tuned through:
1. Enemy role combinations.
2. Stat budgets and speed order.
3. Frequency and clarity of special actions.
4. Player access to counterplay.
5. Reward pacing and expected party level.

Do not scale every enemy stat by the same multiplier. Bosses should test learned mechanics, not invalidate them with unavoidable control or opaque damage spikes.

## Reward proposal

- Show XP and soft-currency rewards before the encounter.
- Grant the main reward once after a victory result is committed.
- A defeat may grant a small participation XP amount, but no first-clear reward.
- Chapter completion grants a guaranteed progression item, not a random paid roll.
- Replaying a completed stage may grant ordinary XP/currency but must not repeat its one-time completion reward.

Exact amounts belong in a later balance table after the XP curve and encounter pacing are tested.

## Acceptance criteria

1. Every encounter has a documented enemy lineup, intended player level range and teaching objective.
2. Every boss special has a telegraph, response window and understandable effect.
3. No encounter depends on an unimplemented or unannounced mechanic.
4. A player can retry without losing previously earned progression.
5. First-clear rewards cannot be claimed twice.
6. Early campaign encounters remain beatable with different combinations of the five starter creatures.
7. Chapter completion, unlock state and reward claims are covered by save/load tests before release.

## Out of scope

Procedural endless dungeons, online co-op, PvP ladders, live events and monetized random rewards are excluded from the first campaign proposal.
