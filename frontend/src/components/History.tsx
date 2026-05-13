import React, { useEffect, useMemo, useState } from 'react';
import { Clock, Search, Download, Send, Calendar } from 'lucide-react';
import { searchAPI, exportAPI } from '../services/api';
import { SearchHistoryItem, SearchResponse, SearchResult } from '../types';

const History: React.FC = () => {
  const [history, setHistory] = useState<SearchHistoryItem[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [selectedSearch, setSelectedSearch] = useState<SearchHistoryItem | null>(null);
  const [selectedResult, setSelectedResult] = useState<SearchResponse | null>(null);
  const [isResultLoading, setIsResultLoading] = useState(false);
  const [isDownloading, setIsDownloading] = useState<number | null>(null);
  const [isEmailing, setIsEmailing] = useState<number | null>(null);
  useEffect(() => {
    loadHistory();
  }, []);

  const loadHistory = async () => {
    setIsLoading(true);
    try {
      const data = await searchAPI.getHistory(100);
      setHistory(data);
    } catch (err) {
      console.error('Failed to load history');
    } finally {
      setIsLoading(false);
    }
  };

  const loadSearchResult = async (searchId: number) => {
    setIsResultLoading(true);
    try {
      const data = await searchAPI.getResult(searchId);
      setSelectedResult(data);
    } catch (err) {
      console.error('Failed to load selected search result', err);
      setSelectedResult(null);
    } finally {
      setIsResultLoading(false);
    }
  };

  const handleDownloadPDF = async (searchId: number) => {
    setIsDownloading(searchId);
    try {
      const blob = await exportAPI.downloadPDF(searchId);
      const url = window.URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `research_report_${searchId}.pdf`;
      document.body.appendChild(a);
      a.click();
      window.URL.revokeObjectURL(url);
      document.body.removeChild(a);
    } catch (err) {
      console.error('Failed to download PDF');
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
      console.error('Failed to send email');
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
      minute: '2-digit'
    });
  };

  const getTopicTypeIcon = (topicType: string) => {
    switch (topicType) {
      case 'medical': return '🏥';
      case 'finance': return '📈';
      default: return '📄';
    }
  };

  const mediaImages = useMemo(() => {
    if (!selectedResult) {
      return [];
    }

    const fromResults = selectedResult.results.flatMap((result: SearchResult) => result.images ?? []);
    return Array.from(new Set([...selectedResult.media_files, ...fromResults])).filter(Boolean);
  }, [selectedResult]);

  return (
    <div className="min-h-screen bg-background">
      <div className="max-w-7xl mx-auto p-6 lg:p-8">
        <div className="mb-8">
          <h1 className="text-3xl font-bold text-gray-900 mb-2">Search History</h1>
          <p className="text-gray-600">View and manage your previous research sessions</p>
        </div>

        {isLoading ? (
          <div className="card text-center py-12">
            <Clock className="w-12 h-12 text-primary mx-auto mb-4 animate-spin" />
            <p className="text-gray-600">Loading your search history...</p>
          </div>
        ) : history.length === 0 ? (
          <div className="card text-center py-12">
            <Search className="w-12 h-12 text-gray-400 mx-auto mb-4" />
            <h3 className="text-lg font-semibold text-gray-900 mb-2">No Search History</h3>
            <p className="text-gray-600 mb-6">Start your first research by searching for any topic</p>
            <button
              onClick={() => window.location.href = '/dashboard'}
              className="btn-primary px-6 py-3"
            >
              Start Searching
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 lg:grid-cols-3 gap-8">
            {/* History List */}
            <div className="lg:col-span-1">
              <div className="card">
                <h2 className="text-xl font-semibold text-gray-900 mb-4 flex items-center">
                  <Clock className="w-5 h-5 mr-2" />
                  Recent Searches
                </h2>
                <div className="space-y-3">
                  {history.map((item) => (
                    <div
                      key={item.id}
                      className={`p-4 rounded-lg cursor-pointer transition-all ${
                        selectedSearch?.id === item.id
                          ? 'bg-primary/10 border-2 border-primary'
                          : 'bg-gray-50 hover:bg-gray-100'
                      }`}
                      onClick={() => {
                        setSelectedSearch(item);
                        void loadSearchResult(item.id);
                      }}
                    >
                      <div className="flex items-start justify-between">
                        <div className="flex-1">
                          <h3 className="font-medium text-gray-900 mb-1">{item.topic}</h3>
                          <div className="flex items-center space-x-2 text-sm text-gray-500">
                            <span>{getTopicTypeIcon(item.topic_type)}</span>
                            <span>{item.topic_type}</span>
                            <span>•</span>
                            <Calendar className="w-4 h-4" />
                            <span>{formatDate(item.search_date)}</span>
                          </div>
                        </div>
                        <div className="flex space-x-2">
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              handleDownloadPDF(item.id);
                            }}
                            disabled={isDownloading === item.id}
                            className="p-2 text-gray-400 hover:text-primary transition-colors"
                          >
                            {isDownloading === item.id ? (
                              <Clock className="w-4 h-4 animate-spin" />
                            ) : (
                              <Download className="w-4 h-4" />
                            )}
                          </button>
                          <button
                            onClick={(e) => {
                              e.stopPropagation();
                              handleSendEmail(item.id);
                            }}
                            disabled={isEmailing === item.id}
                            className="p-2 text-gray-400 hover:text-primary transition-colors"
                          >
                            {isEmailing === item.id ? (
                              <Clock className="w-4 h-4 animate-spin" />
                            ) : (
                              <Send className="w-4 h-4" />
                            )}
                          </button>
                        </div>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            </div>

            {/* Selected Search Details */}
            <div className="lg:col-span-2">
              {selectedSearch ? (
                <div className="card">
                  <div className="flex items-center justify-between mb-6">
                    <div>
                      <h2 className="text-2xl font-bold text-gray-900">{selectedSearch.topic}</h2>
                      <div className="flex items-center space-x-2 text-sm text-gray-500 mt-1">
                        <span>{getTopicTypeIcon(selectedSearch.topic_type)}</span>
                        <span>{selectedSearch.topic_type}</span>
                        <span>•</span>
                        <Calendar className="w-4 h-4" />
                        <span>{formatDate(selectedSearch.search_date)}</span>
                      </div>
                    </div>
                    <div className="flex space-x-3">
                      <button
                        onClick={() => handleDownloadPDF(selectedSearch.id)}
                        disabled={isDownloading === selectedSearch.id}
                        className="btn-primary flex items-center space-x-2 px-4 py-2"
                      >
                        {isDownloading === selectedSearch.id ? (
                          <Clock className="w-4 h-4 animate-spin" />
                        ) : (
                          <Download className="w-4 h-4" />
                        )}
                        <span>Download PDF</span>
                      </button>
                      <button
                        onClick={() => handleSendEmail(selectedSearch.id)}
                        disabled={isEmailing === selectedSearch.id}
                        className="btn-accent flex items-center space-x-2 px-4 py-2"
                      >
                        {isEmailing === selectedSearch.id ? (
                          <Clock className="w-4 h-4 animate-spin" />
                        ) : (
                          <Send className="w-4 h-4" />
                        )}
                        <span>Send Email</span>
                      </button>
                    </div>
                  </div>

                  {isResultLoading ? (
                    <div className="text-center py-10">
                      <Clock className="w-8 h-8 text-primary mx-auto mb-3 animate-spin" />
                      <p className="text-gray-600">Loading result details...</p>
                    </div>
                  ) : selectedResult ? (
                    <div className="space-y-6">
                      <div>
                        <h3 className="text-lg font-semibold text-gray-900 mb-2">AI Summary</h3>
                        <p className="text-gray-700 whitespace-pre-wrap">{selectedResult.summary || 'No summary available.'}</p>
                      </div>

                      <div>
                        <h3 className="text-lg font-semibold text-gray-900 mb-3">Images</h3>
                        {mediaImages.length === 0 ? (
                          <p className="text-gray-600">No images found for this search.</p>
                        ) : (
                          <div className="grid grid-cols-2 md:grid-cols-3 gap-3">
                            {mediaImages.map((imageUrl, index) => (
                              <a key={`${imageUrl}-${index}`} href={imageUrl} target="_blank" rel="noreferrer">
                                <img
                                  src={imageUrl}
                                  alt={`History result image ${index + 1}`}
                                  className="w-full h-28 object-cover rounded-lg border border-gray-200"
                                  loading="lazy"
                                />
                              </a>
                            ))}
                          </div>
                        )}
                      </div>

                      <div>
                        <h3 className="text-lg font-semibold text-gray-900 mb-3">Sources</h3>
                        {selectedResult.sources.length === 0 ? (
                          <p className="text-gray-600">No sources available.</p>
                        ) : (
                          <ul className="list-disc pl-5 space-y-2">
                            {selectedResult.sources.map((source, index) => (
                              <li key={`${source}-${index}`}>
                                <a
                                  href={source}
                                  target="_blank"
                                  rel="noreferrer"
                                  className="text-primary hover:underline break-all"
                                >
                                  {source}
                                </a>
                              </li>
                            ))}
                          </ul>
                        )}
                      </div>
                    </div>
                  ) : (
                    <p className="text-gray-600">Unable to load details for this history item.</p>
                  )}
                </div>
              ) : (
                <div className="card text-center py-16">
                  <Search className="w-16 h-16 text-gray-300 mx-auto mb-4" />
                  <h3 className="text-lg font-semibold text-gray-900 mb-2">Select a Search</h3>
                  <p className="text-gray-600">Click on any search from the list to view details</p>
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default History;