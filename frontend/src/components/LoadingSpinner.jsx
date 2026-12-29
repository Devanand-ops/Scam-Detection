
import { useState, useEffect } from "react";

import {
  ShieldCheck,
  XCircle,
  Clock
} from "lucide-react";


function LoadingSpinner({ onCancel }) {

  const [seconds, setSeconds] = useState(0);

  useEffect(() => {

    const startTime = Date.now();

    const timer = setInterval(() => {

      setSeconds(
        Math.floor((Date.now() - startTime) / 1000)
      );

    }, 1000);

    return () => clearInterval(timer);

  }, []);


  return (

    <div
      role="status"
      className="mt-8 bg-slate-950
                 border border-slate-800
                 rounded-2xl p-8 text-center"
    >

      <div className="relative w-24 h-24 mx-auto mb-6">

        <div className="absolute inset-0
                        rounded-full border-4
                        border-slate-800" />

        <div className="absolute inset-0
                        rounded-full border-4
                        border-transparent
                        border-t-sky-400
                        animate-spin" />

        <div className="absolute inset-0
                        flex items-center
                        justify-center">

          <ShieldCheck
            size={38}
            className="text-sky-400"
          />

        </div>

      </div>

      <h3 className="text-xl font-semibold text-white">

        Analysing Suspicious Content

      </h3>

      <p className="text-slate-400 mt-3">

        Waiting for the scam detection engine
        to complete the analysis.

      </p>

      <div className="flex items-center
                      justify-center gap-2
                      text-slate-400 mt-5">

        <Clock size={18} />

        <span>

          Elapsed time: {seconds} seconds

        </span>

      </div>

      <button
        type="button"
        onClick={onCancel}
        className="flex items-center
                   justify-center gap-2
                   mx-auto mt-6 px-5 py-3
                   rounded-xl border
                   border-slate-700
                   text-slate-300
                   hover:border-red-400
                   hover:text-red-400
                   transition"
      >

        <XCircle size={20} />

        Cancel Analysis

      </button>

    </div>

  );

}

export default LoadingSpinner;
