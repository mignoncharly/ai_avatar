import { ResetPasswordForm } from "@/components/auth/ResetPasswordForm";

export default function ResetPasswordPage({
  searchParams,
}: {
  searchParams: { token?: string };
}) {
  return (
    <main className="grid min-h-[70vh] place-items-center px-6">
      <ResetPasswordForm token={searchParams.token ?? ""} />
    </main>
  );
}
