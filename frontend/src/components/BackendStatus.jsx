
import { useState, useEffect } from "react";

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

  useEffect(() => {

    let mounted = true;

    let timer;

    const controller = new AbortController();


    async function checkConnection() {

      try {

        const response = await checkBackendHealth(
          controller.signal
        );

        if (mounted) {

          setStatus(
            response.status === "healthy"
              ? "online"
              : "offline"
          );

        }

      } catch {

        if (mounted) {
          setStatus("offline");
        }

      } finally {

        if (mounted) {

          timer = setTimeout(
            checkConnection,
            30000
          );

        }

      }

    }


    checkConnection();


    return () => {

      mounted = false;

      clearTimeout(timer);

      controller.abort();

    };

  }, []);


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
      text: "Backend Offline",
      color: "text-red-400",
      background: "bg-red-500/10",
      icon: WifiOff
    }

  };


  const current = styles[status];

  const Icon = current.icon;


  return (

    <div
      role="status"
      className={`inline-flex items-center
                  gap-2 px-4 py-2
                  rounded-full text-sm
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

    </div>

  );

}

export default BackendStatus;
