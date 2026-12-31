/**
 * The path of the drawings of the methodology. INVENTED, only to explain, and it fulfils rule 1.0: `scripts/check_drawing.py` gives it to the
 * engine of Build, which finds the four pivots, the zone, the condition and the reaction. The bearish side is its mirror.
 * [open, close, low, high, volume]
 */
export const PATH: [number, number, number, number, number][] = [
  [66, 60, 58, 68, 4], [60, 54, 52, 62, 3], [54, 48, 46, 56, 4], [48, 47, 40, 50, 5], [47, 55, 45, 57, 4], [55, 62, 53, 64, 4], [62, 67, 60, 69, 3],
  [67, 68, 65, 72, 4], [68, 61, 59, 70, 4], [61, 54, 52, 63, 3], [54, 48, 46, 56, 4], [48, 49, 41, 51, 5], [49, 57, 47, 59, 4], [57, 65, 55, 67, 4],
  [65, 71, 63, 73, 3], [71, 72, 69, 77, 4], [72, 65, 63, 74, 4], [65, 58, 56, 67, 3], [58, 50, 48, 60, 4], [50, 56, 42.5, 58, 11],
];
/** Where the pivots are, and what the engine says at the last candle. */
export const FOUND = { lows: [3, 11], highs: [7, 15], zone: [37.91, 43.09] as [number, number], reaction: 19 };
