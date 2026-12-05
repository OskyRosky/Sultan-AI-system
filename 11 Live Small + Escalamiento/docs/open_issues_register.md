# 11 Live Small + Escalamiento — Open Issues Register

- Component: 11.0
- Created: 2026-12-05 (America/Costa_Rica), execution Block 1
- Revised: 2026-12-05 (America/Costa_Rica), execution Block 2 (rev 0.2); execution Block 3 (rev 0.3); execution Block 4 (rev 0.4)
- Rule: an open issue is never resolved by assumption. Contracts that depend on
  an open issue state the question and cite this register. An unresolved item
  is a blocking state, never a pass.

Columns: "Source finding" is what the sources say. "Proposal" is the executor's
recommendation and has no authority until the orchestrators decide.
"Needed by" is the latest point at which a decision or formal disposition is
required. "Disposition in Block 2 contracts" states how each issue is handled
in `01`–`03`. "Affects" states whether the issue affects document completion,
future activation, or neither.

## 1. Register

| ID | Issue | Source finding | Proposal | Needed by | Disposition in Block 2 contracts | Affects |
|---|---|---|---|---|---|---|
| OI-01 | Live-small capital discrepancy | Blueprint §5 Fase 5: live with minimum capital, at most 5–10% of total capital. Memo §2 and §7.1: $1,500 real (37.5% of the ~$4,000 total stated in Memo §1–§2). | Record both. Blueprint §3.2 (Capa 0) and §4 make the mandate the governing source for limits and capital scaling, so Stage 11 cites the Memo values as the documented limit and records the Blueprint figure as a conflicting statement. Neither document is modified. | Owner decision or formal disposition before Stage 11 acceptance (end of Block 4); must be visible in the 11.3 capital section. | Recorded side by side in `03` §4.1–§4.3; no value selected. Open. | Future activation (capital deployment); formal disposition before Stage 11 acceptance |
| OI-02 | Paper PnL window | Memo §7.2: minimum 4 weeks of paper with documented positive PnL. Blueprint §7: minimum 4 weeks of paper with documented daily PnL. `09/docs/05`: "4 weeks with positive PnL"; flag `positive_pnl_4_weeks`. No source says "consecutive", or whether positivity is cumulative or per week. | Record as undefined; V2 must define the measurement before evaluation. | Carried forward; stated as open in 11.2. | Stated as undefined in `02` §3.1 (M1 note); exact Memo wording quoted. Open. | Future activation (T1 evaluation) |
| OI-03 | Backtest/paper gap metric | Memo §7.2 and Blueprint §7: gap/difference < 20%. Metric, reference periods and method are not defined; `09/docs/05` lists the comparison methodology as required V2 evidence and a V2 schema gap. | Record as undefined. | Carried forward; open in 11.2. | Stated as undefined in `02` §3.1 and §3.3. Open. | Future activation (T1 evaluation) |
| OI-04 | Paper MDD basis | Memo §7.2: paper MDD < 15%. Basis (notional $1,500 per Memo §2) and window are not stated. `10/docs/02` §3.2 separates it from the 20% system drawdown. | Record as undefined; keep the separation. | Carried forward; open in 11.2. | Stated as undefined in `02` §3.1. Open. | Future activation (T1 evaluation) |
| OI-05 | Kill-switch test definition | Memo §7.2: kill-switch tested and working. Blueprint §7: kill-switch tested; blocking on kill-switch failure. No test protocol exists; `09/docs/05` lists kill-switch test evidence as a V2 schema gap. | Record as undefined. | Carried forward; open in 11.2 and 11.4. | Stated as undefined in `02` §3.1; carried to 11.4 (Block 3). Open. | Future activation (T1 evaluation); must be restated in 11.4 |
| OI-06 | Scaling gate definition | Memo §2: live-small positive for 8 consecutive weeks. Memo §7.2: minimum 8 weeks with positive metrics; no circuit-breaker activation without diagnosis. Blueprint §7: 8 weeks of profitable live-small, live metrics match or exceed paper, no risk-control breaches, no documented execution anomalies. "Positive metrics" and "profitable" are not defined. | Record all conditions; treat them as cumulative only if the orchestrators confirm. | Carried forward; open in 11.2. | Memo §2.1, §2.2 and §7.2 and Blueprint §7 quoted separately in `02` §4; internal Memo inconsistency recorded. Open. | Future activation (T2 evaluation) |
| OI-07 | Scaling increments | Memo: up to $3,000. Blueprint §4: gradual scaling with observation periods. No step size or observation period is stated. | Record as undefined; no increments are proposed. | Carried forward; open in 11.3. | Recorded in `02` §4.3 and `03` §4.2. Open. | Future activation (scaling) |
| OI-08 | Per-trade limit revisions | Memo §5.1: 1% → 1.5% after 8 documented positive weeks (live-small); 1.5% → 2% if the previous 3 months justify it (live-scaled). Criteria undefined. Memo §10 requires a new mandate version for daily, weekly or drawdown limit changes; per-trade limits are not listed. Risk policy prohibits automatic limit changes. | Record; any revision is manual, governed and outside V1. | Carried forward; open in 11.3. | Recorded in `03` §5.1 and §5.4. Open. | Future activation (limit revisions) |
| OI-09 | Absolute vs percentage limits | Memo §5.1–§5.2 state absolute amounts computed on $1,500 ($15, $300, $900). Under live-scaled (up to $3,000) the percentage and the absolute amount diverge. | Record; cite percentages as the rule and absolute amounts as live-small illustrations only if the orchestrators agree. | Before any future live-scaled activation. Not a prerequisite for the documentary contracts. | Percentages and dollar figures recorded with source and basis in `03` §5 and §6; precedence in live-scaled left open. | Future activation (live-scaled limits) |
| OI-10 | Downgrade, rollback and reactivation | Memo §7.2 and Blueprint §7 define automatic deactivation; Memo §10 requires formal review after a drawdown or kill-switch activation. No source defines live-scaled → live-small downgrade or re-promotion after reactivation. | Record as undefined; 11.4 documents only what sources state plus the "missing means blocked" rule. | Carried forward; open in 11.4. | Not addressed in Block 2; scheduled for 11.4 (Block 3). | Document completion of 11.4; future activation |
| OI-11 | Governance-state terminology | `live_trading_status = not_allowed` in `09/docs/99_paper_trading_closure.md` L18, `99 History/MASTER_STATUS.md` §7 and the Stage 10 closure; `live_trading_status = blocked` throughout Stage 08 (e.g. `08/docs/12_risk_decision_engine.md` L54). `08/docs/02_risk_handoff_package_validator.md` L112 defines the field as source-declared status. No identifier exists for the live-small → live-scaled gate. `09/docs/05` declares `handoff_to_10 = blocked`, superseded by `handoff_to_10 = documentary_only` in the 09 closure. | Keep both values attributed to their owners (both are blocking). Decide whether a scaling-gate identifier (e.g. `live_small_to_live_scaled_ready = false`) is needed. | Before V2 defines evaluation outputs. Not a prerequisite for the documentary contracts. | `blocked` (08) and `not_allowed` (09) preserved in their source contracts, both blocking (`01` §6, §7). No identifier introduced; T2 recorded in prose (`02` §4). Open only for whether V2 needs a T2 identifier. | Future activation (V2 schema) |
| OI-12 | D8, Stage 11 record | `99 History/11 Live Small + Escalamiento.md` §12 "Activation condition" (L139 in rev 1.2, L157 in rev 1.3): human authorization necessary but NOT sufficient. §14 (L154 in rev 1.2, L172 in rev 1.3): explicit human authorization declared as the only unlock path. V1/V2 boundary §13 states the first. Handed to Stage 11 by `10/docs/99_dashboard_monitoring_closure.md`. | Correct §14 of the record to match boundary §13, preserving the original wording in its revision history. Not applied in Block 1. The charter (§5.2) already follows boundary §13. | Owner authorization; before Stage 11 acceptance. | Scheduled for the Block 4 closeout. | Document completion (history record); Stage 11 acceptance |
| OI-13 | Missing tracking document | `99 History/V1_STAGE_STATUS_AND_CLOSURE_PLAN.md` does not exist anywhere in the repository; the Stage 11 master prompt lists it "if available". | Either create it during the global V1 Closure Package or drop it from the requirements. | Owner decision; does not block Stage 11. | Unchanged. | Neither; global V1 tracking |
| OI-14 | Memo file identity | The repository holds `01 Blueprint + Memo/Investment_Memo_Trading.docx`; its text states "Versión 1.1". Equivalence with `Investment_Memo_Trading_v1.1.docx` in the claude.ai Project was not verified. | Verify by checksum or text comparison when convenient. | Before Stage 11 acceptance. | Unchanged; not verified in Block 2. | Source validity; Stage 11 acceptance |
| OI-15 | Leverage wording | Memo §5.2: leverage 1x, no leverage until Fase 5 and completed validation. Memo §10: adding leverage requires a new mandate version. `01_investment_memo.md`: no leverage until an explicit policy exists. | Stage 11 states leverage 1x and records that any change needs a new mandate version. | Carried forward; open in 11.3. | Recorded in `03` §5.2 and §5.4. Open. | Future activation |
| OI-16 | Blueprint §7 vs Memo §7.2 gate sets | Paper → live-small: the Memo adds positive PnL, 20 trades and paper MDD < 15%; the Blueprint adds Risk Engine validated and audit log working. Deactivation: the Memo states drawdown > 20% and slippage > 2x estimate; the Blueprint states drawdown > mandate limit and slippage consistently above estimate. | Treat the gate as the union of both sources (every condition from either source must hold), pending confirmation. | Before any future evaluation of T1 or T2. Not a prerequisite for the documentary contracts. | Blueprint §7 and Memo §7.2 mapped separately with matching, source-specific and conflicting items (`02` §3.3, §4.3), including the undefined "no probado en vivo" (BX3). Combination policy open. | Future activation (T1 and T2 evaluation) |
| OI-17 | Tracking updates outside Stage 11 | The Block 1 assignment has no decision log entry; `99 History/MASTER_STATUS.md` still shows Stage 11 as "next; not started". Neither file was authorized for change in Block 1. | Add a decision log entry and a MASTER_STATUS revision when authorized. | Before Stage 11 closure. | Unchanged. | Stage 11 closure |
| OI-18 | Paper notional attribution | `09 Paper Trading/docs/04_paper_environment_safety_controls.md` L144 calls the `$1,500` paper notional a "Blueprint notional capital requirement" (also listed under "Blueprint Role Of The Paper Environment", L11–L17). The figure appears in Memo §2.1, §2.2 and §7.1, not in the Blueprint. | Cite the Memo in Stage 11; leave Stage 09 unchanged (closed stage); review in the global V1 audit. | Global V1 audit. | Recorded in `03` §4.3. | Neither; documentation accuracy |
| OI-19 | Live-scaled capital basis | Memo §2.1: "Hasta $3,000 USD"; §7.1: "Hasta $3,000". Not stated whether this is total allocated capital or an addition to live-small, nor what "capital asignado" means in live-scaled. | Record as undefined. | Before any future live-scaled activation. | Recorded in `03` §4.1 and §6. Open. | Future activation |
| OI-20 | Blueprint section numbering | The Blueprint `.docx` has two sections numbered 4: "Componentes por Capa — Checklist Maestro" and "Supuestos Operativos del Sistema". | Cite §4 with its title in Stage 11 documents. | — | Applied in `00`, `02`, `03`. | Neither; citation clarity |
| OI-21 | Live-side isolation | Isolation and credential rules exist only from the paper side (`09/docs/04`); Memo §7.2 and Blueprint §2 state the principle. No source defines live-small/live-scaled separation, live credential scoping or a live startup path. | Record as undefined; carry the paper-side rules as minimum reference. | Before any future live activation. | Recorded in `03` §3. Open. | Future activation |
| OI-22 | Stage 08 coverage of Memo limits | Stage 08 holds no policy entry with Memo values; no category or template covers leverage, per-trade loss, slippage or order types (`08/docs/04`, `08/docs/09`). | Map to nearest categories; mark "None" where absent; do not create entries. | Before any future live activation (V2 Risk Engine). | Mapping in `03` §5; noted in `01` §3. Open. | Future activation |
| OI-23 | Memo commitment signature | Memo §10 "Firmas de compromiso": name and date fields are blank in the repository copy. | Record as fact; not evidence for or against authorization. | Before any future live activation. | Recorded in `02` §6. Open. | Future activation (governance) |
| OI-24 | Kill-switch, circuit-breaker and deactivation assignment | Memo §5.1: daily loss → "Cierre de todas las posiciones abiertas. Sin nuevas entradas ese día."; drawdown 20% → "Kill-switch completo". Blueprint §4 Checklist, Capa 7: "Límite de pérdida diaria con kill-switch automático" and "Drawdown máximo del sistema (circuit breaker)". Blueprint Capa 7 adds "circuit breaker por pricing anómalo" and "kill-switch total si el modelo cambia de distribución". Memo §7.2 deactivation scope unstated; Blueprint §7 "Desactivación de Estrategia". "Circuit breaker" is not defined in any source. | Record all formulations; select none. | Before any future live activation. | — (raised in Block 3; recorded in `04` §3, §4) | Future activation |
| OI-25 | Containment wording in 11.4 | `04` rev 0.1 §2 item 3 and §5 phase A stated that risk-reducing changes are "permitted without prior approval" and need "None" approval, without restricting this to future live environments. | Qualify the wording and add a V1 scope statement. | Block 4. | — (raised and resolved in Block 4; `04` rev 0.2 §2, §5, §6) | Package defect, resolved |
| OI-26 | Decision log table break | `00 Inicio/03_decision_log.md` has a blank line between the 2026-12-01 and 2026-12-02 rows (L23), so later rows do not render as part of the table. Pre-existing; outside Stage 11. | Fix in the global V1 Closure Package; not modified in Stage 11. | Global V1 audit. | — (raised in Block 4) | Neither; documentation accuracy |
| OI-27 | Blueprint footer version | The Blueprint `.docx` footer reads "Versión 1.0 \| Marzo 2026" while its title page and closing state v1.1. Observed in the repository copy (`word/footer1.xml`) and in the claude.ai Project copy. Stage 11 citations use the body text only. | Record; no effect on citations. | Global V1 audit. | — (raised in Block 4) | Neither; documentation accuracy |

## 1.1 Block 3 dispositions (`04_suspension_downgrade_rollback.md`)

| ID | Disposition in `04` | Documentary closeout | Future activation |
|---|---|---|---|
| OI-05 | Kill-switch testing stated as a future evidence requirement (`04` §8) with Memo M5, Blueprint B4/BX4 and `09/docs/04` rules; protocol, scenarios, pass criteria and record format undefined; Block 3 checks declared not to be kill-switch tests. | Satisfied: restated in 11.4 | Open: a test protocol and recorded result are required |
| OI-10 | Containment, formal review and reactivation separated (`04` §5); Memo §10 and §5.1 review requirements quoted; strategy-level downgrade mapped to `08/docs/10`; environment downgrade, capital and limit rollback, review ownership, resumption criteria and cooldown values recorded as undefined (`04` §5, §6); blocked state preserved until phase C. | Satisfied: restated in 11.4 | Open: procedures, owner and records must be defined (owner decision or revised mandate) |
| OI-21 | Live-side isolation during containment recorded as undefined (`04` §9). | No action required | Open |
| OI-22 | Extended: the `08/docs/05` kill-switch trigger taxonomy has no drawdown, loss, data-failure, slippage or regime trigger (`04` §3.4, §7); no deactivation, environment-downgrade, review or authorization record schema exists (`04` §7). | No action required | Open: V2 Risk Engine coverage required |

Threshold conflicts referenced in `04`: OI-09 (dollar basis of C-01 to C-06),
OI-16 (Memo vs Blueprint deactivation wording, C-06, C-07, C-10), OI-19
(live-scaled basis, C-02), OI-24 (kill-switch and circuit-breaker
assignment).

## 1.2 Block 4 final dispositions

Classes: "Package defect" is a defect in the Stage 11 documentary package;
"Future activation" is an unresolved requirement that must be defined before
any future live activation and does not block documentary acceptance;
"Documentation accuracy" and "Global V1" are outside the Stage 11 package.

| ID | Final disposition | Evidence | Class |
|---|---|---|---|
| OI-01 | Open. Both capital figures kept with their sources (Memo §2.1, §7.1: $1,500; Blueprint §5 Fase 5: max 5–10% of total capital). To be resolved before any future activation. | `03` §4.1–§4.3 | Future activation |
| OI-02 | Open; M1 quoted exactly, measurement undefined. | `02` §3.1 | Future activation |
| OI-03 | Open; gap metric undefined. | `02` §3.1, §3.3 | Future activation |
| OI-04 | Open; paper MDD basis undefined. | `02` §3.1 | Future activation |
| OI-05 | Open; kill-switch test protocol undefined; testing is future evidence. | `04` §8 | Future activation |
| OI-06 | Open; scaling-gate definitions undefined; Memo internal inconsistency recorded. | `02` §4 | Future activation |
| OI-07 | Open; scaling increments undefined. | `02` §4.3; `03` §4.2 | Future activation |
| OI-08 | Open; per-trade limit revision criteria undefined. | `03` §5.1, §5.4 | Future activation |
| OI-09 | Open; percentages and dollar figures recorded; live-scaled precedence undefined. | `03` §5–§6; `04` §4 | Future activation |
| OI-10 | Open; downgrade, rollback, review and reactivation procedures undefined; blocked state preserved. | `04` §5–§6 | Future activation |
| OI-11 | Resolved for the package: both values preserved in their source contracts; whether V2 needs a T2 identifier remains open. | `01` §6–§7 | Future activation (V2 schema) |
| OI-12 | Resolved: D8 corrected in `99 History/11 Live Small + Escalamiento.md` §14 (record rev 1.6), original wording preserved. | History §14 | Package defect, resolved |
| OI-13 | Closed for Stage 11: `V1_STAGE_STATUS_AND_CLOSURE_PLAN.md` does not exist; `99 History/MASTER_STATUS.md` remains the tracking reference. Whether to create it is a global V1 decision. | Repository search (11.A) | Global V1 |
| OI-14 | Resolved: content of the repository Memo and the Project Memo compared and found equivalent (§3). | §3 | Package defect, resolved |
| OI-15 | Open; leverage 1x recorded; changes need a new mandate version. | `03` §5.2, §5.4 | Future activation |
| OI-16 | Open; Memo and Blueprint mapped separately; combination policy undefined. | `02` §3.3, §4.3; `04` §3.2, §4 | Future activation |
| OI-17 | Resolved: `99 History/MASTER_STATUS.md` updated (rev 3.4) and a decision log entry added (2026-12-05). | MASTER_STATUS §4, §5, §10, §11, §13, §16, §17; decision log | Package defect, resolved |
| OI-18 | Open outside Stage 11; Stage 09 not modified. | `03` §4.3 | Documentation accuracy (global V1 audit) |
| OI-19 | Open; live-scaled capital basis undefined. | `03` §4.1, §6 | Future activation |
| OI-20 | Resolved for the package: Stage 11 cites both §4 sections by title. | `00`, `02`, `03`, `04` | Documentation accuracy |
| OI-21 | Open; live-side isolation undefined. | `03` §3; `04` §9 | Future activation |
| OI-22 | Open; Stage 08 lacks policy entries, market kill-switch triggers and several categories. | `01` §3; `03` §5; `04` §3.4, §7 | Future activation |
| OI-23 | Open; Memo signature fields blank (confirmed in both the repository and Project copies). | `02` §6; §3 | Future activation (governance) |
| OI-24 | Open; kill-switch and circuit-breaker assignment differs between sources. | `04` §3, §4 | Future activation |
| OI-25 | Resolved in Block 4. | `04` rev 0.2 | Package defect, resolved |
| OI-26 | Open outside Stage 11. | Decision log L23 | Documentation accuracy (global V1 audit) |
| OI-27 | Open outside Stage 11; no effect on citations. | §3 | Documentation accuracy (global V1 audit) |

Summary: no package defect remains open. Eighteen issues remain open as
future activation requirements (OI-01 to OI-11, OI-15, OI-16, OI-19, OI-21 to
OI-24); none blocks documentary acceptance.

## 2. Status summary

Status after execution Block 4 (rev 0.4). Final dispositions are in §1.2.
The rev 0.3 summary is preserved in §2.3 and the rev 0.2 summary in §2.2.

- Package defects: none open (OI-12, OI-14, OI-17, OI-25 resolved in Block 4).
- Future activation requirements: open and carried forward; none blocks
  documentary acceptance.
- Outside the Stage 11 package: OI-13 (global V1), OI-18, OI-26, OI-27
  (global V1 audit).

## 2.1 Correction to revision 0.1

Revision 0.1 framed OI-09, OI-11 and OI-16 as prerequisites to writing the
documentary contracts. That framing was incorrect: the contracts record the
open questions without resolving them. Original wording, preserved:

- OI-09 "Needed by": "Owner decision before 11.3 is written."
- OI-11 "Needed by": "Owner decision before 11.1 is written."
- OI-16 "Needed by": "Owner confirmation before 11.2 is written."
- §2: "Decisions recommended before the components that use them: OI-11
  (11.1), OI-16 (11.2), OI-09 (11.3)."

## 2.2 Status summary as of revision 0.2 (preserved)

Affects document completion (must be stated or handled in a later block):

- OI-05 and OI-10: restate in 11.4 (Block 3).
- OI-12 (D8): Block 4 closeout.
- OI-14 and OI-17: before Stage 11 acceptance or closure.

Affects future activation only (open, carried forward; none prevents writing
the documentary contracts): OI-01, OI-02, OI-03, OI-04, OI-06, OI-07, OI-08,
OI-09, OI-11, OI-15, OI-16, OI-19, OI-21, OI-22, OI-23. OI-01 also needs a
formal disposition before Stage 11 acceptance.

Neither (documentation accuracy only): OI-13, OI-18, OI-20.

No issue prevents execution Block 3.

## 2.3 Status summary as of revision 0.3 (preserved)

Status after execution Block 3 (rev 0.3). The rev 0.2 summary is preserved
in §2.2.

Affects the documentary closeout (Block 4):

- OI-12 (D8): Block 4 closeout.
- OI-01: formal disposition before Stage 11 acceptance.
- OI-14 and OI-17: before Stage 11 acceptance or closure.
- OI-05 and OI-10: satisfied for document completion by `04` (§1.1); no
  further closeout action.

Affects future activation only (open, carried forward; none prevents the
documentary closeout): OI-01, OI-02, OI-03, OI-04, OI-05, OI-06, OI-07,
OI-08, OI-09, OI-10, OI-11, OI-15, OI-16, OI-19, OI-21, OI-22, OI-23, OI-24.

Neither (documentation accuracy only): OI-13, OI-18, OI-20.

No issue prevents execution Block 4.

## 3. OI-14 verification record

- Repository copy: `01 Blueprint + Memo/Investment_Memo_Trading.docx`, 23,323
  bytes, SHA-256 `e4251e661c2caa6a558b4069e689d0497635a74d0ff7382b0e0ec851beec1608`.
- Project copy: `Investment_Memo_Trading_v1.1.docx` in the claude.ai Project
  "Sultan Algo AI-system", read as text through the Projects tool. The tool
  returned extracted text, not the original file, so a byte-level or hash
  comparison was not possible.
- Method: the repository `.docx` body (`word/document.xml`) and
  header/footer were extracted to text; both texts were normalized (HTML
  entities decoded, Markdown markers and table pipes removed, whitespace
  collapsed) and compared word by word with `difflib.SequenceMatcher`.
- Result: no word differs. All differences are formatting: list dashes in
  the Project text, the page header and footer that the Project text inlines,
  and five missing spaces at run boundaries in the repository extraction (for
  example "leakage.Research"). Both copies state "Versión 1.1 — Marzo 2026"
  and have blank signature fields.
- Effect on citations: none. Every Memo quotation in Stage 11 is supported by
  both copies.
- Limitation: the Project text was transferred into the comparison workspace
  by the executor, not by a file copy.

## 4. Revision history

| Rev | Date | Change |
|---|---|---|
| 0.1 | 2026-12-05 | Created in execution Block 1 with OI-01 to OI-17. |
| 0.2 | 2026-12-05 | Execution Block 2: added "Disposition in Block 2 contracts" and "Affects" columns; corrected the prerequisite framing of OI-09, OI-11 and OI-16 (§2.1, original wording preserved); added OI-18 to OI-23; rewrote §2. |
| 0.3 | 2026-12-05 | Execution Block 3: added §1.1 (dispositions of OI-05, OI-10, OI-21, OI-22 in `04`); added OI-24; rewrote §2; preserved the rev 0.2 summary as §2.2. |
| 0.4 | 2026-12-05 | Execution Block 4: added OI-25 to OI-27; added §1.2 (final dispositions with class); added §3 (OI-14 verification record); renumbered the revision history to §4; updated §2 for Block 4. |
