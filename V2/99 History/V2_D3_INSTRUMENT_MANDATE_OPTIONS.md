# D3 — Which positions may V2 simulate and paper-trade?

Prepared 2026-12-26 for owner decision. OPEN. V2.0 planning.

Investment_Memo_Trading.docx §3.1 authorizes spot/USDT and excludes perpetuals in phases 0–4. A change to the instrument mandate requires separate owner authorization to amend the frozen Memo. Both options below keep real capital outside V2.

| Option | Cost and schedule | Evidence supported | Claim or action ruled out |
| --- | --- | --- | --- |
| A. Unlevered spot with long and flat states | Lowest incremental scope. One inventory model, adapter and fill/cost model. Shortest route to comparable backtest and paper evidence. | Whether entries, exits and decisions to remain in cash meet the existing mandate after spot costs. | Opening a negative position, earning short-side PnL or claiming validated derivatives controls. |
| B. Amend the mandate to include a specified derivative for paper long/short | Highest scope. Decide venue, instrument and collateral first. Budget contract-level history, margin and liquidation controls, adapter, fill/reconciliation tests and a separate paper evaluation. This extends the critical path. | Long/short evidence for the chosen contract if matching data, costs, limits and paper fills can be corroborated. Perpetuals require funding history. Dated futures require expiry and roll treatment. | Proceeding under the current spot mandate, using spot-only results as derivatives evidence, or authorizing real orders. |

**Recommend A.** It directly tests the owner's MVP objective under the existing rules. The project can evaluate whether bearish information improves exits or avoids poor entries with the same instruments used for the rest of the campaign.

Proposed semantics: a bearish signal while long can trigger a reduction or exit under the strategy's exit rule. A bearish signal while flat means stay flat. A bullish signal while flat can propose an entry. Log the signal, current position, proposed action, risk decision and simulated fill separately. Under B, closing a long and opening a short are separate intents. Opening or increasing a short requires instrument eligibility, margin capacity and a fresh risk check. The Risk Engine retains its veto. When B is chosen, D1 also needs historical contract eligibility and D2 must count any separately selectable short-side variants.

Project references: Investment_Memo_Trading.docx §§3.1 and 7.2 and its mandate revision provisions; V2 MASTER_STATUS §§3–5 and 7. Instrument reference: [Perpetual futures mechanics](https://www.coinbase.com/learn/perpetual-futures/what-are-perpetual-futures).
