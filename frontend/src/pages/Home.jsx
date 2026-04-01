import { useVerification } from '../hooks/useVerification';
import VerifyForm from '../components/VerifyForm';
import ResultsCard from '../components/ResultsCard';
import LoadingState from '../components/LoadingState';
import ErrorState from '../components/ErrorState';

export default function Home() {
  const { verifyAsync, reset, isLoading, result, error, status } = useVerification();

  const handleSubmit = (text) => {
    verifyAsync(text);
  };

  const handleReset = () => {
    reset();
  };

  return (
    <div className="max-w-4xl mx-auto space-y-8">
      {/* Hero Section */}
      <div className="text-center mb-8">
        <h1 className="text-4xl font-bold text-gray-900 dark:text-white mb-4">
          AI-Powered Fake News Detection
        </h1>
        <p className="text-lg text-gray-600 dark:text-gray-400 max-w-2xl mx-auto">
          Verify news articles, social media posts, and claims using our multi-agent AI system.
          We extract claims, search multiple sources, gather evidence, and provide confidence-scored verdicts.
        </p>
      </div>

      {/* Main Content */}
      {!result && !isLoading && !error && (
        <VerifyForm onSubmit={handleSubmit} isLoading={isLoading} />
      )}

      {isLoading && <LoadingState status={status} />}

      {error && !isLoading && (
        <ErrorState error={error} onRetry={handleReset} />
      )}

      {result && !isLoading && (
        <>
          <ResultsCard result={result} />
          <div className="text-center">
            <button onClick={handleReset} className="btn-secondary">
              Verify Another
            </button>
          </div>
        </>
      )}

      {/* Features Section */}
      {!result && !isLoading && !error && (
        <div className="grid md:grid-cols-3 gap-6 mt-12">
          <div className="card text-center">
            <div className="w-12 h-12 bg-primary-100 dark:bg-primary-900/30 rounded-xl flex items-center justify-center mx-auto mb-4">
              <svg className="w-6 h-6 text-primary-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5H7a2 2 0 00-2 2v12a2 2 0 002 2h10a2 2 0 002-2V7a2 2 0 00-2-2h-2M9 5a2 2 0 002 2h2a2 2 0 002-2M9 5a2 2 0 012-2h2a2 2 0 012 2" />
              </svg>
            </div>
            <h3 className="font-semibold text-gray-900 dark:text-white mb-2">Claim Extraction</h3>
            <p className="text-sm text-gray-600 dark:text-gray-400">
              AI identifies verifiable factual claims from any text automatically
            </p>
          </div>

          <div className="card text-center">
            <div className="w-12 h-12 bg-primary-100 dark:bg-primary-900/30 rounded-xl flex items-center justify-center mx-auto mb-4">
              <svg className="w-6 h-6 text-primary-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
              </svg>
            </div>
            <h3 className="font-semibold text-gray-900 dark:text-white mb-2">Multi-Source Search</h3>
            <p className="text-sm text-gray-600 dark:text-gray-400">
              Searches news, fact-checkers, and web sources for evidence
            </p>
          </div>

          <div className="card text-center">
            <div className="w-12 h-12 bg-primary-100 dark:bg-primary-900/30 rounded-xl flex items-center justify-center mx-auto mb-4">
              <svg className="w-6 h-6 text-primary-600" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 12l2 2 4-4m6 2a9 9 0 11-18 0 9 9 0 0118 0z" />
              </svg>
            </div>
            <h3 className="font-semibold text-gray-900 dark:text-white mb-2">Confidence Scoring</h3>
            <p className="text-sm text-gray-600 dark:text-gray-400">
              AI-powered verdicts with explained confidence scores
            </p>
          </div>
        </div>
      )}
    </div>
  );
}
