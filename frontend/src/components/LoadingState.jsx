import { Loader2, Check } from 'lucide-react';

const stages = [
  { key: 'extracting_claims', label: 'Extracting Claims' },
  { key: 'searching', label: 'Searching Sources' },
  { key: 'gathering_evidence', label: 'Gathering Evidence' },
  { key: 'scoring', label: 'Calculating Score' },
];

export default function LoadingState({ status }) {
  const currentIndex = stages.findIndex(s => s.key === status);
  const activeIndex = currentIndex >= 0 ? currentIndex : 0;

  return (
    <div className="card py-8 text-center">
      <Loader2 className="w-12 h-12 animate-spin text-primary-600 mx-auto mb-4" />
      <h3 className="text-xl font-semibold text-gray-900 dark:text-white mb-6">
        Verifying Your Content
      </h3>

      <div className="flex justify-center gap-2 mb-6">
        {stages.map((stage, i) => (
          <div
            key={stage.key}
            className={`w-3 h-3 rounded-full transition-colors ${
              i < activeIndex ? 'bg-green-500' : i === activeIndex ? 'bg-primary-500 animate-pulse' : 'bg-gray-300 dark:bg-gray-600'
            }`}
          />
        ))}
      </div>

      <div className="space-y-2 max-w-xs mx-auto">
        {stages.map((stage, i) => (
          <div
            key={stage.key}
            className={`flex items-center gap-2 text-sm ${
              i < activeIndex
                ? 'text-green-600 dark:text-green-400'
                : i === activeIndex
                ? 'text-primary-600 dark:text-primary-400 font-medium'
                : 'text-gray-400'
            }`}
          >
            {i < activeIndex ? (
              <Check className="w-4 h-4" />
            ) : i === activeIndex ? (
              <Loader2 className="w-4 h-4 animate-spin" />
            ) : (
              <div className="w-4 h-4" />
            )}
            {stage.label}
          </div>
        ))}
      </div>

      <p className="text-sm text-gray-500 dark:text-gray-400 mt-6">
        This typically takes 30-60 seconds
      </p>
    </div>
  );
}
