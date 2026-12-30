
import { useState, useRef, useEffect } from "react";

import {
  ShieldCheck,
  Clock
} from "lucide-react";

import DetectionTabs from "./DetectionTabs";
import ScannerForm from "./ScannerForm";
import ResultCard from "./ResultCard";
import LoadingSpinner from "./LoadingSpinner";
import ErrorMessage from "./ErrorMessage";
import BackendStatus from "./BackendStatus";

import {
  detectScam,
  detectScamFromQr,
  getApiError
} from "../services/api";


const scannerDetails = {

  url: {
    title: "URL Scanner",
    description:
      "Analyse suspicious URLs and potential phishing links."
  },

  sms: {
    title: "SMS Scanner",
    description:
      "Detect potential scam messages and fraudulent SMS."
  },

  email: {
    title: "Email Scanner",
    description:
      "Analyse suspicious emails and phishing attempts."
  },

  text: {
    title: "Text Scanner",
    description:
      "Detect potential scams in general text messages."
  },

  qr: {
    title: "QR Code Scam Scanner",
    description:
      "Upload a QR code image containing a URL, SMS, email, or plain text to extract its data and generate a scam report."
  }

};


function Scanner() {

  const [activeTab, setActiveTab] = useState("url");

  const [loading, setLoading] = useState(false);

  const [result, setResult] = useState(null);

  const [error, setError] = useState("");

  const [duration, setDuration] = useState(null);

  const [lastRequest, setLastRequest] = useState(null);

  const controllerRef = useRef(null);

  const currentScanner = scannerDetails[activeTab];


  // Cancel the active request on unmount.

  useEffect(() => {

    return () => {

      const controller = controllerRef.current;

      controllerRef.current = null;

      controller?.abort();

    };

  }, []);


  function handleTabChange(tab) {

    if (controllerRef.current) return;

    setActiveTab(tab);
    setResult(null);
    setError("");
    setDuration(null);
    setLastRequest(null);

  }


  async function handleAnalyse(data) {

    // Prevent duplicate requests.

    if (controllerRef.current) return;

    const controller = new AbortController();

    controllerRef.current = controller;

    const startTime = performance.now();

    setLoading(true);
    setError("");
    setResult(null);
    setDuration(null);
    setLastRequest(data);


    try {

      const response = data?.input_type === "qr"
        ? await detectScamFromQr(
            data.file,
            data.target_type || "auto",
            controller.signal
          )
        : await detectScam(
            data,
            controller.signal
          );

      if (controllerRef.current !== controller) {
        return;
      }

      const elapsedTime =
        (performance.now() - startTime) / 1000;

      setResult(response);

      setDuration(elapsedTime.toFixed(2));

    } catch (err) {

      if (controllerRef.current === controller) {

        setError(getApiError(err));

      }

    } finally {

      if (controllerRef.current === controller) {

        controllerRef.current = null;

        setLoading(false);

      }

    }

  }


  function handleCancel() {

    const controller = controllerRef.current;

    controllerRef.current = null;

    controller?.abort();

    setLoading(false);

    setError("Analysis cancelled.");

  }


  function handleRetry() {

    if (lastRequest && !controllerRef.current) {

      handleAnalyse(lastRequest);

    }

  }


  function handleFormChange() {

    if (controllerRef.current) return;

    setResult(null);
    setError("");
    setDuration(null);
    setLastRequest(null);

  }


  return (

    <section
      id="scanner"
      className="max-w-5xl mx-auto px-6
                 py-16 scroll-mt-20"
    >

      {/* Scanner heading */}

      <div className="text-center mb-10">

        <ShieldCheck
          size={45}
          className="text-sky-400 mx-auto mb-4"
        />

        <h2 className="text-3xl md:text-4xl
                       font-bold text-white">

          Scam Detection Scanner

        </h2>

        <p className="text-slate-400 mt-4">

          Choose the type of content you want to analyse.

        </p>

        <div className="mt-5">

          <BackendStatus />

        </div>

      </div>


      {/* Detection tabs */}

      <DetectionTabs
        activeTab={activeTab}
        setActiveTab={handleTabChange}
        disabled={loading}
      />


      <div className="bg-slate-900
                      border border-slate-800
                      rounded-2xl p-6 md:p-8">

        <h3 className="text-2xl font-semibold
                       text-white mb-3">

          {currentScanner.title}

        </h3>

        <p className="text-slate-400">

          {currentScanner.description}

        </p>


        {/* Input form */}

        <ScannerForm
          key={activeTab}
          activeTab={activeTab}
          onAnalyse={handleAnalyse}
          onFormChange={handleFormChange}
          loading={loading}
        />


        {/* Loading animation */}

        {loading && (

          <LoadingSpinner
            onCancel={handleCancel}
          />

        )}


        {/* Error handling */}

        {error && (

          <ErrorMessage
            message={error}
            onRetry={
              lastRequest ? handleRetry : null
            }
            onDismiss={() => setError("")}
          />

        )}


        {/* Processing duration */}

        {result && duration !== null && (

          <div className="flex items-center
                          gap-2 mt-6 text-sm
                          text-slate-400">

            <Clock
              size={18}
              className="text-sky-400"
            />

            Response received in {duration} seconds

          </div>

        )}


        {/* Result dashboard */}

        {result && (

          <ResultCard result={result} />

        )}

      </div>

    </section>

  );

}

export default Scanner;
