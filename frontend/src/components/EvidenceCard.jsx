
import { useState } from "react";
import { ChevronDown, ChevronUp } from "lucide-react";

function EvidenceCard({
  title,
  icon: Icon,
  status,
  description,
  details
}) {

  const [expanded, setExpanded] = useState(false);

  const displayStatus = String(
    status || "NOT AVAILABLE"
  );

  const normalizedStatus = displayStatus.toUpperCase();

  function getStatusColor() {

    if (
      ["ERROR", "FAILED", "BLOCKED",
       "MALICIOUS", "SCAM", "POTENTIAL SCAM",
       "POTENTIAL_SCAM"].includes(normalizedStatus)
    ) {
      return "text-red-400";
    }

    if (
      /SUSPICIOUS|REVIEW|UNCERTAIN|PARTIAL/.test(
        normalizedStatus
      )
    ) {
      return "text-amber-400";
    }

    return "text-slate-300";
  }

  return (

    <div className="bg-slate-950 border
                    border-slate-800 rounded-xl p-5">

      <div className="flex items-center gap-4">

        <div className="bg-sky-500/10 rounded-xl
                        p-3 shrink-0">

          <Icon
            size={25}
            className="text-sky-400"
          />

        </div>

        <div className="flex-1 min-w-0">

          <h3 className="text-white font-semibold">

            {title}

          </h3>

          <p className={`text-sm mt-1 break-words
                         ${getStatusColor()}`}>

            {displayStatus}

          </p>

        </div>

      </div>

      {description && (

        <p className="text-slate-400 text-sm
                      leading-relaxed mt-4">

          {description}

        </p>

      )}

      {details != null && (

        <>

          <button
            type="button"
            aria-expanded={expanded}
            onClick={() => setExpanded(!expanded)}
            className="flex items-center gap-2
                       text-sky-400 text-sm mt-4"
          >

            {expanded
              ? "Hide Details"
              : "View Details"}

            {expanded
              ? <ChevronUp size={18} />
              : <ChevronDown size={18} />}

          </button>

          {expanded && (

            <pre className="mt-4 bg-slate-900
                            rounded-lg p-4
                            text-xs text-slate-300
                            whitespace-pre-wrap
                            break-all overflow-x-auto">

              {JSON.stringify(details, null, 2)}

            </pre>

          )}

        </>

      )}

    </div>

  );

}

export default EvidenceCard;
