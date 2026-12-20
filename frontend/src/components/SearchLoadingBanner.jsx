import { useEffect, useState } from "react";

const LOADING_STEPS = [
  "Initialising semantic research model...",
  "Connecting to academic literature...",
  "Retrieving research papers...",
  "Calculating relevance...",
  "Preparing research results...",
];

export default function SearchLoadingBanner() {
  const [stepIndex, setStepIndex] = useState(0);

  useEffect(() => {
    const timer = setInterval(() => {
      setStepIndex((prev) => (prev + 1) % LOADING_STEPS.length);
    }, 3500);
    return () => clearInterval(timer);
  }, []);

  return (
    <div
      role="status"
      aria-live="polite"
      className="rounded-2xl border border-[#D6D7D0] bg-[#FFFFFF] p-5"
    >
      <div className="flex items-center justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <span className="h-2.5 w-2.5 animate-pulse rounded-full bg-[#E8F044] ring-1 ring-[#303331]/40" />
          <p className="text-sm font-medium text-[#303331]">{LOADING_STEPS[stepIndex]}</p>
        </div>
        <span className="text-xs text-[#777A75]">Working</span>
      </div>

      {/* Indeterminate progress bar */}
      <div className="mt-3 h-1.5 w-full overflow-hidden rounded-full bg-[#E8E8E4]">
        <div className="h-full w-1/3 animate-[pulse_1.4s_ease-in-out_infinite] rounded-full bg-[#303331]" />
      </div>

      <p className="mt-2.5 text-xs text-[#777A75]">
        Explanatory status only — first-time CPU initialisation of the optional semantic model
        can take ~25 seconds before OpenAlex results are ranked.
      </p>
    </div>
  );
}
