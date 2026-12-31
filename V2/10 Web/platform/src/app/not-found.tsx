import Link from "next/link";

export default function NotFound() {
  return <div className="grid min-h-[50vh] place-items-center text-center"><div><h1 className="text-[26px] font-semibold">Esta página no existe</h1><Link href="/" className="mt-3 inline-block text-accent underline underline-offset-4">Ir a General</Link></div></div>;
}
