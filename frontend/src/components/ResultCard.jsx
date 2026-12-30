
import {

  ShieldAlert,
  ShieldCheck,
  ShieldQuestion,
  BrainCircuit,
  TriangleAlert,
  ListChecks,
  Info,
  ScanSearch,
  Image as ImageIcon

} from "lucide-react";

import RiskIndicator from "./RiskIndicator";
import HighlightedAnalysis from "./HighlightedAnalysis";
import AnalysisSection from "./AnalysisSection";
import DetectionEvidence from "./DetectionEvidence";
import RAGSources from "./RAGSources";


const classificationStyles = {

  POTENTIAL_SCAM: {

    title: "Potential Scam Detected",
    icon: ShieldAlert,
    text: "text-red-400",
    background: "bg-red-500/10",
    border: "border-red-500/30"

  },

  NO_OBVIOUS_WARNING_SIGNS: {

    title: "No Obvious Warning Signs",
    icon: ShieldCheck,
    text: "text-green-400",
    background: "bg-green-500/10",
    border: "border-green-500/30"

  },

  UNCERTAIN: {

    title: "Uncertain Assessment",
    icon: ShieldQuestion,
    text: "text-amber-400",
    background: "bg-amber-500/10",
    border: "border-amber-500/30"

  }

};


function ResultCard({ result }) {

  if (!result) return null;

  const analysis = result.ai_assessment || {};

  const finalAssessment = result.final_assessment;

  const finalClassification =
    finalAssessment?.classification || "UNCERTAIN";

  const finalRiskLevel =
    finalAssessment?.risk_level || "UNKNOWN";

  const finalRiskScore =
    finalAssessment?.risk_score ?? null;

  const isComplete =
    result.status === "SUCCESS" &&
    result.ai_assessment != null;

  const traditionalStatus = String(
    result.traditional_detection?.final_status || ""
  ).toUpperCase();

  const traditionalWarning =
    /SCAM|MALICIOUS|PHISHING|SUSPICIOUS|REVIEW/.test(
      traditionalStatus
    );

  let classification = finalClassification;

  // Do not display a reassuring result when
  // traditional detection reports warning signs.

  if (
    traditionalWarning &&
    classification === "NO_OBVIOUS_WARNING_SIGNS"
  ) {
    classification = "UNCERTAIN";
  }

  const style =
    Object.hasOwn(classificationStyles, classification)
      ? classificationStyles[classification]
      : classificationStyles.UNCERTAIN;

  const StatusIcon = style.icon;

  return (

    <div className="mt-10 space-y-6">

      {/* Report heading */}

      <div className="flex items-center gap-3">

        <ScanSearch
          size={28}
          className="text-sky-400"
        />

        <h2 className="text-2xl font-bold text-white">

          Scam Analysis Report

        </h2>

      </div>


      {/* Incomplete analysis warning */}

      {!isComplete && (

        <div className="bg-amber-500/10
                        border border-amber-500/30
                        rounded-xl p-4 text-amber-400">

          Analysis is incomplete or unsuccessful.
          Please verify the content independently.

        </div>

      )}


      {/* Classification and risk level */}

      <div className={`rounded-2xl border p-6
                       ${style.background}
                       ${style.border}`}>

        <div className="flex items-center gap-4">

          <StatusIcon
            size={48}
            className={`${style.text} shrink-0`}
          />

          <div>

            <h3 className={`text-xl md:text-2xl
                            font-bold ${style.text}`}>

              {style.title}

            </h3>

            <p className="text-slate-400 mt-2">

              {typeof analysis.scam_type === "string"
                ? analysis.scam_type
                : "Scam type not determined"}

            </p>

          </div>

        </div>

        <RiskIndicator
          riskLevel={finalRiskLevel}
          riskScore={finalRiskScore}
          />

        
{finalAssessment && (
  <div className="mt-6 rounded-xl border
                  border-slate-700 bg-slate-950 p-5">

    <h3 className="text-lg font-semibold text-white">
      Final Decision Explanation
    </h3>

    <p className="mt-3 text-slate-300">
      {finalAssessment.explanation}
    </p>

    {finalAssessment.conflict_detected && (
      <div className="mt-4 rounded-lg p-4
                      bg-yellow-500/10
                      border border-yellow-500/30
                      text-yellow-400">

        Detection components disagree.
        Independent verification is recommended.

      </div>
    )}

    {!finalAssessment.analysis_complete && (
      <div className="mt-4 rounded-lg p-4
                      bg-orange-500/10
                      border border-orange-500/30
                      text-orange-400">

        Some detection components are unavailable.
        The analysis is incomplete.

      </div>
    )}

  </div>
)}


      </div>


      {/* Traditional detector warning */}

      {traditionalWarning && (

        <div className="bg-amber-500/10
                        border border-amber-500/30
                        rounded-xl p-4 text-amber-400">

          Traditional detection reported warning signs.
          Review the available evidence carefully.

        </div>

      )}


      {/* Extracted screenshot OCR info */}

      {result.ocr_extraction && (

        <div className="bg-slate-950 border border-slate-800 rounded-2xl p-5 space-y-3">

          <div className="flex flex-wrap items-center justify-between gap-2">
            <div className="flex items-center gap-2.5">
              <ImageIcon size={20} className="text-sky-400" />
              <h3 className="text-base font-semibold text-white">
                Extracted Text from Screenshot
              </h3>
            </div>
            <span className="text-xs px-2.5 py-1 rounded-full bg-sky-500/10 text-sky-400 border border-sky-500/20">
              OCR: {String(result.ocr_extraction.ocr_engine || "tesseract").toUpperCase()} ({result.ocr_extraction.image_width}×{result.ocr_extraction.image_height})
            </span>
          </div>

          <p className="text-sm text-slate-300 bg-slate-900 border border-slate-800 rounded-xl p-3.5 whitespace-pre-wrap break-words">
            {result.ocr_extraction.extracted_text}
          </p>

        </div>

      )}


      {/* Suspicious words & classification contribution */}

      <HighlightedAnalysis
        highlightedEvidence={result.highlighted_evidence}
      />


      {/* AI explanation */}

      <AnalysisSection

        title="AI Analysis"

        icon={BrainCircuit}

        description={analysis.explanation}

        emptyMessage="AI explanation is unavailable."

      />


      {/* Warning signs */}

      <AnalysisSection

        title="Detected Warning Signs"

        icon={TriangleAlert}

        iconColor="text-amber-400"

        items={analysis.warning_signs}

        emptyMessage="No warning signs were reported."

      />


      {/* Recommendations */}

      <AnalysisSection

        title="Safety Recommendations"

        icon={ListChecks}

        items={analysis.recommendations}

        emptyMessage="Verify the content independently before taking action."

      />

      {/* Detailed detection evidence */}

        <DetectionEvidence result={result} />

     {/* RAG knowledge sources */}

        <RAGSources sources={result.retrieved_sources} />

      {/* Disclaimer */}

      <div className="flex items-start gap-3
                      bg-slate-950 border
                      border-slate-800
                      rounded-xl p-4">

        <Info
          size={20}
          className="text-slate-400 shrink-0"
        />

        <p className="text-sm text-slate-400">

          This report is generated using automated
          detection methods and artificial intelligence.
          Results may be incorrect. Always verify
          suspicious content through official channels.

        </p>

      </div>

    </div>

  );

}

export default ResultCard;
