import React, { useEffect, useMemo, useState } from 'react';
import { Calendar, Clock, Download, Search, Send } from 'lucide-react';
import {
  LineChart,
  Line,
  BarChart,
  Bar,
  PieChart,
  Pie,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import { exportAPI, searchAPI } from '../services/api';
import { ChartData, SearchHistoryItem, SearchResponse, SearchResult } from '../types';

const EXAMPLE_TOPICS = [
  'Latest AI tools for students',
  'Tesla stock outlook',
  'Best treatment for hand pain',
  'Climate change solutions',
  'Top data science courses 2026',
];

const PIE_COLORS = ['#8884d8', '#82ca9d', '#ffc658', '#ff8042', '#8dd1e1', '#a4de6c'];

const Dashboard: React.FC = () => {
  const [topic, setTopic] = useState('');
  const [history, setHistory] = useState<SearchHistoryItem[]>([]);
  const [selectedHistoryId, setSelectedHistoryId] = useState<number | null>(null);
  const [activeResult, setActiveResult] = useState<SearchResponse | null>(null);
  const [isSearching, setIsSearching] = useState(false);
  const [isHistoryLoading, setIsHistoryLoading] = useState(true);
  const [isResultLoading, setIsResultLoading] = useState(false);
  const [isDownloading, setIsDownloading] = useState<number | null>(null);
  const [isEmailing, setIsEmailing] = useState<number | null>(null);
  const [error, setError] = useState<string>('');

  useEffect(() => {
    void loadHistory();
  }, []);

  useEffect(() => {
    if (window.location.hash === '#history-sidebar') {
      document.getElementById('history-sidebar')?.scrollIntoView({ behavior: 'smooth', block: 'start' });
    }
  }, []);

  const mediaImages = useMemo(() => {
    if (!activeResult) {
      return [];
    }

    const fromResults = (activeResult.results ?? []).flatMap((result: SearchResult | null | undefined) => result?.images ?? []);
    const mediaFiles = activeResult.media_files ?? [];
    return Array.from(new Set([...(mediaFiles ?? []), ...fromResults])).filter(Boolean);
  }, [activeResult]);

  const chartData = useMemo(() => {
    return activeResult?.charts_data ?? null;
  }, [activeResult]);

  const hasChartData = useMemo(() => {
    if (!chartData) {
      return false;
    }

    const line = chartData.line_chart?.data?.length ?? 0;
    const bar = chartData.bar_chart?.data?.length ?? 0;
    const pie = chartData.pie_chart?.data?.length ?? 0;
    return line > 0 || bar > 0 || pie > 0;
  }, [chartData]);

  const renderLineChart = (
    data: NonNullable<ChartData['line_chart']>,
    fallbackTitle: string,
    defaultYLabel: string
  ) => {
    if (!data.data?.length) {
      return null;
    }

    return (
      <div className="border border-gray-200 rounded-lg p-4">
        <h4 className="font-semibold text-gray-900 mb-2">{data.title || fallbackTitle}</h4>
        <p className="text-xs text-gray-500 mb-3">X: {data.x_label || 'Category'} | Y: {data.y_label || defaultYLabel}</p>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={data.data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="name" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="value" stroke="#8884d8" />
          </LineChart>
        </ResponsiveContainer>
      </div>
    );
  };

  const renderBarChart = (
    data: NonNullable<ChartData['bar_chart']>,
    fallbackTitle: string,
    defaultYLabel: string
  ) => {
    if (!data.data?.length) {
      return null;
    }

    return (
      <div className="border border-gray-200 rounded-lg p-4">
        <h4 className="font-semibold text-gray-900 mb-2">{data.title || fallbackTitle}</h4>
        <p className="text-xs text-gray-500 mb-3">X: {data.x_label || 'Category'} | Y: {data.y_label || defaultYLabel}</p>
        <ResponsiveContainer width="100%" height={300}>
          <BarChart data={data.data}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="name" />
            <YAxis />
            <Tooltip />
            <Legend />
            <Bar dataKey="value" fill="#82ca9d" />
          </BarChart>
        </ResponsiveContainer>
      </div>
    );
  };

  const renderPieChart = (data: NonNullable<ChartData['pie_chart']>, fallbackTitle: string) => {
    if (!data.data?.length) {
      return null;
    }

    return (
      <div className="border border-gray-200 rounded-lg p-4">
        <h4 className="font-semibold text-gray-900 mb-2">{data.title || fallbackTitle}</h4>
        <ResponsiveContainer width="100%" height={320}>
          <PieChart>
            <Pie data={data.data} dataKey="value" nameKey="name" cx="50%" cy="50%" outerRadius={100} fill="#8884d8" label />
            <Tooltip />
            <Legend />
          </PieChart>
        </ResponsiveContainer>
        <div className="flex flex-wrap gap-2 mt-2">
          {data.data.map((segment, index) => (
            <span
              key={`${segment.name}-${index}`}
              className="text-xs px-2 py-1 rounded"
              style={{ backgroundColor: `${PIE_COLORS[index % PIE_COLORS.length]}33`, color: '#374151' }}
            >
              {segment.name}: {segment.value}
            </span>
          ))}
        </div>
      </div>
    );
  };

  const loadHistory = async () => {
    setIsHistoryLoading(true);
    try {
      const data = await searchAPI.getHistory(100);
      setHistory(data);
    } catch (err) {
      console.error('Failed to load history', err);
    } finally {
      setIsHistoryLoading(false);
    }
  };

  const loadSearchById = async (searchId: number) => {
    setSelectedHistoryId(searchId);
    setIsResultLoading(true);
    setError('');
    try {
      const data = await searchAPI.getResult(searchId);
      console.log('[UI DEBUG] Loaded search result', data);
      setActiveResult({
        ...data,
        results: data.results ?? [],
        sources: data.sources ?? [],
        media_files: data.media_files ?? [],
        charts_data: data.charts_data ?? null,
      });
      setTopic(data.topic ?? '');
    } catch (err) {
      console.error('Failed to load search result', err);
      setError('Failed to load selected history item. Please try again.');
    } finally {
      setIsResultLoading(false);
    }
  };

  const handleSearch = async (value: string = topic) => {
    if (!value.trim()) {
      return;
    }

    setIsSearching(true);
    setError('');
    setSelectedHistoryId(null);
    try {
      const response = await searchAPI.performSearch({ topic: value.trim() });
      console.log('[UI DEBUG] Search response', response);
      setActiveResult({
        ...response,
        results: response.results ?? [],
        sources: response.sources ?? [],
        media_files: response.media_files ?? [],
        charts_data: response.charts_data ?? null,
      });
      setTopic(response.topic ?? value.trim());
      if (response.search_id) {
        setSelectedHistoryId(response.search_id);
      }
      await loadHistory();
    } catch (err) {
      console.error('Search failed', err);
      setError('Search failed. Please try again.');
    } finally {
      setIsSearching(false);
    }
  };

  const handleDownloadPDF = async (searchId: number) => {
    setIsDownloading(searchId);
    try {
      const blob = await exportAPI.downloadPDF(searchId);
      const url = window.URL.createObjectURL(blob);
      const anchor = document.createElement('a');
      anchor.href = url;
      anchor.download = `research_report_${searchId}.pdf`;
      document.body.appendChild(anchor);
      anchor.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(anchor);
    } catch (err) {
      console.error('Failed to download PDF', err);
      alert('Unable to download PDF right now.');
    } finally {
      setIsDownloading(null);
    }
  };

  const handleSendEmail = async (searchId: number) => {
    setIsEmailing(searchId);
    try {
      await exportAPI.sendEmail({ search_id: searchId });
      alert('Report sent to your email!');
    } catch (err) {
      console.error('Failed to send email', err);
      alert('Failed to send email. Please try again.');
    } finally {
      setIsEmailing(null);
    }
  };

  const formatDate = (dateString: string) => {
    const date = new Date(dateString);
    return date.toLocaleDateString('en-US', {
      year: 'numeric',
      month: 'short',
      day: 'numeric',
      hour: '2-digit',
      minute: '2-digit',
    });
  };

  const getPlatformIcon = (platform?: string) => {
    if (!platform) return '🌐';

    const platformLower = platform.toLowerCase();
    if (platformLower.includes('amazon')) return '🛒';
    if (platformLower.includes('flipkart')) return '🛍️';
    if (platformLower.includes('myntra')) return '👗';
    if (platformLower.includes('coursera')) return '🎓';
    if (platformLower.includes('udemy')) return '📚';
    if (platformLower.includes('youtube')) return '📺';
    if (platformLower.includes('github')) return '💻';
    if (platformLower.includes('stackoverflow')) return '❓';
    if (platformLower.includes('medium')) return '✍️';
    if (platformLower.includes('wikipedia')) return '📖';
    if (platformLower.includes('bbc')) return '📰';
    if (platformLower.includes('ndtv')) return '📡';
    if (platformLower.includes('google')) return '🔍';
    if (platformLower.includes('yahoo')) return '📊';
    return '🌐';
  };
const getTopicTypeIcon = (type?: string) => {
  if (!type) return '📄';

  const lower = type.toLowerCase();

  if (lower.includes('finance')) return '📈';
  if (lower.includes('health')) return '🩺';
  if (lower.includes('course')) return '🎓';
  if (lower.includes('tech')) return '💻';
  if (lower.includes('news')) return '📰';
  if (lower.includes('ecommerce')) return '🛒';

  return '📄';
};
  return (
    <div className="min-h-screen bg-background p-4 sm:p-6 lg:p-8">
      <div className="max-w-7xl mx-auto grid grid-cols-1 lg:grid-cols-4 gap-6">
        <aside id="history-sidebar" className="lg:col-span-1">
          <div className="card sticky top-24">
            <h2 className="text-xl font-semibold text-gray-900 mb-4">Search History</h2>

            {isHistoryLoading ? (
              <div className="text-center py-8">
                <Clock className="w-8 h-8 text-primary mx-auto mb-3 animate-spin" />
                <p className="text-sm text-gray-600">Loading history...</p>
              </div>
            ) : history.length === 0 ? (
              <p className="text-sm text-gray-600">No history yet. Run your first search.</p>
            ) : (
              <div className="space-y-2 max-h-[70vh] overflow-y-auto pr-1">
                {history.map((item) => (
                  <button
                    key={item.id}
                    type="button"
                    onClick={() => void loadSearchById(item.id)}
                    className={`w-full text-left p-3 rounded-lg border transition-colors ${
                      selectedHistoryId === item.id
                        ? 'border-primary bg-primary/10'
                        : 'border-gray-200 bg-gray-50 hover:bg-gray-100'
                    }`}
                  >
                    <p className="font-medium text-gray-900 line-clamp-2">{item.topic}</p>
                    <p className="text-xs text-gray-500 mt-1 flex items-center gap-1">
                      <Calendar className="w-3 h-3" />
                      {formatDate(item.search_date)}
                    </p>
                  </button>
                ))}
              </div>
            )}
          </div>
        </aside>

        <main className="lg:col-span-3 space-y-6">
          <section className="card">
            <h1 className="text-2xl font-bold text-gray-900 mb-4">Research Dashboard</h1>
            <div className="flex flex-col sm:flex-row gap-3">
              <input
                type="text"
                value={topic}
                onChange={(event) => setTopic(event.target.value)}
                onKeyDown={(event) => {
                  if (event.key === 'Enter') {
                    event.preventDefault();
                    void handleSearch();
                  }
                }}
                className="input-field"
                placeholder="Enter a topic to research..."
              />
              <button
                type="button"
                onClick={() => void handleSearch()}
                disabled={isSearching || !topic.trim()}
                className="btn-primary px-6 py-2 flex items-center justify-center gap-2 disabled:opacity-70"
              >
                {isSearching ? <Clock className="w-4 h-4 animate-spin" /> : <Search className="w-4 h-4" />}
                Search
              </button>
            </div>

            <div className="mt-4">
              <p className="text-sm text-gray-600 mb-2">Try an example topic:</p>
              <div className="flex flex-wrap gap-2">
                {EXAMPLE_TOPICS.map((example) => (
                  <button
                    key={example}
                    type="button"
                    onClick={() => {
                      setTopic(example);
                      void handleSearch(example);
                    }}
                    className="px-3 py-1.5 rounded-full text-sm bg-gray-100 hover:bg-gray-200 text-gray-700"
                  >
                    {example}
                  </button>
                ))}
              </div>
            </div>

            {error && <p className="mt-4 text-sm text-red-600">{error}</p>}
          </section>

          {(isResultLoading || isSearching) && (
            <section className="card text-center py-12">
              <Clock className="w-10 h-10 text-primary mx-auto mb-3 animate-spin" />
              <p className="text-gray-600">Fetching results...</p>
            </section>
          )}

          {activeResult && !isResultLoading && !isSearching && (
            <>
              <section className="card">
                <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4 mb-4">
                  <div>
                    <h2 className="text-xl font-bold text-gray-900">{activeResult.topic || 'Untitled topic'}</h2>
                    <p className="text-sm text-gray-600 mt-1">
                      {getTopicTypeIcon(activeResult.topic_type)} {activeResult.topic_type || 'general'}
                    </p>
                  </div>

                  {activeResult.search_id ? (
                    <div className="flex gap-3">
                      <button
                        type="button"
                        className="btn-primary px-4 py-2 flex items-center gap-2"
                        onClick={() => void handleDownloadPDF(activeResult.search_id as number)}
                        disabled={isDownloading === activeResult.search_id}
                      >
                        {isDownloading === activeResult.search_id ? (
                          <Clock className="w-4 h-4 animate-spin" />
                        ) : (
                          <Download className="w-4 h-4" />
                        )}
                        Download PDF
                      </button>
                      <button
                        type="button"
                        className="btn-accent px-4 py-2 flex items-center gap-2"
                        onClick={() => void handleSendEmail(activeResult.search_id as number)}
                        disabled={isEmailing === activeResult.search_id}
                      >
                        {isEmailing === activeResult.search_id ? (
                          <Clock className="w-4 h-4 animate-spin" />
                        ) : (
                          <Send className="w-4 h-4" />
                        )}
                        Send Email
                      </button>
                    </div>
                  ) : null}
                </div>

                {activeResult.status_message && (
                  <p className="mb-3 text-sm text-primary bg-primary/10 rounded-md p-3">{activeResult.status_message}</p>
                )}
                {activeResult.no_results_message && (
                  <p className="mb-3 text-sm text-amber-700 bg-amber-50 rounded-md p-3">{activeResult.no_results_message}</p>
                )}

                <h3 className="text-lg font-semibold text-gray-900 mb-3">Results</h3>
                {(activeResult.results ?? []).length === 0 ? (
                  <p className="text-gray-600">No detailed results available.</p>
                ) : (
                  <div className="space-y-4">
                    {(activeResult.results ?? []).map((item, index) => {
                      const safeItem = item ?? ({} as SearchResult);
                      return (
                        <article key={`${safeItem.url || safeItem.title || 'result'}-${index}`} className="border border-gray-200 rounded-lg p-4 hover:shadow-md transition-shadow">
                          <div className="flex items-start justify-between gap-4">
                            <div className="flex-1">
                              <div className="flex items-center gap-2 mb-2">
                                {getPlatformIcon(safeItem.source || safeItem.platform)}
                                <h4 className="font-semibold text-gray-900 text-lg">{safeItem.title || safeItem.description || 'Untitled'}</h4>
                              </div>

                              {safeItem.url ? (
                                <a
                                  href={safeItem.url}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="text-sm text-primary hover:underline break-all mb-2 block"
                                >
                                  {safeItem.url}
                                </a>
                              ) : null}

                              <p className="text-sm text-gray-700 whitespace-pre-wrap mb-3">{safeItem.content || safeItem.description || 'No description available.'}</p>

                              {/* Structured data display */}
                              <div className="flex flex-wrap gap-3 text-sm">
                                {safeItem.price && (
                                  <span className="bg-green-100 text-green-800 px-2 py-1 rounded">
                                    Price: {safeItem.price}
                                  </span>
                                )}
                                {safeItem.rating && (
                                  <span className="bg-yellow-100 text-yellow-800 px-2 py-1 rounded">
                                    Rating: {safeItem.rating}
                                  </span>
                                )}
                                {safeItem.instructor && (
                                  <span className="bg-blue-100 text-blue-800 px-2 py-1 rounded">
                                    Instructor: {safeItem.instructor}
                                  </span>
                                )}
                                {safeItem.published_date && (
                                  <span className="bg-purple-100 text-purple-800 px-2 py-1 rounded">
                                    Date: {safeItem.published_date}
                                  </span>
                                )}
                                {safeItem.language && (
                                  <span className="bg-indigo-100 text-indigo-800 px-2 py-1 rounded">
                                    Language: {safeItem.language}
                                  </span>
                                )}
                                {safeItem.source_type && (
                                  <span className="bg-gray-100 text-gray-700 px-2 py-1 rounded capitalize">
                                    {safeItem.source_type}
                                  </span>
                                )}
                              </div>
                            </div>

                            {safeItem.image ? (
                              <div className="flex-shrink-0">
                                <img
                                  src={safeItem.image}
                                  alt={safeItem.title || 'Result image'}
                                  className="w-20 h-20 object-cover rounded-lg border border-gray-200"
                                  loading="lazy"
                                />
                              </div>
                            ) : null}
                          </div>
                        </article>
                      );
                    })}
                  </div>
                )}
              </section>

              <section className="card">
                <h3 className="text-lg font-semibold text-gray-900 mb-2">AI Summary</h3>
                <p className="text-gray-700 whitespace-pre-wrap">{activeResult.summary || 'No summary available.'}</p>
              </section>

              {activeResult.topic_type === 'finance' && hasChartData && chartData && (
                <section className="card">
                  <h3 className="text-lg font-semibold text-gray-900 mb-3">Visualizations</h3>

                  <div className="space-y-4">
                    {chartData.line_chart
                      ? renderLineChart(chartData.line_chart, 'Price Trend', 'Price')
                      : null}
                    {chartData.bar_chart
                      ? renderBarChart(chartData.bar_chart, 'Value Comparison', 'Value')
                      : null}
                  </div>
                </section>
              )}

              <section className="card">
                <h3 className="text-lg font-semibold text-gray-900 mb-3">Images</h3>
                {(mediaImages ?? []).length === 0 ? (
                  <p className="text-gray-600">No images found for this search.</p>
                ) : (
                  <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                    {(mediaImages ?? []).map((imageUrl, index) => (
                      <a key={`${imageUrl}-${index}`} href={imageUrl} target="_blank" rel="noreferrer">
                        <img
                          src={imageUrl}
                          alt={`Search visual ${index + 1}`}
                          className="w-full h-32 object-cover rounded-lg border border-gray-200"
                          loading="lazy"
                        />
                      </a>
                    ))}
                  </div>
                )}
              </section>

              <section className="card">
                <h3 className="text-lg font-semibold text-gray-900 mb-3">Sources</h3>
                {((activeResult.sources ?? []) as string[]).length === 0 ? (
                  <p className="text-gray-600">No sources listed.</p>
                ) : (
                  <ul className="list-disc pl-5 space-y-2">
                    {(activeResult.sources ?? []).map((source, index) => (
                      <li key={`${source || 'source'}-${index}`}>
                        {source ? (
                          <a href={source} target="_blank" rel="noreferrer" className="text-primary hover:underline break-all">
                            {source}
                          </a>
                        ) : (
                          <span className="text-gray-600">Unknown source</span>
                        )}
                      </li>
                    ))}
                  </ul>
                )}
              </section>
            </>
          )}
        </main>
      </div>
    </div>
  );
};

export default Dashboard;
