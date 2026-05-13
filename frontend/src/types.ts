export interface User {
  id: number;
  name: string;
  email: string;
  created_at: string;
}

export interface Token {
  token?: string;
  access_token: string;
  token_type: string;
  user: User;
}

export interface SearchResult {
  url: string;
  title: string;
  content: string;
  images: string[];
  source_type: string;
  price?: string;
  rating?: string;
  image?: string;
  platform?: string;
  instructor?: string;
  headline?: string;
  summary?: string;
  published_date?: string;
  symptoms?: string;
  causes?: string;
  treatment?: string;
  change?: string;
  description?: string;
  chart_data?: Record<string, unknown>;
}

export interface ChartData {
  topic_kind?: string;
  line_chart?: {
    title?: string;
    x_label?: string;
    y_label?: string;
    data: Array<{ name: string; value: number }>;
  };
  bar_chart?: {
    title?: string;
    x_label?: string;
    y_label?: string;
    data: Array<{ name: string; value: number }>;
  };
  pie_chart?: {
    title?: string;
    data: Array<{ name: string; value: number }>;
  };
}

export interface SentimentAnalysis {
  polarity: number;
  subjectivity: number;
  classification: string;
}

export interface SearchResponse {
  topic: string;
  topic_type: string;
  results: SearchResult[];
  summary: string;
  sentiment: SentimentAnalysis;
  charts_data?: ChartData;
  media_files: string[];
  sources: string[];
  status_message?: string;
  no_results_message?: string;
  search_id?: number;
}

export interface SearchHistoryItem {
  id: number;
  topic: string;
  search_date: string;
  topic_type: string;
  is_successful: boolean;
}

export interface SearchRequest {
  topic: string;
}

export interface UserCreate {
  name: string;
  email: string;
  password: string;
}

export interface UserLogin {
  email: string;
  password: string;
}

export interface EmailRequest {
  search_id: number;
  recipient_email?: string;
}