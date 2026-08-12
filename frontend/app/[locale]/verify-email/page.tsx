import { VerifyEmailStatus } from "@/components/auth/VerifyEmailStatus";

export default function VerifyEmailPage({
  searchParams,
}: {
  searchParams: { token?: string };
}) {
  return (
    <main className="grid min-h-[70vh] place-items-center px-6">
      <VerifyEmailStatus token={searchParams.token ?? ""} />
    </main>
  );
}
