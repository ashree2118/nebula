export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  return (
    <div className="rounded-lg border border-red-200 bg-red-50 p-4 text-sm text-red-800" role="alert">
      <p>{message}</p>
      {onRetry && (
        <button onClick={onRetry} className="mt-2 rounded bg-red-600 px-3 py-1 text-white hover:bg-red-700">
          Retry
        </button>
      )}
    </div>
  );
}
