import type { OriginId } from "@/lib/contract";

/**
 * Which part of which document each explanation in Spanish was written from, with its fingerprint of that day (2026-12-31).
 * If the document changes there, the page says that the explanation has to be read again. Then: review the Spanish, and only then change the fingerprint.
 */
export const ORIGINS: Record<OriginId, { file: string; place: string; from?: string; until?: string; print: string }> = {
  mission: { file: "V1/01 Blueprint + Memo/Blueprint_Maestro_Trading.docx", place: "secciones 1 y 2", print: "e4a3ea3400f71e4aee11b1099aba8d55d3c6da1b0c33017a3b382e1587e76e36" },
  motors: { file: "V1/01 Blueprint + Memo/Blueprint_Maestro_Trading.docx", place: "sección 3.3", print: "e4a3ea3400f71e4aee11b1099aba8d55d3c6da1b0c33017a3b382e1587e76e36" },
  prototype: { file: "V2/99 History/WEB_PHASES/00_V1_ANALYSIS/02_V1_TECHNICAL_ANALYSIS.md", place: "Where the data comes from", from: "## Where the data comes from", print: "2ae873aea407310e7c6e1be573a08bac582b63ffaee78a5771fd5ba851efdb3b" },
  version: { file: "V2/99 History/MASTER_STATUS.md", place: "sección 1", from: "## 1. What V2 is", until: "| Version", print: "894d9e9b9e5fc566f02c2a3152e1fa8f72ab3bb869a0960b0f26f89ff14f25f4" },
  delivery: { file: "V2/99 History/MASTER_STATUS.md", place: "sección 1, First delivery", from: "### First delivery", print: "aabb8477d516e9c0f90dde44ccb1babdd1df816cafce2ea56e09a7b4dbf8b2cb" },
  milestones: { file: "V2/99 History/MASTER_STATUS.md", place: "sección 2, Five distinct milestones", from: "### Five distinct milestones", print: "f834cff7ca00033c250549600c34b51f8cc49810e135cfd571dcaac9055dcc5e" },
  flags: { file: "V2/99 History/MASTER_STATUS.md", place: "sección 7", from: "## 7. Governance flags", print: "bd6424f6646f6b8d3f69dd3a9c14e77d3358e5ed55ca84d37ec2da2670855d8c" },
  assets: { file: "V2/99 History/V2_1_ASSET_LIST.md", place: "documento completo", print: "b216bee4672fb6cb3c01f33f79ddc51d20c577edbe6867192a8b6f833c454c14" },
  final: { file: "V2/99 History/V2_1_DATA_AND_FEATURES.md", place: "Final candles", from: "### Final candles", print: "646fb8c1ef5cf909bb1e018134eb04ef8d5d98ac38cd71ee396fde15271bc7db" },
  steps: { file: "V2/99 History/V2_2_STRUCTURE_ZONES_VOLUME.md", place: "Steps", from: "## Steps", print: "39a711271f4c6c3bc65056b5079c10f69bf1a3f7feb14fd897d84a748426dff4" },
  signals: { file: "V2/99 History/V2_3_SIGNALS.md", place: "Method", from: "## Method", until: "### The two conditions", print: "7f03da569a84f19cff40078b15b577d3a1e7faf193226d40a0673ab58b78e968" },
  daily: { file: "V2/99 History/V2_3_SIGNALS.md", place: "Daily context of a 4h signal", from: "### Daily context of a 4h signal", print: "886ebc0f3eee88ae7ce4146f5452b0e11ed6d2d9f2d604d419bb6c523fa962aa" },
  corrections: { file: "V2/99 History/V2_3_SIGNALS.md", place: "Missing and corrected candles", from: "### Missing and corrected candles", print: "16a06d9239bec554174e8ec4a052e5df083161b4151260e76d218c0e80b3d71a" },
  schedule: { file: "V2/99 History/V2_OPERATIONS_PLAN.md", place: "sección 2", from: "## 2. H-1: hours of the daily job", print: "ada5c27fc51633c0e2876178be526d7134b46f67389a24faf579c4ba33cb2074" },
  access: { file: "V2/99 History/V2_7_WEB.md", place: "Access to the data", from: "## Access to the data", print: "e0b6456e0828d85ae11c7045d07d8fef080bcafff17a3d951d2d4fc6778557ce" },
  reserve: { file: "V2/99 History/V2_7_WEB.md", place: "The reserve of 2026", from: "## The reserve of 2026", print: "f537f89dbcbcecf4b9c9ac3e5205b2899359cc8d01fb39a6945b0a9986662704" },
  question: { file: "V2/99 History/V2_4_EVALUATION.md", place: "The question", from: "## The question", print: "3cf72e0b0f767ddb4a81f0e0e1a1b4844bf1656a7eccec38341be71ab17be855" },
  reading: { file: "V2/99 History/V2_4_EVALUATION.md", place: "What rule 1.0 already fixes", from: "## What rule 1.0 already fixes", print: "54f1a9000b8d92ec0034d1f6a0b7fa89f3a4dfd850d3c1f0710128bd9bad7445" },
  principles: { file: "V2/99 History/V2_4_WEB_CONTRACT.md", place: "Principles", from: "## Principles", print: "d65efb74ca2ebdba9b455dc0fda07a1ee27c5c4f774469a1e35879c0b3f1f11a" },
  rule: { file: "V2/99 History/V2_D2_RULE_1_0.md", place: "sección 1", from: "### 1. Signal rule", print: "d8ac08ea0fef8c0ba8d5b4ce0747783740045df5a119e23079f9c95e57c45e31" },
};
