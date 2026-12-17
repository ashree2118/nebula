export function Spinner({ label = "Loading…" }: { label?: string }) {
  return (
    <div className="flex items-center gap-2 text-sm text-muted-foreground" role="status">
      <span className="size-4 animate-spin rounded-full border-2 border-input border-t-brand" />
      {label}
    </div>
  );
}
