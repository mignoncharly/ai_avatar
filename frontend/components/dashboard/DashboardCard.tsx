type DashboardCardProps = {
  label: string;
  value: string;
};

export function DashboardCard({ label, value }: DashboardCardProps) {
  return (
    <article className="rounded-3xl border border-slate-200 bg-white/80 p-5 shadow-sm">
      <p className="text-sm font-semibold uppercase tracking-[0.2em] text-slate-500">{label}</p>
      <p className="mt-3 text-3xl font-black text-slate-950">{value}</p>
    </article>
  );
}
