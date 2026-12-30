import { Highlighter, AlertTriangle, ShieldCheck, Info } from "lucide-react";

const spanStyles = {
  high: "bg-red-500/25 text-red-200 border-b-2 border-red-400 px-1 py-0.5 rounded font-semibold",
  medium: "bg-amber-500/25 text-amber-200 border-b-2 border-amber-400 px-1 py-0.5 rounded font-semibold",
  safe: "bg-emerald-500/20 text-emerald-200 border-b-2 border-emerald-400 px-1 py-0.5 rounded font-medium"
};

const badgeStyles = {
  high: "bg-red-500/15 text-red-300 border-red-500/30",
  medium: "bg-amber-500/15 text-amber-300 border-amber-500/30",
  safe: "bg-emerald-500/15 text-emerald-300 border-emerald-500/30"
};

function renderHighlightedSegments(text, spans) {
  if (!text) return null;
  if (!Array.isArray(spans) || spans.length === 0) {
    return <span>{text}</span>;
  }

  const ordered = [...spans]
    .filter(
      (s) =>
        typeof s.start === "number" &&
        typeof s.end === "number" &&
        s.start >= 0 &&
        s.end > s.start &&
        s.end <= text.length
    )
    .sort((a, b) => a.start - b.start);

  const nodes = [];
  let cursor = 0;

  ordered.forEach((span, idx) => {
    if (span.start < cursor) {
      return;
    }
    if (span.start > cursor) {
      nodes.push(
        <span key={`plain-${idx}`}>{text.slice(cursor, span.start)}</span>
      );
    }
    const style = spanStyles[span.severity] || spanStyles.medium;
    nodes.push(
      <mark
        key={`mark-${idx}`}
        title={`${span.category}: ${span.contribution}`}
        className={style}
      >
        {text.slice(span.start, span.end)}
      </mark>
    );
    cursor = span.end;
  });

  if (cursor < text.length) {
    nodes.push(<span key="plain-tail">{text.slice(cursor)}</span>);
  }

  return nodes;
}

function HighlightedAnalysis({ highlightedEvidence }) {
  if (!highlightedEvidence || !highlightedEvidence.analyzed_text) {
    return null;
  }

  const {
    analyzed_text: analyzedText,
    spans = [],
    contributions = [],
    summary
  } = highlightedEvidence;

  return (
    <div className="bg-slate-950 border border-slate-800 rounded-2xl p-6 space-y-5">
      <div className="flex items-center gap-3">
        <Highlighter size={24} className="text-sky-400 shrink-0" />
        <div>
          <h3 className="text-lg font-semibold text-white">
            Suspicious Words &amp; Classification Breakdown
          </h3>
          {summary && (
            <p className="text-sm text-slate-400 mt-0.5">{summary}</p>
          )}
        </div>
      </div>

      {/* Highlighted analyzed text */}
      <div className="bg-slate-900 border border-slate-800 rounded-xl p-4 text-slate-200 leading-relaxed whitespace-pre-wrap break-words text-sm md:text-base">
        {renderHighlightedSegments(analyzedText, spans)}
      </div>

      {/* Legend */}
      <div className="flex flex-wrap items-center gap-4 text-xs text-slate-400">
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-3 rounded bg-red-500/40 border border-red-400" />
          High-Risk Indicator
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-3 rounded bg-amber-500/40 border border-amber-400" />
          Medium-Risk / Suspicious Signal
        </span>
        <span className="inline-flex items-center gap-1.5">
          <span className="w-3 h-3 rounded bg-emerald-500/30 border border-emerald-400" />
          Safety / Preventive Signal
        </span>
      </div>

      {/* Per-phrase contribution list */}
      {contributions.length > 0 ? (
        <div className="space-y-3 pt-2 border-t border-slate-800">
          <h4 className="text-sm font-semibold text-slate-300">
            How Each Highlighted Word / Phrase Contributed
          </h4>
          <div className="space-y-2.5">
            {contributions.map((item, idx) => {
              const badge = badgeStyles[item.severity] || badgeStyles.medium;
              const isSafe = item.signal_type === "mitigating";
              return (
                <div
                  key={`${item.phrase}-${idx}`}
                  className="bg-slate-900/80 border border-slate-800 rounded-xl p-3.5 flex items-start gap-3"
                >
                  {isSafe ? (
                    <ShieldCheck size={18} className="text-emerald-400 shrink-0 mt-0.5" />
                  ) : (
                    <AlertTriangle
                      size={18}
                      className={
                        item.severity === "high"
                          ? "text-red-400 shrink-0 mt-0.5"
                          : "text-amber-400 shrink-0 mt-0.5"
                      }
                    />
                  )}
                  <div className="flex-1 min-w-0">
                    <div className="flex flex-wrap items-center gap-2">
                      <code className={`text-xs px-2 py-0.5 rounded border font-semibold ${badge}`}>
                        {item.phrase}
                      </code>
                      <span className="text-xs text-slate-400 font-medium">
                        {item.category}
                      </span>
                    </div>
                    <p className="text-sm text-slate-300 mt-1.5 leading-relaxed">
                      {item.contribution}
                    </p>
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      ) : (
        <div className="flex items-start gap-2.5 text-sm text-slate-400 pt-2 border-t border-slate-800">
          <Info size={18} className="shrink-0 mt-0.5 text-slate-500" />
          <p>
            No suspicious phrases or deceptive indicators were triggered inside the submitted content.
          </p>
        </div>
      )}
    </div>
  );
}

export default HighlightedAnalysis;
