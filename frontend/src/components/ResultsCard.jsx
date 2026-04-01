import VerdictBadge from './VerdictBadge';
import ConfidenceGauge from './ConfidenceGauge';
import ClaimCard from './ClaimCard';

export default function ResultsCard({ result }) {
  if (!result) return null;

  return (
    <div className="space-y-6">
      {/* Overall Verdict Card */}
      <div className="card bg-gradient-to-br from-white to-gray-50 dark:from-gray-800 dark:to-gray-900">
        <div className="flex flex-col md:flex-row items-center justify-between gap-6">
          {/* Verdict Section */}
          <div className="text-center md:text-left">
            <h3 className="text-lg font-semibold text-gray-700 dark:text-gray-300 mb-3">
              Overall Verdict
            </h3>
            <VerdictBadge verdict={result.overall_verdict} size="lg" />
          </div>

          {/* Confidence Gauge */}
          <div className="flex-shrink-0">
            <ConfidenceGauge score={result.overall_confidence || 0} />
          </div>

          {/* Summary Stats */}
          <div className="text-center md:text-right">
            <div className="text-3xl font-bold text-gray-900 dark:text-white">
              {result.claims?.length || 0}
            </div>
            <div className="text-sm text-gray-500 dark:text-gray-400">
              Claims Analyzed
            </div>
          </div>
        </div>

        {/* Summary */}
        {result.summary && (
          <div className="mt-6 pt-6 border-t border-gray-200 dark:border-gray-700">
            <h4 className="text-sm font-semibold text-gray-700 dark:text-gray-300 mb-2">
              Summary
            </h4>
            <p className="text-gray-600 dark:text-gray-400">
              {result.summary}
            </p>
          </div>
        )}
      </div>

      {/* Individual Claims */}
      {result.claims?.length > 0 && (
        <div>
          <h3 className="text-lg font-semibold text-gray-900 dark:text-white mb-4">
            Verified Claims
          </h3>
          <div className="space-y-4">
            {result.claims.map((claim, index) => (
              <ClaimCard key={claim.claim_id} claim={claim} index={index} />
            ))}
          </div>
        </div>
      )}

      {/* Metadata */}
      <div className="text-xs text-gray-500 dark:text-gray-400 text-center">
        Verified at {new Date(result.completed_at || result.created_at).toLocaleString()}
        {' • '}
        ID: {result.id}
      </div>
    </div>
  );
}
