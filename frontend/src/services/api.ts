import axios from 'axios';

export interface User {
  id: number;
  username: string;
  email: string;
  role: 'student' | 'teacher';
  first_name: string;
  last_name: string;
}

export interface Quiz {
  id: number;
  title: string;
  description: string;
  is_published: boolean;
  question_count: number;
  created_at: string;
  updated_at?: string;
}

export interface Score {
  id: number;
  student?: number;
  student_username?: string;
  quiz: number;
  quiz_title: string;
  total_points: number;
  max_points: number;
  accuracy: number;
  completed_at: string;
}

export interface DifficultyTracking {
  id: number;
  quiz: number;
  quiz_title: string;
  current_difficulty_level: number;
  success_rate_recent: number;
  avg_time_spent: number;
  total_responses: number;
  correct_responses: number;
  updated_at: string;
}

export interface NotificationItem {
  id: number;
  notification_type: string;
  title: string;
  message: string;
  quiz: number | null;
  quiz_title: string | null;
  is_read: boolean;
  created_at: string;
}

export interface ScoreSummary {
  total_quizzes: number;
  total_points: number;
  max_points: number;
  average_accuracy: number;
  overall_accuracy: number;
}

export interface TeacherDashboardSummary {
  total_quizzes: number;
  published_quizzes: number;
  total_questions: number;
  total_attempts: number;
  average_accuracy: number;
  recent_scores: Score[];
}

const API_BASE_URL = process.env.REACT_APP_API_URL || 'http://localhost:8000/api';

const api = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
});

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('access_token');
  if (token) {
    config.headers.Authorization = `Bearer ${token}`;
  }
  return config;
});

api.interceptors.response.use(
  (response) => response,
  async (error) => {
    const originalRequest = error.config;
    if (error.response?.status === 401 && !originalRequest?._retry) {
      originalRequest._retry = true;
      try {
        const refreshToken = localStorage.getItem('refresh_token');
        if (!refreshToken) {
          throw new Error('No refresh token available');
        }
        const response = await axios.post(`${API_BASE_URL}/auth/refresh/`, {
          refresh: refreshToken,
        });
        localStorage.setItem('access_token', response.data.access);
        return api(originalRequest);
      } catch (refreshError) {
        localStorage.removeItem('access_token');
        localStorage.removeItem('refresh_token');
        window.location.href = '/login';
      }
    }
    return Promise.reject(error);
  }
);

export const authAPI = {
  register: (data: Record<string, unknown>) => api.post('/auth/register/', data),
  login: (username: string, password: string) => api.post('/auth/login/', { username, password }),
  getUser: () => api.get<User>('/users/me/'),
  updateUser: (data: Partial<User>) => api.patch<User>('/users/me/', data),
};

export const quizAPI = {
  listQuizzes: () => api.get<Quiz[]>('/quizzes/'),
  getQuiz: (id: number) => api.get(`/quizzes/${id}/`),
  createQuiz: (data: Partial<Quiz>) => api.post<Quiz>('/quizzes/', data),
  updateQuiz: (id: number, data: Partial<Quiz>) => api.patch<Quiz>(`/quizzes/${id}/`, data),
  deleteQuiz: (id: number) => api.delete(`/quizzes/${id}/`),
  startQuiz: (id: number) => api.post(`/quizzes/${id}/start/`),
  nextQuestion: (id: number) => api.post(`/quizzes/${id}/next_question/`),
  submitResponse: (id: number, data: Record<string, unknown>) => api.post(`/quizzes/${id}/submit_response/`, data),
  completeQuiz: (id: number) => api.post(`/quizzes/${id}/complete/`),
};

export const questionAPI = {
  createQuestion: (data: Record<string, unknown>) => api.post('/questions/', data),
  listQuestions: (quizId: number) => api.get(`/questions/?quiz_id=${quizId}`),
};

export const analyticsAPI = {
  getScores: () => api.get<Score[]>('/scores/'),
  getScoreSummary: () => api.get<ScoreSummary>('/scores/summary/'),
  getTeacherDashboard: () => api.get<TeacherDashboardSummary>('/scores/teacher_dashboard/'),
  getDifficultyTracking: () => api.get<DifficultyTracking[]>('/difficulty-tracking/'),
};

export const notificationAPI = {
  list: () => api.get<NotificationItem[]>('/notifications/'),
  unreadCount: () => api.get<{ unread_count: number }>('/notifications/unread_count/'),
  markAsRead: (id: number) => api.post(`/notifications/${id}/mark_as_read/`),
  markAllRead: () => api.post('/notifications/mark_all_read/'),
};

export default api;
