import { useState, useCallback, useRef, useEffect } from 'react';
import { submitVerification, getVerification, verifySync } from '../services/api';

const POLL_INTERVAL = 1500; // Poll every 1.5 seconds for faster status updates

/**
 * Hook for managing verification process
 */
export function useVerification() {
  const [isLoading, setIsLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState(null);
  const [status, setStatus] = useState(null);
  const pollRef = useRef(null);
  const verificationIdRef = useRef(null);

  // Cleanup polling on unmount
  useEffect(() => {
    return () => {
      if (pollRef.current) {
        clearInterval(pollRef.current);
      }
    };
  }, []);

  // Poll for verification result
  const startPolling = useCallback((verificationId) => {
    verificationIdRef.current = verificationId;
    
    // Start with extracting_claims status immediately for better UX
    setStatus('extracting_claims');

    const poll = async () => {
      try {
        const data = await getVerification(verificationId);
        
        // Update status from backend
        if (data.status) {
          setStatus(data.status);
        }

        if (data.status === 'completed' || data.status === 'failed') {
          clearInterval(pollRef.current);
          pollRef.current = null;
          setResult(data);
          setIsLoading(false);

          if (data.status === 'failed') {
            setError(data.error_message || data.error || 'Verification failed');
          }
        }
      } catch (err) {
        console.error('Polling error:', err);
        // Don't stop polling on temporary errors
      }
    };

    // Start polling after a small delay to let backend start processing
    setTimeout(() => {
      poll();
      pollRef.current = setInterval(poll, POLL_INTERVAL);
    }, 500);
  }, []);

  // Submit for async verification
  const verifyAsync = useCallback(async (text, url = null) => {
    setIsLoading(true);
    setResult(null);
    setError(null);
    setStatus('pending');

    try {
      const response = await submitVerification(text, url);
      startPolling(response.id);
    } catch (err) {
      setIsLoading(false);
      setError(err.response?.data?.detail || err.message || 'Failed to submit verification');
    }
  }, [startPolling]);

  // Submit for sync verification (waits for complete result)
  const verify = useCallback(async (text, url = null) => {
    setIsLoading(true);
    setResult(null);
    setError(null);
    setStatus('processing');

    try {
      const data = await verifySync(text, url);
      setResult(data);
      setStatus(data.status);
    } catch (err) {
      setError(err.response?.data?.detail || err.message || 'Verification failed');
    } finally {
      setIsLoading(false);
    }
  }, []);

  // Reset state
  const reset = useCallback(() => {
    if (pollRef.current) {
      clearInterval(pollRef.current);
      pollRef.current = null;
    }
    setIsLoading(false);
    setResult(null);
    setError(null);
    setStatus(null);
  }, []);

  return {
    verify,
    verifyAsync,
    reset,
    isLoading,
    result,
    error,
    status,
  };
}
