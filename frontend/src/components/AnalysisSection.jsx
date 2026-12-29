
function AnalysisSection({
  title,
  icon: Icon,
  description,
  items = [],
  iconColor = "text-sky-400",
  emptyMessage = "No information available."
}) {

  const validItems = Array.isArray(items)
    ? items.filter(
        (item) => typeof item === "string"
      )
    : [];

  const validDescription =
    typeof description === "string"
      ? description
      : "";

  return (

    <div className="bg-slate-950
                    border border-slate-800
                    rounded-2xl p-6">

      <div className="flex items-center gap-3 mb-4">

        <Icon
          size={24}
          className={iconColor}
        />

        <h3 className="text-lg font-semibold text-white">

          {title}

        </h3>

      </div>

      {validDescription && (

        <p className="text-slate-300 leading-relaxed
                      break-words">

          {validDescription}

        </p>

      )}

      {validItems.length > 0 && (

        <ul className="space-y-3 mt-3">

          {validItems.map((item, index) => (

            <li
              key={index}
              className="flex items-start gap-3
                         text-slate-300"
            >

              <span className={`mt-1 ${iconColor}`}>

                •

              </span>

              <span className="break-words min-w-0">

                {item}

              </span>

            </li>

          ))}

        </ul>

      )}

      {!validDescription && validItems.length === 0 && (

        <p className="text-slate-500">

          {emptyMessage}

        </p>

      )}

    </div>

  );

}

export default AnalysisSection;
