import { TriangleAlert } from "lucide-react";
import { Button } from "@/components/ui/button";

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="flex items-start gap-3 rounded-2xl border border-destructive/25 bg-destructive/5 p-4 text-sm" role="alert">
      <TriangleAlert className="mt-0.5 size-4 shrink-0 text-destructive" />
      <div className="min-w-0 flex-1">
        <p className="text-foreground">{message}</p>
        {onRetry && (
          <Button size="sm" variant="outline" className="mt-2 rounded-full" onClick={onRetry}>
            Retry
          </Button>
        )}
      </div>
    </div>
  );
}
