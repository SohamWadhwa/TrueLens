import { useState } from 'react';
import { ChevronDown, ChevronUp, ExternalLink, CheckCircle, XCircle, Minus } from 'lucide-react';

const stanceConfig = {
  supporting: {
    icon: CheckCircle,
    color: 'text-green-500',
    label: 'Supports claim',
  },
  refuting: {
    icon: XCircle,
    color: 'text-red-500',
    label: 'Refutes claim',
  },
  neutral: {
    icon: Minus,
    color: 'text-gray-500',
    label: 'Neutral',
  },
};

function EvidenceItem({ evidence }) {
  const config = stanceConfig[evidence.stance] || stanceConfig.neutral;
  const Icon = config.icon;

  return (
    <div className="border-l-4 pl-4 py-3 border-gray-200 dark:border-gray-700 hover:bg-gray-50 dark:hover:bg-gray-700/50 transition-colors">
      <div className="flex items-start justify-between gap-4">
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-1">
            <Icon className={`w-4 h-4 flex-shrink-0 ${config.color}`} />
            <span className={`text-xs font-medium ${config.color}`}>
              {config.label}
            </span>
            <span className="text-xs text-gray-400">
              • Credibility: {(evidence.credibility_score * 100).toFixed(0)}%
            </span>
          </div>
          <a
            href={evidence.url}
            target="_blank"
            rel="noopener noreferrer"
            className="text-sm font-medium text-primary-600 dark:text-primary-400 hover:underline flex items-center gap-1 mb-1"
          >
            {evidence.title}
            <ExternalLink className="w-3 h-3" />
          </a>
          <p className="text-sm text-gray-600 dark:text-gray-400 line-clamp-2">
            {evidence.content_summary}
          </p>
          <span className="text-xs text-gray-400 mt-1 inline-block">
            Source: {evidence.source_type}
          </span>
        </div>
      </div>
    </div>
  );
}

export default function EvidenceAccordion({ evidence, factChecks }) {
  const [isOpen, setIsOpen] = useState(false);

  const totalItems = (evidence?.length || 0) + (factChecks?.length || 0);

  if (totalItems === 0) {
    return (
      <div className="text-sm text-gray-500 dark:text-gray-400 italic">
        No evidence gathered for this claim.
      </div>
    );
  }

  return (
    <div className="border border-gray-200 dark:border-gray-700 rounded-lg overflow-hidden">
      <button
        onClick={() => setIsOpen(!isOpen)}
        className="w-full flex items-center justify-between p-4 bg-gray-50 dark:bg-gray-800 hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
      >
        <span className="font-medium text-gray-900 dark:text-white">
          Evidence ({totalItems} sources)
        </span>
        {isOpen ? (
          <ChevronUp className="w-5 h-5 text-gray-500" />
        ) : (
          <ChevronDown className="w-5 h-5 text-gray-500" />
        )}
      </button>

      {isOpen && (
        <div className="divide-y divide-gray-200 dark:divide-gray-700">
          {/* Fact checks first (highest priority) */}
          {factChecks?.length > 0 && (
            <div className="p-4 bg-blue-50 dark:bg-blue-900/20">
              <h4 className="text-sm font-semibold text-blue-700 dark:text-blue-300 mb-3">
                Existing Fact-Checks Found
              </h4>
              <div className="space-y-3">
                {factChecks.map((fc, index) => (
                  <div key={index} className="text-sm">
                    <a
                      href={fc.url}
                      target="_blank"
                      rel="noopener noreferrer"
                      className="font-medium text-blue-600 dark:text-blue-400 hover:underline flex items-center gap-1"
                    >
                      {fc.publisher}: {fc.rating}
                      <ExternalLink className="w-3 h-3" />
                    </a>
                    <p className="text-gray-600 dark:text-gray-400 text-xs mt-1">
                      "{fc.claim_reviewed.substring(0, 150)}..."
                    </p>
                  </div>
                ))}
              </div>
            </div>
          )}

          {/* Evidence items */}
          {evidence?.map((item) => (
            <EvidenceItem key={item.id} evidence={item} />
          ))}
        </div>
      )}
    </div>
  );
}
