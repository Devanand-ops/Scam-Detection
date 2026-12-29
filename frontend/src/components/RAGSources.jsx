
import {
  Database,
  FileText,
  BrainCircuit,
  Info,
  Search
} from "lucide-react";


function formatCategory(category) {

  if (typeof category !== "string" || !category.trim()) {
    return "Uncategorized";
  }

  return category
    .replace(/[_-]/g, " ")
    .replace(/\b\w/g, (char) => char.toUpperCase());

}


function RAGSources({ sources = [] }) {

  const validSources = Array.isArray(sources)
    ? sources.filter(
        (source) =>
          source &&
          typeof source === "object"
      )
    : [];


  return (

    <section className="mt-8 space-y-6">

      {/* Section heading */}

      <div className="flex items-center gap-3">

        <Database
          size={30}
          className="text-sky-400 shrink-0"
        />

        <div>

          <h2 className="text-xl md:text-2xl
                         font-bold text-white">

            Retrieved Knowledge Sources

          </h2>

          <p className="text-sm text-slate-400 mt-1">

            Powered by ChromaDB and RAG

          </p>

        </div>

      </div>


      {/* Empty state */}

      {validSources.length === 0 ? (

        <div className="bg-slate-950
                        border border-slate-800
                        rounded-xl p-8 text-center">

          <Search
            size={40}
            className="text-slate-500 mx-auto mb-4"
          />

          <h3 className="text-lg font-semibold
                         text-slate-300">

            No Knowledge Sources Available

          </h3>

          <p className="text-slate-500 mt-2">

            No retrieved sources were returned
            by the backend.

          </p>

        </div>

      ) : (

        <>

          {/* Retrieval summary */}

          <div className="grid grid-cols-1
                          sm:grid-cols-2 gap-4">

            <div className="bg-slate-950
                            border border-slate-800
                            rounded-xl p-5">

              <p className="text-sm text-slate-400">

                Retrieved Knowledge Chunks

              </p>

              <h3 className="text-3xl font-bold
                             text-sky-400 mt-2">

                {validSources.length}

              </h3>

            </div>


            <div className="bg-slate-950
                            border border-slate-800
                            rounded-xl p-5">

              <p className="text-sm text-slate-400">

                Retrieval Method

              </p>

              <h3 className="text-xl font-bold
                             text-white mt-2">

                Vector Search

              </h3>

            </div>

          </div>


          {/* Individual source cards */}

          <div className="space-y-4">

            {validSources.map((source, index) => (

              <div
                key={`${source.source}-${index}`}
                className="bg-slate-950
                           border border-slate-800
                           rounded-xl p-5"
              >

                <div className="flex items-center
                                gap-4">

                  <div className="bg-sky-500/10
                                  rounded-xl p-3
                                  shrink-0">

                    <FileText
                      size={25}
                      className="text-sky-400"
                    />

                  </div>


                  <div className="flex-1 min-w-0">

                    <h3 className="font-semibold
                                   text-white break-all">

                      {typeof source.source === "string"
                        ? source.source
                        : "Unknown Source"}

                    </h3>

                    <p className="text-sm
                                  text-slate-400 mt-1">

                      {formatCategory(source.category)}

                    </p>

                  </div>


                  <span className="text-xs
                                   text-slate-400
                                   shrink-0">

                    Rank {index + 1}

                  </span>

                </div>


                <div className="flex items-center
                                justify-between gap-3
                                border-t border-slate-800
                                mt-4 pt-4">

                  <span className="text-sm
                                   text-slate-400">

                    Cosine Distance

                  </span>

                  <span className="font-semibold
                                   text-sky-400">

                    {typeof source.distance === "number"
                      && Number.isFinite(source.distance)
                      ? source.distance.toFixed(4)
                      : "Unavailable"}

                  </span>

                </div>

              </div>

            ))}

          </div>


          {/* RAG explanation */}

          <div className="bg-sky-500/5
                          border border-sky-500/20
                          rounded-xl p-5">

            <div className="flex items-center gap-3">

              <BrainCircuit
                size={25}
                className="text-sky-400"
              />

              <h3 className="font-semibold text-white">

                How RAG Supports This Analysis

              </h3>

            </div>

            <p className="text-sm text-slate-400
                          leading-relaxed mt-3">

              The detection engine retrieves relevant
              scam knowledge from its vector database
              and supplies it to the language model
              as additional context for analysis.

            </p>

          </div>

        </>

      )}


      {/* Retrieval disclaimer */}

      <div className="flex items-start gap-3
                      text-sm text-slate-500">

        <Info size={20} className="shrink-0" />

        <p>

          Retrieval distance represents semantic
          relevance, not scam probability.
          Retrieved documents are not independent
          proof that the submitted content is a scam.

        </p>

      </div>

    </section>

  );

}

export default RAGSources;
