/** Which daily candle goes with a 4h one. Times in seconds, UTC: a daily candle opens and closes at 00:00. */
const DAY = 86400, FOUR = 14400;
export interface Days {
  /** When the 4h candle closed: from then on it was known, and a signal of it is published at that moment. */
  at: number;
  /** Opening of the day that it belongs to. That day closes later, unless this is its last 4h candle. */
  own: number;
  /** Opening of the last day that had closed at that moment, by the clock. The one that a signal uses as its context (V2_3_SIGNALS.md). Never a later one. */
  known: number;
}
export function daysOf(open: number): Days {
  const at = open + FOUR;
  return { at, own: Math.floor(open / DAY) * DAY, known: Math.floor(at / DAY) * DAY - DAY };
}
export const closeOf = (day: number) => day + DAY;
