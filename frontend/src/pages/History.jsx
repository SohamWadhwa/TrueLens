import { useState, useEffect } from 'react';
import { Trash2, ExternalLink, Loader2 } from 'lucide-react';
import { getHistory, deleteVerification } from '../services/api';
import VerdictBadge from '../components/VerdictBadge';

export default function History() {
  const [history, setHistory] = useState([]);
  const [isLoading, setIsLoading] = useState(true);
  const [error, setError] = useState(null);
  const [page, setPage] = useState(1);
  const [totalPages, setTotalPages] = useState(1);

  const fetchHistory = async () => {
    setIsLoading(true);
    try {
      const data = await getHistory(page, 10);
      setHistory(data.items);
      setTotalPages(Math.ceil(data.total / data.page_size));
    } catch (err) {
      setError(err.message || 'Failed to load history');
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, [page]);

  const handleDelete = async (id) => {
    if (!confirm('Are you sure you want to delete this verification?')) return;

    try {
      await deleteVerification(id);
      setHistory(history.filter((item) => item.id !== id));
    } catch (err) {
      alert('Failed to delete verification');
    }
  };

  const formatDate = (dateString) => {
    return new Date(dateString).toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  if (isLoading) {
    return (
      <div className="flex justify-center items-center py-12">
        <Loader2 className="w-8 h-8 animate-spin text-primary-600" />
      </div>
    );
  }

  if (error) {
    return (
      <div className="card text-center py-12">
        <p className="text-red-500">{error}</p>
        <button onClick={fetchHistory} className="btn-primary mt-4">
          Retry
        </button>
      </div>
    );
  }

  return (
    <div className="max-w-4xl mx-auto">
      <h1 className="text-2xl font-bold text-gray-900 dark:text-white mb-6">
        Verification History
      </h1>

      {history.length === 0 ? (
        <div className="card text-center py-12">
          <p className="text-gray-500 dark:text-gray-400">
            No verifications yet. Go verify some content!
          </p>
          <a href="/" className="btn-primary mt-4 inline-block">
            Start Verifying
          </a>
        </div>
      ) : (
        <>
          <div className="space-y-4">
            {history.map((item) => (
              <div
                key={item.id}
                className="card flex items-center justify-between gap-4"
              >
                <div className="flex-1 min-w-0">
                  <div className="flex items-center gap-3 mb-2">
                    {item.overall_verdict && (
                      <VerdictBadge verdict={item.overall_verdict} size="sm" />
                    )}
                    {item.overall_confidence && (
                      <span className="text-sm text-gray-500 dark:text-gray-400">
                        {item.overall_confidence.toFixed(0)}% confidence
                      </span>
                    )}
                  </div>
                  <p className="text-gray-900 dark:text-white font-medium truncate">
                    {item.input_preview}
                  </p>
                  <div className="flex items-center gap-4 mt-2 text-sm text-gray-500 dark:text-gray-400">
                    <span>{item.claims_count} claims</span>
                    <span>•</span>
                    <span>{formatDate(item.created_at)}</span>
                  </div>
                </div>

                <div className="flex items-center gap-2">
                  <a
                    href={`/?id=${item.id}`}
                    className="p-2 rounded-lg hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors"
                    title="View details"
                  >
                    <ExternalLink className="w-5 h-5 text-gray-500" />
                  </a>
                  <button
                    onClick={() => handleDelete(item.id)}
                    className="p-2 rounded-lg hover:bg-red-100 dark:hover:bg-red-900/30 transition-colors"
                    title="Delete"
                  >
                    <Trash2 className="w-5 h-5 text-red-500" />
                  </button>
                </div>
              </div>
            ))}
          </div>

          {/* Pagination */}
          {totalPages > 1 && (
            <div className="flex justify-center gap-2 mt-6">
              <button
                onClick={() => setPage(Math.max(1, page - 1))}
                disabled={page === 1}
                className="btn-secondary"
              >
                Previous
              </button>
              <span className="px-4 py-2 text-gray-600 dark:text-gray-400">
                Page {page} of {totalPages}
              </span>
              <button
                onClick={() => setPage(Math.min(totalPages, page + 1))}
                disabled={page === totalPages}
                className="btn-secondary"
              >
                Next
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
