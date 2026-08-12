"use client";

import { FormEvent, useCallback, useEffect, useState } from "react";
import { useRouter } from "next/navigation";

import { useDictionary } from "@/lib/i18n-client";
import { apiFetch, authHeaders } from "@/lib/api";
import { getStoredToken } from "@/lib/auth";
import type { TeamRead } from "@/types/api";

export default function TeamPage() {
  const router = useRouter();
  const dict = useDictionary();
  const [teams, setTeams] = useState<TeamRead[]>([]);
  const [teamName, setTeamName] = useState("");
  const [memberEmail, setMemberEmail] = useState("");
  const [role, setRole] = useState("editor");
  const [error, setError] = useState<string | null>(null);

  const loadTeams = useCallback(async () => {
    const token = getStoredToken();
    if (!token) {
      router.push("/login");
      return;
    }
    setTeams(await apiFetch<TeamRead[]>("/api/v1/teams", { headers: authHeaders(token) }));
  }, [router]);

  useEffect(() => {
    const timeout = window.setTimeout(() => void loadTeams(), 0);
    return () => window.clearTimeout(timeout);
  }, [loadTeams]);

  async function createTeam(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const token = getStoredToken();
    if (!token) return;
    try {
      await apiFetch<TeamRead>("/api/v1/teams", { method: "POST", headers: authHeaders(token), body: JSON.stringify({ name: teamName }) });
      setTeamName("");
      await loadTeams();
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Unable to create team.");
    }
  }

  async function addMember(teamId: string) {
    const token = getStoredToken();
    if (!token) return;
    try {
      await apiFetch(`/api/v1/teams/${teamId}/members`, { method: "POST", headers: authHeaders(token), body: JSON.stringify({ email: memberEmail, role }) });
      setMemberEmail("");
      await loadTeams();
    } catch (caughtError) {
      setError(caughtError instanceof Error ? caughtError.message : "Unable to add member.");
    }
  }

  return (
    <main className="space-y-6">
      <section className="rounded-3xl border border-slate-200 bg-white/85 p-8 shadow-sm">
        <p className="text-sm font-semibold uppercase tracking-[0.3em] text-teal-700">{dict.nav.team}</p>
        <h1 className="mt-3 text-4xl font-black text-slate-950">{dict.dashboard.teamTitle}</h1>
        {error ? <p className="mt-4 rounded-2xl bg-red-50 px-4 py-3 text-sm font-semibold text-red-700">{error}</p> : null}
        <form onSubmit={createTeam} className="mt-6 flex flex-col gap-3 sm:flex-row">
          <input value={teamName} onChange={(event) => setTeamName(event.target.value)} required placeholder={dict.dashboard.teamName} className="flex-1 rounded-2xl border border-slate-200 px-4 py-3" />
          <button className="rounded-full bg-slate-950 px-5 py-3 text-sm font-bold text-white">{dict.dashboard.createTeam}</button>
        </form>
      </section>
      {teams.map((team) => (
        <article key={team.id} className="rounded-3xl border border-slate-200 bg-white/85 p-6 shadow-sm">
          <h2 className="text-2xl font-black text-slate-950">{team.name}</h2>
          <p className="mt-2 text-sm text-slate-500">Plan: {team.plan}</p>
          <div className="mt-4 grid gap-2">
            {team.members.map((member) => <p key={member.id} className="rounded-2xl bg-slate-50 px-4 py-3 text-sm font-semibold text-slate-600">{member.user_id} - {member.role}</p>)}
          </div>
          <div className="mt-5 flex flex-col gap-3 sm:flex-row">
            <input value={memberEmail} onChange={(event) => setMemberEmail(event.target.value)} placeholder="member@example.com" className="flex-1 rounded-2xl border border-slate-200 px-4 py-3" />
            <select value={role} onChange={(event) => setRole(event.target.value)} className="rounded-2xl border border-slate-200 px-4 py-3">
              <option value="admin">admin</option>
              <option value="editor">editor</option>
              <option value="viewer">viewer</option>
            </select>
            <button type="button" onClick={() => void addMember(team.id)} className="rounded-full border border-slate-300 px-5 py-3 text-sm font-bold">{dict.dashboard.addMember}</button>
          </div>
        </article>
      ))}
    </main>
  );
}
