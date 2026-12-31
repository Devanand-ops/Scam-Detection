import { useState, useEffect, useCallback, useRef } from "react";

import {
  Wifi,
  WifiOff,
  LoaderCircle
} from "lucide-react";

import {
  checkBackendHealth
} from "../services/api";


function BackendStatus() {

  const [status, setStatus] = useState("checking");
  const timerRef = useRef(null);
  const activeControllerRef = useRef(null);
  const mountedRef = useRef(true);
  const checkRef = useRef(null);

  const runHealthCheck = useCallback(async () => {
    clearTimeout(timerRef.current);
    activeControllerRef.current?.abort();

    const controller = new AbortController();
    activeControllerRef.current = controller;

    let nextStatus = "offline";
    try {
      const response = await checkBackendHealth(controller.signal);
      if (mountedRef.current && activeControllerRef.current === controller) {
        nextStatus = response?.status === "healthy" ? "online" : "offline";
        setStatus(nextStatus);
      }
    } catch {
      if (mountedRef.current && activeControllerRef.current === controller && !controller.signal.aborted) {
        nextStatus = "offline";
        setStatus("offline");
      }
    } finally {
      if (mountedRef.current && activeControllerRef.current === controller) {
        const retryDelay = nextStatus === "online" ? 30000 : 3000;
        timerRef.current = setTimeout(() => {
          void checkRef.current?.();
        }, retryDelay);
      }
    }
  }, []);

  useEffect(() => {
    mountedRef.current = true;
    checkRef.current = runHealthCheck;
    timerRef.current = setTimeout(() => {
      void runHealthCheck();
    }, 0);

    const handleFocusOrOnline = () => {
      void runHealthCheck();
    };
    window.addEventListener("focus", handleFocusOrOnline);
    window.addEventListener("online", handleFocusOrOnline);

    return () => {
      mountedRef.current = false;
      clearTimeout(timerRef.current);
      activeControllerRef.current?.abort();
      window.removeEventListener("focus", handleFocusOrOnline);
      window.removeEventListener("online", handleFocusOrOnline);
    };
  }, [runHealthCheck]);

  function handleRetryClick() {
    setStatus("checking");
    void runHealthCheck();
  }


  const styles = {

    checking: {
      text: "Checking Backend",
      color: "text-slate-400",
      background: "bg-slate-800",
      icon: LoaderCircle
    },

    online: {
      text: "Backend Online",
      color: "text-green-400",
      background: "bg-green-500/10",
      icon: Wifi
    },

    offline: {
      text: "Backend Offline (Retrying...)",
      color: "text-red-400",
      background: "bg-red-500/10",
      icon: WifiOff
    }

  };


  const current = styles[status];

  const Icon = current.icon;


  return (

    <button
      type="button"
      onClick={handleRetryClick}
      title="Click to re-check backend connection"
      role="status"
      className={`inline-flex items-center
                  gap-2 px-4 py-2
                  rounded-full text-sm
                  transition hover:opacity-90
                  ${current.color}
                  ${current.background}`}
    >

      <Icon
        size={17}
        className={
          status === "checking"
            ? "animate-spin"
            : ""
        }
      />

      {current.text}

    </button>

  );

}

export default BackendStatus;
