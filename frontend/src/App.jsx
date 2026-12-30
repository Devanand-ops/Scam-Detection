
import { useState } from "react";
import Navbar from "./components/Navbar";
import Hero from "./components/Hero";
import Features from "./components/Features";
import Scanner from "./components/Scanner";
import AdminModal from "./components/AdminModal";

function App() {
  const [adminOpen, setAdminOpen] = useState(false);

  return (

    <div className="min-h-screen bg-slate-950">

      <Navbar onAdminClick={() => setAdminOpen(true)} />

      <main>

        <Hero />

        <Scanner />

        <Features />

      </main>

      <AdminModal
        isOpen={adminOpen}
        onClose={() => setAdminOpen(false)}
      />

      <footer className="border-t border-slate-800
                         py-6 text-center text-slate-500">

        ScamShield AI | AI-Powered Scam Detection

      </footer>

    </div>

  );
}

export default App;
