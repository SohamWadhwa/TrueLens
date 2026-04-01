import { useState } from 'react';
import { Search, Loader2, AlertCircle } from 'lucide-react';

export default function VerifyForm({ onSubmit, isLoading }) {
  const [text, setText] = useState('');
  const [charCount, setCharCount] = useState(0);

  const handleTextChange = (e) => {
    const value = e.target.value;
    setText(value);
    setCharCount(value.length);
  };

  const handleSubmit = (e) => {
    e.preventDefault();
    if (text.trim().length >= 10) {
      onSubmit(text.trim());
    }
  };

  const isValid = text.trim().length >= 10;
  const isTooLong = charCount > 50000;

  return (
    <form onSubmit={handleSubmit} className="card">
      <h2 className="text-xl font-semibold text-gray-900 dark:text-white mb-4">
        Verify News or Claims
      </h2>
      
      <div className="space-y-4">
        <div>
          <label htmlFor="text" className="block text-sm font-medium text-gray-700 dark:text-gray-300 mb-2">
            Paste article text or claim to verify
          </label>
          <textarea
            id="text"
            value={text}
            onChange={handleTextChange}
            placeholder="Paste a news article, social media post, or any claim you want to fact-check..."
            className="input-field min-h-[200px] resize-y"
            disabled={isLoading}
            maxLength={50000}
          />
          <div className="flex justify-between mt-2 text-sm">
            <span className={`${charCount < 10 ? 'text-amber-500' : 'text-gray-500 dark:text-gray-400'}`}>
              {charCount < 10 ? `Minimum 10 characters required (${charCount}/10)` : ''}
            </span>
            <span className={`${isTooLong ? 'text-red-500' : 'text-gray-500 dark:text-gray-400'}`}>
              {charCount.toLocaleString()} / 50,000
            </span>
          </div>
        </div>

        {isTooLong && (
          <div className="flex items-center gap-2 text-red-500 text-sm">
            <AlertCircle className="w-4 h-4" />
            <span>Text exceeds maximum length. Please shorten your input.</span>
          </div>
        )}

        <button
          type="submit"
          disabled={!isValid || isTooLong || isLoading}
          className="btn-primary w-full flex items-center justify-center gap-2"
        >
          {isLoading ? (
            <>
              <Loader2 className="w-5 h-5 animate-spin" />
              Analyzing...
            </>
          ) : (
            <>
              <Search className="w-5 h-5" />
              Verify
            </>
          )}
        </button>

        <p className="text-xs text-gray-500 dark:text-gray-400 text-center">
          Our AI will extract claims, search multiple sources, gather evidence, and provide a verdict.
        </p>
      </div>
    </form>
  );
}
