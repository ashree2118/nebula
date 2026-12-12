import Link from "next/link";
import type { ProspectDetail } from "@/lib/api";
import { ScoreBadge, SourceBadge, StatusBadge } from "./ScoreBadge";

export function ProspectTable({ campaignId, prospects }: { campaignId: string; prospects: ProspectDetail[] }) {
  if (prospects.length === 0) {
    return <p className="rounded-lg border border-dashed border-slate-300 p-6 text-center text-sm text-slate-500">No prospects yet. Run the agent to discover some.</p>;
  }
  return (
    <div className="overflow-x-auto rounded-lg border border-slate-200 bg-white">
      <table className="w-full text-left text-sm">
        <thead className="bg-slate-50 text-xs uppercase text-slate-500">
          <tr>
            <th className="px-3 py-2">Prospect</th><th className="px-3 py-2">Company</th>
            <th className="px-3 py-2">Score</th><th className="px-3 py-2">Confidence</th>
            <th className="px-3 py-2">Source</th><th className="px-3 py-2">Status</th>
          </tr>
        </thead>
        <tbody>
          {prospects.map((p) => (
            <tr key={p.id} className="border-t border-slate-100 hover:bg-slate-50">
              <td className="px-3 py-2">
                <Link className="font-medium text-indigo-700 hover:underline" href={`/campaigns/${campaignId}/prospects/${p.id}`}>{p.name}</Link>
                <div className="text-xs text-slate-500">{p.role}</div>
              </td>
              <td className="px-3 py-2">{p.company}</td>
              <td className="px-3 py-2"><ScoreBadge score={p.qualification?.score} /></td>
              <td className="px-3 py-2 capitalize">{p.qualification?.confidence ?? "—"}</td>
              <td className="px-3 py-2"><SourceBadge source={p.source_type} /></td>
              <td className="px-3 py-2"><StatusBadge status={p.status} /></td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
