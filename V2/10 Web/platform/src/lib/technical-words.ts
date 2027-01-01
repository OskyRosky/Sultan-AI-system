import type { MeasureId } from "./contract.ts";

/** What is said of each measure, in Spanish, from the formulas of Build (V2/02 Data Platform/market/indicators.py, function `calculate`). If that code changes, the page says so: server/methodology.ts. */
export type Topic = "sma" | "ema" | "rsi" | "macd" | "atr" | "high52";
export const TOPIC: Record<MeasureId, Topic> = { sma20: "sma", sma50: "sma", ema20: "ema", ema50: "ema", rsi: "rsi", macd: "macd", macdMean: "macd", atr: "atr", high52: "high52" };
export const WORDS: Record<MeasureId, string> = { sma20: "SMA 20", sma50: "SMA 50", ema20: "EMA 20", ema50: "EMA 50", rsi: "RSI 14", macd: "MACD 12, 26", macdMean: "Media de 9 del MACD", atr: "ATR 14", high52: "Máximo de 52 semanas" };
export const EXPLAIN: Record<Topic, { title: string; what: string; formula: string; starts: string; limit: string }> = {
  sma: {
    title: "Media simple (SMA 20 y SMA 50)", what: "El precio medio de cierre de las últimas 20 o 50 velas.",
    formula: "Suma de los últimos n cierres ÷ n. Cuenta la propia vela.", starts: "Desde la vela 20 o 50 de la serie. Antes, vacía.",
    limit: "Va por detrás del precio. Cuenta velas presentes: si falta una, toma otra más antigua.",
  },
  ema: {
    title: "Media exponencial (EMA 20 y EMA 50)", what: "Como la simple, pero los cierres recientes pesan más.",
    formula: "EMA anterior + 2 ÷ (n + 1) × (cierre − EMA anterior). La primera es el primer cierre de la serie.", starts: "Desde la primera vela.",
    limit: "En las primeras velas de una serie, el primer cierre todavía pesa mucho.",
  },
  rsi: {
    title: "RSI 14", what: "Cuánto pesan las subidas frente a las bajadas de los cierres, de 0 a 100.",
    formula: "100 − 100 ÷ (1 + subida media ÷ bajada media). Cada media: anterior + (cambio de esta vela − anterior) ÷ 14, y empieza en el primer cambio de la serie. Sin bajadas, 100. Sin subidas, 0.", starts: "Desde la vela 15.",
    limit: "Las líneas de 30 y 70 son una costumbre, no un resultado de este sistema. Otras plataformas empiezan la cuenta de otra forma, y al principio de una serie pueden dar otra cifra.",
  },
  macd: {
    title: "MACD 12, 26 y su media de 9", what: "La distancia entre dos medias exponenciales del cierre, en USDT.",
    formula: "EMA de 12 − EMA de 26. Su media es la EMA de 9 del propio MACD. Las barras son la resta de los dos.", starts: "El MACD, desde la vela 27. Su media, desde la 35.",
    limit: "Está en USDT: no sirve para comparar un activo con otro.",
  },
  atr: {
    title: "ATR 14", what: "Cuánto se mueve el precio en una vela, de media. Aquí se dice también en % del cierre.",
    formula: "Media simple del rango de las últimas 14 velas, contando la propia. El rango es lo mayor de tres: máximo − mínimo, máximo − cierre anterior y cierre anterior − mínimo, sin signo.", starts: "Desde la vela 14.",
    limit: "No dice hacia dónde. La regla 1.0 usa el ATR de otra forma: para juzgar una vela toma el que había al cerrar la anterior, con las 14 velas de antes y sin ella.",
  },
  high52: {
    title: "Máximo de 52 semanas", what: "A cuánto está el cierre del precio más alto de ese tiempo.",
    formula: "Cierre ÷ máximo más alto de las últimas 2,190 velas de 4 horas, o 365 de 1 día, contando la propia. Aquí se dice como distancia: 0% es estar en ese máximo.", starts: "Solo cuando la serie ya tiene todas esas velas. Antes, vacío.",
    limit: "Cuenta velas presentes, y no días: si falta alguna, mira un poco más atrás.",
  },
};
