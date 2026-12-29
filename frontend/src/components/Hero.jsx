
import {
  ShieldCheck,
  ScanSearch,
  ArrowRight
} from "lucide-react";

function Hero() {

  return (

    <section
      id="home"
      className="relative overflow-hidden
                 py-24 px-6 scroll-mt-20"
    >

      <div className="absolute inset-0
                      bg-linear-to-b
                      from-sky-950/30
                      to-slate-950
                      pointer-events-none">
      </div>

      <div className="relative max-w-5xl mx-auto text-center">

        <div className="inline-flex items-center gap-2
                        px-4 py-2 rounded-full
                        bg-sky-500/10 border border-sky-500/20
                        text-sky-400 text-sm mb-8">

          <ShieldCheck size={18} />

          AI-Powered Cybersecurity

        </div>

        <h1 className="text-4xl md:text-6xl
                       lg:text-7xl font-bold
                       text-white leading-tight">

          Detect Scams Before

          <span className="block text-sky-400 mt-2">
            They Detect You.
          </span>

        </h1>

        <p className="max-w-2xl mx-auto mt-6
                      text-slate-400 text-lg leading-relaxed">

          Protect yourself from phishing links,
          fraudulent messages, suspicious emails
          and online scams using intelligent AI analysis.

        </p>

        <div className="flex flex-col sm:flex-row
                        justify-center gap-4 mt-10">

          <a
            href="#scanner"
            className="flex items-center justify-center
                       gap-2 px-7 py-4 rounded-xl
                       bg-sky-600 hover:bg-sky-500
                       text-white font-semibold transition"
          >

            <ScanSearch size={22} />

            Start Scanning

            <ArrowRight size={18} />

          </a>

          <a
            href="#about"
            className="px-7 py-4 rounded-xl
                       border border-slate-700
                       hover:border-sky-400
                       text-white font-semibold transition"
          >

            Learn More

          </a>

        </div>

      </div>

    </section>

  );
}

export default Hero;
