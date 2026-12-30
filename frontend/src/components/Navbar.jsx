
import { useState } from "react";
import { ShieldCheck, Menu, X, Lock } from "lucide-react";

function Navbar({ onAdminClick }) {

  const [menuOpen, setMenuOpen] = useState(false);

  const links = [
    { name: "Home", href: "#home" },
    { name: "Scanner", href: "#scanner" },
    { name: "About", href: "#about" }
  ];

  return (
    <nav className="sticky top-0 z-50 bg-slate-950/90
                    backdrop-blur-md border-b border-slate-800">

      <div className="max-w-7xl mx-auto px-6 py-4
                      flex items-center justify-between">

        <a href="#home" className="flex items-center gap-3">

          <ShieldCheck
            size={35}
            className="text-sky-400"
          />

          <h1 className="text-xl font-bold text-white">
            ScamShield
            <span className="text-sky-400"> AI</span>
          </h1>

        </a>

        {/* Desktop Navigation */}

        <div className="hidden md:flex items-center gap-8">

          {links.map((link) => (
            <a
              key={link.name}
              href={link.href}
              className="text-slate-300
                         hover:text-sky-400 transition"
            >
              {link.name}
            </a>
          ))}

          <button
            type="button"
            onClick={onAdminClick}
            className="inline-flex items-center gap-2 px-4 py-2
                       rounded-xl bg-slate-900 border border-slate-700
                       text-slate-200 hover:border-sky-400 hover:text-sky-400
                       text-sm font-medium transition"
          >
            <Lock size={15} />
            Admin
          </button>

        </div>

        {/* Mobile Menu Button */}

        <button
          className="md:hidden text-white"
          aria-label="Toggle navigation menu"
          aria-expanded={menuOpen}
          onClick={() => setMenuOpen(!menuOpen)}
        >
          {menuOpen ? <X size={28} /> : <Menu size={28} />}
        </button>

      </div>

      {/* Mobile Navigation */}

      {menuOpen && (
        <div className="md:hidden px-6 pb-5
                        flex flex-col gap-4">

          {links.map((link) => (
            <a
              key={link.name}
              href={link.href}
              onClick={() => setMenuOpen(false)}
              className="text-slate-300 hover:text-sky-400"
            >
              {link.name}
            </a>
          ))}

          <button
            type="button"
            onClick={() => {
              setMenuOpen(false);
              onAdminClick?.();
            }}
            className="inline-flex items-center justify-center gap-2 px-4 py-2.5
                       rounded-xl bg-slate-900 border border-slate-700
                       text-slate-200 hover:border-sky-400 hover:text-sky-400
                       text-sm font-medium transition w-fit"
          >
            <Lock size={15} />
            Admin
          </button>

        </div>
      )}

    </nav>
  );
}

export default Navbar;
