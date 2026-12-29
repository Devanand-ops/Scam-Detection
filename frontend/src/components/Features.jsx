
import {
  BrainCircuit,
  Database,
  ShieldCheck,
  Link,
  MessageSquare,
  Mail
} from "lucide-react";

const features = [

  {
    icon: BrainCircuit,
    title: "Intelligent AI Analysis",
    description:
      "Analyse suspicious content using Groq-powered language models."
  },

  {
    icon: Database,
    title: "RAG Powered",
    description:
      "Retrieve relevant scam knowledge using ChromaDB."
  },

  {
    icon: ShieldCheck,
    title: "Hybrid Detection",
    description:
      "Combine machine learning, rules and AI analysis."
  },

  {
    icon: Link,
    title: "URL Detection",
    description:
      "Identify suspicious links and potential phishing indicators."
  },

  {
    icon: MessageSquare,
    title: "SMS Detection",
    description:
      "Analyse fraudulent SMS and social engineering messages."
  },

  {
    icon: Mail,
    title: "Email Detection",
    description:
      "Identify potential phishing and fraudulent email content."
  }

];

function Features() {

  return (

    <section
      id="about"
      className="max-w-7xl mx-auto px-6 py-16 scroll-mt-20"
    >

      <div className="text-center mb-12">

        <h2 className="text-3xl md:text-4xl
                       font-bold text-white">

          Intelligent Scam Detection

        </h2>

        <p className="text-slate-400 mt-4">

          Multiple detection technologies working together.

        </p>

      </div>

      <div className="grid grid-cols-1
                      md:grid-cols-2 lg:grid-cols-3 gap-6">

        {features.map((feature) => {

          const Icon = feature.icon;

          return (

            <div
              key={feature.title}
              className="bg-slate-900 border border-slate-800
                         rounded-2xl p-6
                         hover:border-sky-500/50 transition"
            >

              <div className="w-14 h-14 rounded-xl
                              bg-sky-500/10 flex
                              items-center justify-center mb-5">

                <Icon
                  size={28}
                  className="text-sky-400"
                />

              </div>

              <h3 className="text-xl font-semibold
                             text-white mb-3">

                {feature.title}

              </h3>

              <p className="text-slate-400 leading-relaxed">

                {feature.description}

              </p>

            </div>

          );

        })}

      </div>

    </section>

  );
}

export default Features;
