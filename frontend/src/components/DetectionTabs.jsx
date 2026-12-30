
import {
  Link,
  MessageSquare,
  Mail,
  FileText,
  Image as ImageIcon
} from "lucide-react";

const tabs = [
  {
    id: "url",
    name: "URL Scanner",
    icon: Link
  },
  {
    id: "sms",
    name: "SMS Scanner",
    icon: MessageSquare
  },
  {
    id: "email",
    name: "Email Scanner",
    icon: Mail
  },
  {
    id: "text",
    name: "Text Scanner",
    icon: FileText
  },
  {
    id: "image",
    name: "Screenshot OCR",
    icon: ImageIcon
  }
];

function DetectionTabs({
  activeTab,
  setActiveTab,
  disabled = false
}) {

  return (

    <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-5
                    gap-4 mb-8">

      {tabs.map((tab) => {

        const Icon = tab.icon;

        const isActive = activeTab === tab.id;

        return (

          <button
            key={tab.id}
            type="button"
            disabled={disabled}
            aria-pressed={isActive}
            onClick={() => setActiveTab(tab.id)}

            className={`flex flex-col items-center
                        justify-center gap-3 p-5
                        rounded-xl border transition-all
                        duration-300
                        
                        disabled:opacity-50 disabled:cursor-not-allowed

                        ${isActive
                          ? "bg-sky-500/10 border-sky-400 text-sky-400"
                          : "bg-slate-900 border-slate-800 text-slate-400 hover:border-sky-500/50"
                        }`}
          >

            <Icon size={30} />

            <span className="font-medium text-sm">
              {tab.name}
            </span>

          </button>

        );

      })}

    </div>

  );
}

export default DetectionTabs;
