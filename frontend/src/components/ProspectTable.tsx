import Link from "next/link";
import type { ProspectDetail } from "@/lib/api";
import { Table, TableBody, TableCell, TableHead, TableHeader, TableRow } from "@/components/ui/table";
import { EmptyState } from "./PageHeader";
import { ScoreBadge, SourceBadge, StatusBadge } from "./ScoreBadge";

export function ProspectTable({ campaignId, prospects }: { campaignId: string; prospects: ProspectDetail[] }) {
  if (prospects.length === 0) return <EmptyState>No prospects yet. Run the agent to discover some.</EmptyState>;
  return (
    <div className="overflow-hidden rounded-2xl border border-border bg-white shadow-card">
      <Table>
        <TableHeader className="bg-muted/60">
          <TableRow className="hover:bg-transparent">
            <TableHead className="px-4">Prospect</TableHead>
            <TableHead>Company</TableHead>
            <TableHead>Score</TableHead>
            <TableHead>Confidence</TableHead>
            <TableHead>Source</TableHead>
            <TableHead>Status</TableHead>
          </TableRow>
        </TableHeader>
        <TableBody>
          {prospects.map((p) => (
            <TableRow key={p.id}>
              <TableCell className="px-4">
                <Link className="font-medium hover:text-brand hover:underline" href={`/campaigns/${campaignId}/prospects/${p.id}`}>
                  {p.name}
                </Link>
                <div className="text-xs text-muted-foreground">{p.role}</div>
              </TableCell>
              <TableCell>{p.company}</TableCell>
              <TableCell><ScoreBadge score={p.qualification?.score} /></TableCell>
              <TableCell className="capitalize">{p.qualification?.confidence ?? "—"}</TableCell>
              <TableCell><SourceBadge source={p.source_type} /></TableCell>
              <TableCell><StatusBadge status={p.status} /></TableCell>
            </TableRow>
          ))}
        </TableBody>
      </Table>
    </div>
  );
}
