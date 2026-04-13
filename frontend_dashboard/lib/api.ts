const API_BASE = (process.env.NEXT_PUBLIC_API_BASE_URL || 'http://localhost:9000').replace(/\/$/, '');

function delay(ms: number) {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

async function fetchWithRetry(input: RequestInfo | URL, init?: RequestInit, retries = 2) {
  let lastError: unknown = null;

  for (let attempt = 0; attempt <= retries; attempt += 1) {
    try {
      const response = await fetch(input, init);
      if (response.ok) {
        return response;
      }
      if (response.status >= 500 && attempt < retries) {
        await delay((attempt + 1) * 250);
        continue;
      }
      return response;
    } catch (error) {
      lastError = error;
      if (attempt < retries) {
        await delay((attempt + 1) * 250);
      }
    }
  }

  throw lastError ?? new Error('Network request failed');
}

export function createEventSource() {
  return new EventSource(`${API_BASE}/api/v1/stream`);
}

export async function fetchDashboardAlerts(limit = 10) {
  const response = await fetchWithRetry(`${API_BASE}/api/v1/dashboard/alerts?limit=${limit}`);
  if (!response.ok) {
    throw new Error('Unable to load alert stream');
  }
  return response.json();
}

export async function fetchDashboardSummary() {
  const response = await fetchWithRetry(`${API_BASE}/api/v1/dashboard/summary`);
  if (!response.ok) {
    throw new Error('Unable to load dashboard summary');
  }
  return response.json();
}

export async function fetchTransactions(limit = 10, offset = 0) {
  const response = await fetchWithRetry(`${API_BASE}/api/v1/transactions?limit=${limit}&offset=${offset}`);
  if (!response.ok) {
    throw new Error('Unable to load transactions');
  }
  return response.json();
}

export async function fetchGenAIExplanation(payload: Record<string, unknown>) {
  let response: Response | null = null;
  let lastError: unknown = null;

  for (let attempt = 0; attempt < 3; attempt += 1) {
    try {
      response = await fetch(`${API_BASE}/api/v1/explain`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify(payload),
      });
      if (response.ok) {
        break;
      }
    } catch (error) {
      lastError = error;
    }
    await delay(350 * (attempt + 1));
  }

  if (!response || !response.ok) {
    if (lastError) {
      throw lastError;
    }
    throw new Error('Unable to generate explanation');
  }

  return response.body;
}

export async function submitAnalystAction(payload: { txn_id: string; action: string; notes?: string }) {
  const response = await fetchWithRetry(`${API_BASE}/api/v1/analyst/actions`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json',
    },
    body: JSON.stringify(payload),
  }, 1);

  if (!response.ok) {
    throw new Error('Unable to submit analyst action');
  }

  return response.json();
}

export async function fetchPerformanceSummary(threshold = 0.7) {
  const response = await fetchWithRetry(`${API_BASE}/api/v1/performance/summary?threshold=${threshold}`);
  if (!response.ok) {
    throw new Error('Unable to load performance summary');
  }
  return response.json();
}

export async function fetchGraphNetwork(limit = 600) {
  const response = await fetchWithRetry(`${API_BASE}/api/v1/graph/network?limit=${limit}`);
  if (!response.ok) {
    throw new Error('Unable to load graph network');
  }
  return response.json();
}

export async function fetchObservabilityMetrics() {
  const response = await fetchWithRetry(`${API_BASE}/api/v1/observability/metrics`);
  if (!response.ok) {
    throw new Error('Unable to load observability metrics');
  }
  return response.json();
}

export async function searchTransactions(params: {
  q?: string;
  device_id?: string;
  min_amount?: number;
  max_amount?: number;
  limit?: number;
}) {
  const query = new URLSearchParams();
  if (params.q) query.set('q', params.q);
  if (params.device_id) query.set('device_id', params.device_id);
  if (typeof params.min_amount === 'number') query.set('min_amount', String(params.min_amount));
  if (typeof params.max_amount === 'number') query.set('max_amount', String(params.max_amount));
  query.set('limit', String(params.limit ?? 50));

  const response = await fetchWithRetry(`${API_BASE}/api/v1/investigator/search?${query.toString()}`);
  if (!response.ok) {
    throw new Error('Unable to search transactions');
  }
  return response.json();
}

export async function fetchTransactionDetail(txnId: string) {
  const response = await fetchWithRetry(`${API_BASE}/api/v1/investigator/transactions/${txnId}`);
  if (!response.ok) {
    throw new Error('Unable to load transaction detail');
  }
  return response.json();
}
