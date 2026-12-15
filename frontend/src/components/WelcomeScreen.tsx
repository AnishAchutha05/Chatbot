"use client";

export function WelcomeScreen() {
  return (
    <div className="flex w-full flex-col items-center text-center">
      <div className="mb-6 inline-flex items-center gap-2 rounded-full border border-[#3C4043] bg-[#1E1F20]/80 px-4 py-1.5 text-xs font-medium tracking-wide text-white/70">
        <span className="h-1.5 w-1.5 rounded-full bg-[#FF0090] shadow-[0_0_10px_rgba(255,0,144,0.9)]" />
        Your academic study assistant
      </div>

      <h2 className="max-w-3xl text-balance text-4xl font-semibold leading-tight tracking-tight text-white sm:text-5xl md:text-6xl">
        ExamAssist
        <span className="block bg-gradient-to-r from-[#FF0090] via-[#ff5ab8] to-[#D4A853] bg-clip-text text-transparent">
          Your Academic Study Companion
        </span>
      </h2>

      <p className="mt-5 max-w-2xl text-balance text-base leading-relaxed text-white/60 sm:text-lg">
        Ask any study question and get a clear, student-friendly explanation.
      </p>
    </div>
  );
}
