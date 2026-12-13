/**
 * Stage 10 V1 evidence model.
 *
 * Contract: `10 Dashboard + Monitoreo/docs/01_input_handoff_state_registry.md`
 * (sections "Field envelope" and "Validity rules R1-R6").
 *
 * Every value the prototype displays is a `Field`. The display treatment is
 * derived from the envelope; it is never chosen by the page.
 */

export type ValueOrigin = "measured" | "declared" | "derived" | "none";
export type Availability = "available" | "unavailable" | "unverified" | "not_applicable";
export type Evaluation = "passed" | "failed" | "not_evaluated" | "not_applicable";
export type Blocking = "none" | "blocked";

export interface SourceRef {
  /** Owning stage, e.g. "09 Paper Trading". */
  stage: string;
  /** Repository-relative path of the owning artifact. */
  path: string;
  /** Section heading, line number or DOCX section/item. */
  locator: string;
  /** Field name exactly as the owner defines it, when applicable. */
  field?: string;
  /** Literal upstream value, preserved verbatim. */
  rawValue?: string;
}

export interface Reason {
  /** Machine code. Upstream codes are copied verbatim. */
  code: string;
  /** Spanish explanation shown in the interface. */
  text: string;
}

export interface Field<T = number | string | boolean> {
  id: string;
  /** Spanish label shown in the interface. */
  label: string;
  value: T | null;
  unit?: string;
  origin: ValueOrigin;
  availability: Availability;
  evaluation: Evaluation;
  blocking: Blocking;
  /** Owning authority for a blocked capability. Required when blocked. */
  authority?: string;
  reasons: Reason[];
  sources: SourceRef[];
  /** UTC ISO timestamp of measurement. Null for declared and unavailable values. */
  asOf: string | null;
  /** True when the value or artifact comes from a synthetic fixture. */
  synthetic?: boolean;
  /** True for documented rules and thresholds (never a measurement). */
  rule?: boolean;
  /** Short Spanish context line, e.g. "runtime de paper no iniciado". */
  context?: string;
}

/** The display treatments. Each has a distinct badge text, icon and colour. */
export type DisplayKind =
  | "blocked"
  | "not_evaluated"
  | "unverified"
  | "unavailable"
  | "declared_zero"
  | "declared"
  | "rule"
  | "measured";

/**
 * Precedence: blocked capability, unevaluated criterion, unverified state,
 * unavailable data, documented rule, declared value, measured value.
 */
export function displayKind(f: Field<unknown>): DisplayKind {
  if (f.blocking === "blocked") return "blocked";
  if (f.evaluation === "not_evaluated" && f.value === null) return "not_evaluated";
  if (f.availability === "unverified") return "unverified";
  if (f.availability === "unavailable") return "unavailable";
  if (f.rule) return "rule";
  if (f.origin === "declared") return f.value === 0 ? "declared_zero" : "declared";
  return "measured";
}

export interface RuleViolation {
  fieldId: string;
  rule: string;
  message: string;
}

/**
 * Validity rules R1-R6 from the state registry. The prototype calls
 * `assertFields` on every fixture module, so `npm run build` fails if a
 * fixture breaks a rule.
 */
export function validateField(f: Field<unknown>): RuleViolation[] {
  const out: RuleViolation[] = [];
  const v = (rule: string, message: string) => out.push({ fieldId: f.id, rule, message });

  // R1: unavailable or unverified data carries no value.
  if ((f.availability === "unavailable" || f.availability === "unverified") && f.value !== null) {
    v("R1", "unavailable/unverified field must have value = null");
  }
  // R2: a failed evaluation requires a measured value.
  if (f.evaluation === "failed" && f.origin !== "measured") {
    v("R2", "evaluation = failed requires origin = measured");
  }
  // R3: a blocked capability names its authority and source field.
  if (f.blocking === "blocked" && (!f.authority || !f.sources.some((s) => s.field))) {
    v("R3", "blocked field must name an authority and a source field");
  }
  // R4: nothing is derived from unavailable inputs; derived values here must be rules.
  if (f.origin === "derived" && !f.rule && f.availability !== "available") {
    v("R4", "derived non-rule value cannot depend on unavailable inputs");
  }
  // R5: every field cites at least one source.
  if (f.sources.length === 0) {
    v("R5", "field must cite at least one source");
  }
  // R6: an upstream false threshold flag is shown as not evaluated, never failed.
  if (
    f.sources.some((s) => s.rawValue === "false" && /threshold|positive_pnl|tested/.test(s.field ?? "")) &&
    f.evaluation === "failed"
  ) {
    v("R6", "upstream false threshold flag must map to not_evaluated");
  }
  // Measured values need a timestamp; no fixture in V1 should be measured.
  if (f.origin === "measured" && !f.asOf) {
    v("R7", "measured value requires asOf");
  }
  if (f.availability !== "available" && f.asOf !== null) {
    v("R8", "non-available field cannot carry a measurement timestamp");
  }
  return out;
}

export function assertFields(moduleName: string, fields: Field<unknown>[]): void {
  const violations = fields.flatMap(validateField);
  if (violations.length > 0) {
    const detail = violations.map((x) => `${x.fieldId} [${x.rule}] ${x.message}`).join("\n");
    throw new Error(`Evidence rule violation in ${moduleName}:\n${detail}`);
  }
}

/** Helper to build an unavailable runtime metric. */
export function unavailable(
  id: string,
  label: string,
  reasons: Reason[],
  sources: SourceRef[],
  unit?: string,
): Field<number> {
  return {
    id,
    label,
    value: null,
    unit,
    origin: "none",
    availability: "unavailable",
    evaluation: "not_applicable",
    blocking: "none",
    reasons,
    sources,
    asOf: null,
  };
}
