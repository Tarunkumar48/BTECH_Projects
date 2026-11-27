"use client";

export default function GlobalError({
  error,
  reset,
}: {
  error: Error & { digest?: string };
  reset: () => void;
}) {
  return (
    <html lang="en">
      <body className="bg-[#0B0B11] text-[#F1F0F5] min-h-screen flex items-center justify-center p-6 font-sans">
        <div className="max-w-md text-center p-8 rounded-2xl bg-[#13131D] border border-[#2A2A42]">
          <h2 className="text-2xl font-bold mb-3 text-[#EF4444]">System Critical Boundary</h2>
          <p className="text-sm text-[#9CA3AF] mb-6 leading-relaxed">
            A root-level exception was safely contained. The core interface is protected from hard failure.
          </p>
          <button
            onClick={() => reset()}
            className="px-5 py-2.5 rounded-lg bg-[#8B5CF6] hover:bg-[#A78BFA] text-white text-sm font-medium transition-colors cursor-pointer"
          >
            Recover Session
          </button>
        </div>
      </body>
    </html>
  );
}
