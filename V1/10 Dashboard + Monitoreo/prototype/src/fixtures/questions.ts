/**
 * The ten operational questions, verbatim in Spanish, from
 * Blueprint_Maestro_Trading.docx §8 "Las 10 Preguntas Operacionales".
 * Route mapping per 10 Dashboard + Monitoreo/docs/02_operational_questions_views_navigation.md.
 */
export interface OperationalQuestion {
  n: number;
  question: string;
  detail: string;
  route: string;
  screen: string;
  window: string;
  windowStatus: "established" | "assumption_pending_decision";
}

export const QUESTIONS: OperationalQuestion[] = [
  {
    n: 1,
    question: "¿Qué régimen de mercado detecta el sistema ahora mismo?",
    detail: "Trend / chop / volatilidad / risk-on / risk-off / event-driven",
    route: "/context",
    screen: "Contexto de mercado",
    window: "Ahora mismo (clasificación vigente)",
    windowStatus: "established",
  },
  {
    n: 2,
    question: "¿Qué señales están activas y con qué score de confianza?",
    detail: "Lista de señales, motor de origen, horizonte, probabilidad estimada",
    route: "/signals",
    screen: "Señales y motores",
    window: "Señales activas en este momento",
    windowStatus: "established",
  },
  {
    n: 3,
    question: "¿Cuál es el riesgo total del portafolio en este momento?",
    detail: "Exposición por activo, correlación, VaR estimado, leverage actual",
    route: "/portfolio",
    screen: "Riesgo y rendimiento",
    window: "En este momento (snapshot)",
    windowStatus: "established",
  },
  {
    n: 4,
    question: "¿Cuál es el PnL de hoy, esta semana y este mes, por estrategia?",
    detail: "Desglose por motor, por activo y por tipo de señal",
    route: "/portfolio",
    screen: "Riesgo y rendimiento",
    window: "Hoy / esta semana / este mes — límites de período pendientes de decisión",
    windowStatus: "assumption_pending_decision",
  },
  {
    n: 5,
    question: "¿Cuánto drawdown acumulado tiene el sistema desde su máximo?",
    detail: "Drawdown actual vs límite del mandato, con alerta si supera el 50% del límite",
    route: "/portfolio",
    screen: "Riesgo y rendimiento",
    window: "Desde el máximo de equity",
    windowStatus: "established",
  },
  {
    n: 6,
    question: "¿Qué hizo el agente de noticias en las últimas 6 horas?",
    detail: "Eventos clasificados, impacto estimado, activos afectados, confiabilidad",
    route: "/context",
    screen: "Contexto de mercado",
    window: "Últimas 6 horas (ventana móvil)",
    windowStatus: "established",
  },
  {
    n: 7,
    question: "¿Qué hizo el motor técnico en las últimas 24 horas?",
    detail: "Señales generadas, ejecutadas, bloqueadas por risk engine, y por qué",
    route: "/signals",
    screen: "Señales y motores",
    window: "Últimas 24 horas (ventana móvil)",
    windowStatus: "established",
  },
  {
    n: 8,
    question: "¿Qué pipelines de datos fallaron o tienen retraso?",
    detail: "Estado de cada feed con timestamp de última actualización exitosa",
    route: "/data-health",
    screen: "Pipelines y feeds",
    window: "Estado actual por feed — umbral de retraso pendiente de decisión",
    windowStatus: "assumption_pending_decision",
  },
  {
    n: 9,
    question: "¿Qué cambió en el sistema respecto a ayer?",
    detail: "Delta de señales, delta de exposición, nuevos veteos del risk engine",
    route: "/changes",
    screen: "Cambios diarios",
    window: "Hoy vs ayer — límite de día pendiente de decisión",
    windowStatus: "assumption_pending_decision",
  },
  {
    n: 10,
    question: "¿El sistema está en condiciones para live o solo para paper?",
    detail: "Semáforo verde / amarillo / rojo basado en condiciones del mandato",
    route: "/",
    screen: "Resumen",
    window: "Estado vigente",
    windowStatus: "established",
  },
];

export const question = (n: number): OperationalQuestion => {
  const q = QUESTIONS.find((x) => x.n === n);
  if (!q) throw new Error(`Unknown question ${n}`);
  return q;
};
