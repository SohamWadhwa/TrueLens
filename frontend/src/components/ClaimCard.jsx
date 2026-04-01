import { useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';
import VerdictBadge from './VerdictBadge';
import ConfidenceGauge from './ConfidenceGauge';
import EvidenceAccordion from './EvidenceAccordion';

export default function ClaimCard({ claim, index }) {
  const [isExpanded, setIsExpanded] = useState(false);

  return (
    <div className="card border border-gray-200 dark:border-gray-700">
      {/* Header - always visible */}
      <div
        className="flex items-start justify-between gap-4 cursor-pointer"
        onClick={() => setIsExpanded(!isExpanded)}
      >
        <div className="flex-1 min-w-0">
          <div className="flex items-center gap-2 mb-2">
            <span className="text-xs font-medium text-gray-500 dark:text-gray-400">
              Claim #{index + 1}
            </span>
            <VerdictBadge verdict={claim.verdict} size="sm" />
          </div>
          <p className="text-gray-900 dark:text-white font-medium line-clamp-2">
            "{claim.claim_text}"
          </p>
        </div>

        <div className="flex items-center gap-4">
          <div className="text-center">
            <div className="text-2xl font-bold text-gray-900 dark:text-white">
              {Math.round(claim.confidence_score)}%
            </div>
            <div className="text-xs text-gray-500">confidence</div>
          </div>
          <button className="p-1 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors">
            {isExpanded ? (
              <ChevronUp className="w-5 h-5 text-gray-500" />
            ) : (
              <ChevronDown className="w-5 h-5 text-gray-500" />
            )}
          </button>
        </div>
      </div>

      {/* Expanded content */}
      {isExpanded && (
        <div className="mt-6 pt-6 border-t border-gray-200 dark:border-gray-700 space-y-6">
          {/* Explanation */}
          <div>
            <h4 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">
              Explanation
            </h4>
            <p className="text-gray-600 dark:text-gray-400">
              {claim.explanation}
            </p>
          </div>

          {/* Confidence Gauge */}
          <div className="flex justify-center">
            <ConfidenceGauge score={claim.confidence_score} size={100} />
          </div>

          {/* Evidence */}
          <div>
            <h4 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-3">
              Sources & Evidence
            </h4>
            <EvidenceAccordion
              evidence={claim.evidence}
              factChecks={claim.fact_checks}
            />
          </div>
        </div>
      )}
    </div>
  );
}
