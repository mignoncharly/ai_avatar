const creditPacks = [
  { code: "boost_25", name: "Boost 25", credits: 25, price: "$9" },
  { code: "studio_100", name: "Studio 100", credits: 100, price: "$29" },
  { code: "scale_500", name: "Scale 500", credits: 500, price: "$99" },
];

type CreditPacksProps = {
  isLoading: boolean;
  onBuy: (packCode: string) => void;
};

export function CreditPacks({ isLoading, onBuy }: CreditPacksProps) {
  return (
    <section className="grid gap-4 md:grid-cols-3">
      {creditPacks.map((pack) => (
        <article key={pack.code} className="rounded-3xl border border-slate-200 bg-white/85 p-6 shadow-sm">
          <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">Credit Pack</p>
          <h2 className="mt-3 text-2xl font-black text-slate-950">{pack.name}</h2>
          <p className="mt-2 text-slate-600">{pack.credits} generation credits</p>
          <p className="mt-5 text-3xl font-black text-slate-950">{pack.price}</p>
          <button
            type="button"
            disabled={isLoading}
            onClick={() => onBuy(pack.code)}
            className="mt-6 w-full rounded-full border border-slate-300 px-5 py-3 text-sm font-bold text-slate-700 transition hover:border-teal-700 hover:text-teal-700 disabled:cursor-not-allowed disabled:opacity-60"
          >
            Buy credits
          </button>
        </article>
      ))}
    </section>
  );
}
