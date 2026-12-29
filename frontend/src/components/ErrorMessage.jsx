
import {
  AlertCircle,
  RefreshCw,
  X
} from "lucide-react";


function ErrorMessage({
  message,
  onRetry,
  onDismiss
}) {

  if (!message) return null;

  return (

    <div
      role="alert"
      className="mt-6 bg-red-500/10
                 border border-red-500/30
                 rounded-2xl p-5"
    >

      <div className="flex items-start gap-3">

        <AlertCircle
          size={26}
          className="text-red-400 shrink-0"
        />

        <div className="flex-1">

          <h3 className="font-semibold text-red-400">

            Analysis Interrupted

          </h3>

          <p className="text-slate-300
                        text-sm mt-2">

            {message}

          </p>

        </div>

        <button
          type="button"
          onClick={onDismiss}
          aria-label="Dismiss error"
          className="text-slate-400 hover:text-white"
        >

          <X size={20} />

        </button>

      </div>

      {onRetry && (

        <button
          type="button"
          onClick={onRetry}
          className="flex items-center
                     gap-2 mt-5 px-4 py-3
                     rounded-xl bg-sky-600
                     hover:bg-sky-500
                     text-white transition"
        >

          <RefreshCw size={18} />

          Retry Analysis

        </button>

      )}

    </div>

  );

}

export default ErrorMessage;
