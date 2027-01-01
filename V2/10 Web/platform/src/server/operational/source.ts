import "server-only";
import type { Source } from "../source";

/**
 * The real data. It is not connected, on purpose: the owner has not authorized it. It opens no connection, reads no .env and knows no
 * address. When he does, this file asks the functions of the schema `web` (V2/10 Web/database/web.sql) as `sultan_web`, and no page changes.
 */
const REASON = "Esta parte todavía no tiene datos reales. De lo real, solo hay precios: en General, en cada activo y en Precios históricos.";
const closed = async (): Promise<never> => { throw new Error("The operational source is not connected"); };

export const operational: Source = {
  synthetic: false,
  unavailable: async () => REASON,
  now: closed, market: closed, signals: closed, series: closed, overview: closed, health: closed, asset: closed,
};
