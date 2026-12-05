/**
 * Canonical source references. Every path is repository-relative and was
 * verified by read-only inspection during Stage 10.A/10.C (HEAD 5cac385).
 */
import type { SourceRef } from "@/lib/evidence";

export const P = {
  blueprintDocx: "01 Blueprint + Memo/Blueprint_Maestro_Trading.docx",
  memoDocx: "01 Blueprint + Memo/Investment_Memo_Trading.docx",
  blueprintMd: "01 Blueprint + Memo/00_blueprint_unificado.md",
  boundary: "00 Inicio/06_v1_completion_strategy_and_v2_operational_roadmap.md",
  decisionLog: "00 Inicio/03_decision_log.md",
  masterStatus: "99 History/MASTER_STATUS.md",
  s02Monitoring: "02 Data Platform/docs/07_monitoring_and_tracking.md",
  s02Closure: "02 Data Platform/docs/99_data_platform_v1_closure.md",
  s02Flow: "02 Data Platform/flows/ingest_ohlcv_flow.py",
  s02Logs: "02 Data Platform/logs/ohlcv_reconciliation/",
  s03Manifest:
    "03 Feature Engineering/manifests/feature_snapshot_technical_v1_1_0_0_20260608_163510.json",
  s04Regime: "04 Research Layer/research/regime_analysis.py",
  s06MotorBContract: "06 Backtesting Engine/docs/18_motor_b_output_contract.md",
  s06RawHandoff: "06 Backtesting Engine/handoff/raw_diagnostics_handoff_contract.py",
  s06PackageBuilder: "06 Backtesting Engine/packages/input_package_builder.py",
  s06ManifestValidator: "06 Backtesting Engine/loaders/manifest_validator.py",
  s07Contracts: "07 Signal Fusion + LLM Motors/src/contracts.py",
  s07Normalizer: "07 Signal Fusion + LLM Motors/src/normalizer.py",
  s07DryRun: "07 Signal Fusion + LLM Motors/src/dry_run.py",
  s07MotorC: "07 Signal Fusion + LLM Motors/docs/04_motor_c_event_llm_classifier_contract.md",
  s07MotorA: "07 Signal Fusion + LLM Motors/docs/03_motor_a_context_regime_activation.md",
  s07Confidence: "07 Signal Fusion + LLM Motors/docs/09_confidence_status_aggregation_policy.md",
  s07Audit: "07 Signal Fusion + LLM Motors/docs/11_audit_traceability_replay_metadata.md",
  s07Closure: "07 Signal Fusion + LLM Motors/docs/99_signal_fusion_llm_motors_closure.md",
  s08Contracts: "08 Risk Engine/src/contracts.py",
  s08Closure: "08 Risk Engine/docs/17_stage_closure_and_handoff_to_09_paper_trading.md",
  s08Audit: "08 Risk Engine/docs/14_audit_traceability_and_risk_decision_replay.md",
  s09Closure: "09 Paper Trading/docs/99_paper_trading_closure.md",
  s09Promotion: "09 Paper Trading/docs/05_promotion_criteria_v2_roadmap.md",
  s09MotorD: "09 Paper Trading/docs/02_motor_d_portfolio_construction_contract.md",
  s09MotorE: "09 Paper Trading/docs/03_motor_e_execution_contract.md",
  s10Questions: "10 Dashboard + Monitoreo/docs/02_operational_questions_views_navigation.md",
  s10Audit: "10 Dashboard + Monitoreo/docs/04_audit_replay_surface_contract.md",
} as const;

export const src = (
  stage: string,
  path: string,
  locator: string,
  field?: string,
  rawValue?: string,
): SourceRef => ({ stage, path, locator, field, rawValue });

/** Stage 09 final closure state, section "Final Stage 09 V1 State". */
export const s09 = (line: number, field: string, rawValue: string): SourceRef =>
  src("09 Paper Trading", P.s09Closure, `§Final Stage 09 V1 State, L${line}`, field, rawValue);

export const blueprintQ = (n: number): SourceRef =>
  src(
    "01 Blueprint + Memo",
    P.blueprintDocx,
    `§8 Las 10 Preguntas Operacionales, pregunta ${n}`,
  );
