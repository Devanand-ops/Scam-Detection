
import {
  Link,
  Database,
  Route,
  BrainCircuit,
  ShieldCheck,
  Fingerprint,
  Info
} from "lucide-react";

import EvidenceCard from "./EvidenceCard";


function DetectionEvidence({ result }) {

  if (!result) return null;

  const traditional =
    result.traditional_detection || {};

  const ai = result.ai_assessment || {};

  const contextual = result.contextual_evidence;

  const inputType = result.input_type;

  const cards = [];


  // URL structure analysis

  if (traditional.rule_analysis) {

    cards.push({

      title: inputType === "url"
        ? "URL Structure Analysis"
        : "Rule-Based Detection",

      icon: inputType === "url"
        ? Link
        : ShieldCheck,

      status:
        traditional.rule_analysis.final_status ||
        traditional.rule_analysis.status ||
        "RESULT AVAILABLE",

      description:
        "Checks suspicious patterns and rule-based indicators.",

      details: traditional.rule_analysis

    });

  }


  // URLhaus threat intelligence

  if (traditional.threat_intelligence) {

    const threat = traditional.threat_intelligence;

    cards.push({

      title: "URLhaus Threat Intelligence",

      icon: Database,

      status: threat.is_malicious === true
        ? "MALICIOUS"
        : threat.status || "UNKNOWN",

      description:
        "Checks known malware URL records. A missing record does not establish safety.",

      details: threat

    });

  }


  // Redirect analysis

  if (traditional.redirect_analysis) {

    cards.push({

      title: "Redirect Analysis",

      icon: Route,

      status:
        traditional.redirect_analysis.status ||
        "UNKNOWN",

      description:
        "Displays the results of URL redirect inspection.",

      details: traditional.redirect_analysis

    });

  }


  // Hugging Face model analysis

  const modelResult =
    traditional.model_analysis ||
    traditional.model_result ||
    traditional.ai_analysis ||
    traditional.ml_analysis;

  if (modelResult) {

    cards.push({

      title: "Hugging Face Model Analysis",

      icon: BrainCircuit,

      status:
        modelResult.classification ||
        modelResult.status ||
        "UNKNOWN",

      description:
        "Machine learning classification of suspicious content.",

      details: modelResult

    });

  }


  // Rule-based SMS and email analysis

  const rules =
    traditional.rule_result ||
    traditional.rule_detection ||
    traditional.heuristic_analysis;

  if (rules && rules !== traditional.rule_analysis) {

    cards.push({

      title: "Rule-Based Scam Detection",

      icon: ShieldCheck,

      status:
        rules.final_status ||
        rules.status ||
        "RESULT AVAILABLE",

      description:
        "Identifies known scam patterns and warning signs.",

      details: rules

    });

  }


  // Combined traditional detection

  if (result.traditional_detection) {

    cards.push({

      title: "Combined Traditional Detection",

      icon: Fingerprint,

      status:
        traditional.final_status ||
        traditional.status ||
        "UNKNOWN",

      description:
        "Combined output from the traditional detection engine.",

      details: traditional

    });

  }


  // Contextual analysis

  if (contextual && typeof contextual === "object") {

    cards.push({

      title: "Contextual Analysis",

      icon: ShieldCheck,

      status: contextual.context_type || "UNKNOWN",

      description:
        contextual.explanation ||
        "Evaluates intent, safety advice, urgency, and financial or credential requests.",

      details: contextual

    });

  }


  // Groq AI assessment

  cards.push({

    title: "Groq AI Assessment",

    icon: BrainCircuit,

    status: result.status === "SUCCESS"
      ? ai.classification || "UNKNOWN"
      : "UNAVAILABLE",

    description:
      "AI-generated assessment using available evidence and retrieved knowledge.",

    details: result.status === "SUCCESS"
      ? {
          classification: ai.classification,
          scam_type: ai.scam_type,
          risk_level: ai.risk_level,
          warning_signs: ai.warning_signs
        }
      : null

  });


  return (

    <section className="mt-8">

      <div className="flex items-center gap-3 mb-3">

        <Fingerprint
          size={28}
          className="text-sky-400"
        />

        <h2 className="text-xl md:text-2xl
                       font-bold text-white">

          Detailed Detection Evidence

        </h2>

      </div>

      <p className="text-slate-400 mb-6">

        Individual results from the available
        scam detection technologies.

      </p>

      <div className="grid grid-cols-1
                      md:grid-cols-2 gap-4">

        {cards.map((card, index) => (

          <EvidenceCard
            key={index}
            title={card.title}
            icon={card.icon}
            status={card.status}
            description={card.description}
            details={card.details}
          />

        ))}

      </div>

      <div className="flex items-start gap-3
                      text-sm text-slate-500 mt-5">

        <Info size={20} className="shrink-0" />

        <p>
          Individual detector results may disagree.
          Model confidence and database results
          are not guarantees of safety.
        </p>

      </div>

    </section>

  );

}

export default DetectionEvidence;
