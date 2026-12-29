
import Navbar from "./components/Navbar";
import Hero from "./components/Hero";
import Features from "./components/Features";
import Scanner from "./components/Scanner";

function App() {

  return (

    <div className="min-h-screen bg-slate-950">

      <Navbar />

      <main>

        <Hero />

        <Scanner />

        <Features />

      </main>

      <footer className="border-t border-slate-800
                         py-6 text-center text-slate-500">

        ScamShield AI | AI-Powered Scam Detection

      </footer>

    </div>

  );
}

export default App;
