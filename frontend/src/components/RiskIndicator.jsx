
import {
  ShieldCheck,
  ShieldAlert,
  AlertTriangle,
  AlertOctagon,
  HelpCircle
} from "lucide-react";

const riskConfig = {

  LOW: {
    color: "text-green-400",
    background: "bg-green-500/10",
    border: "border-green-500/30",
    bar: "bg-green-500",
    icon: ShieldCheck
  },

  MEDIUM: {
    color: "text-yellow-400",
    background: "bg-yellow-500/10",
    border: "border-yellow-500/30",
    bar: "bg-yellow-500",
    icon: AlertTriangle
  },

  HIGH: {
    color: "text-orange-400",
    background: "bg-orange-500/10",
    border: "border-orange-500/30",
    bar: "bg-orange-500",
    icon: ShieldAlert
  },

  CRITICAL: {
    color: "text-red-400",
    background: "bg-red-500/10",
    border: "border-red-500/30",
    bar: "bg-red-500",
    icon: AlertOctagon
  },

  UNKNOWN: {
    color: "text-slate-400",
    background: "bg-slate-800",
    border: "border-slate-700",
    bar: "bg-slate-500",
    icon: HelpCircle
  }

};


function RiskIndicator({
  riskLevel = "UNKNOWN",
  riskScore = null
}) {

  const level = String(riskLevel).toUpperCase();

  const config =
    riskConfig[level] || riskConfig.UNKNOWN;

  const Icon = config.icon;

  const validScore =
    typeof riskScore === "number" &&
    Number.isFinite(riskScore) &&
    riskScore >= 0 &&
    riskScore <= 100;


  return (

    <div className={`rounded-2xl border p-6
                     ${config.background}
                     ${config.border}`}>

      <div className="flex items-center gap-4">

        <Icon
          size={42}
          className={config.color}
        />

        <div>

          <p className="text-sm text-slate-400">
            Hybrid Risk Assessment
          </p>

          <h2 className={`text-2xl font-bold
                          ${config.color}`}>

            {riskConfig[level]
              ? level
              : "UNKNOWN"} RISK

          </h2>

        </div>

      </div>


      <div className="mt-6">

        <p className="text-sm text-slate-400">
          Risk Score
        </p>

        <h3 className={`text-4xl font-bold mt-2
                        ${config.color}`}>

          {validScore
            ? `${riskScore}/100`
            : "Unavailable"}

        </h3>

      </div>


      {validScore && (

        <div className="w-full h-3 bg-slate-800
                        rounded-full mt-5 overflow-hidden">

          <div
            className={`h-full rounded-full
                        transition-all duration-500
                        ${config.bar}`}
            style={{
              width: `${riskScore}%`
            }}
          />

        </div>

      )}


      <p className="text-xs text-slate-400 mt-4">

        Risk score is a heuristic indicator,
        not a probability of fraud.

      </p>

    </div>

  );

}

export default RiskIndicator;
