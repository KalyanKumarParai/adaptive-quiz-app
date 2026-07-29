import React, { useEffect, useMemo, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  notificationAPI,
  analyticsAPI,
  quizAPI,
  NotificationItem,
  Quiz,
  ScoreSummary,
} from '../services/api';

const StudentDashboard: React.FC = () => {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [quizzes, setQuizzes] = useState<Quiz[]>([]);
  const [summary, setSummary] = useState<ScoreSummary | null>(null);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const loadDashboard = async () => {
      try {
        setLoading(true);
        const [quizResponse, summaryResponse, notificationResponse] = await Promise.all([
          quizAPI.listQuizzes(),
          analyticsAPI.getScoreSummary(),
          notificationAPI.list(),
        ]);

        const publishedQuizzes = (quizResponse.data || []).filter((quiz) => quiz.is_published);
        setQuizzes(publishedQuizzes);
        setSummary(summaryResponse.data);
        setNotifications(notificationResponse.data.slice(0, 5));
      } catch (err) {
        setError('Unable to load your dashboard right now.');
      } finally {
        setLoading(false);
      }
    };

    loadDashboard();
  }, []);

  const unreadCount = useMemo(() => notifications.filter((item) => !item.is_read).length, [notifications]);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const handleMarkAllRead = async () => {
    await notificationAPI.markAllRead();
    setNotifications((current) => current.map((item) => ({ ...item, is_read: true })));
  };

  if (loading) {
    return <div className="loading-shell">Loading quizzes and progress...</div>;
  }

  return (
    <div className="page-shell">
      <header className="page-header">
        <div>
          <p className="eyebrow">Student Workspace</p>
          <h1>Welcome back, {user?.first_name || user?.username}</h1>
          <p className="page-copy">Take adaptive quizzes, watch your skill level move, and review recent results.</p>
        </div>
        <div className="header-actions">
          <button className="btn btn-secondary" onClick={() => navigate('/profile')}>
            Profile
          </button>
          <button className="btn btn-secondary" onClick={() => navigate('/analytics')}>
            View analytics
          </button>
          <button className="btn btn-ghost" onClick={handleLogout}>
            Logout
          </button>
        </div>
      </header>

      {error ? <div className="alert error-alert">{error}</div> : null}

      <section className="metric-grid">
        <article className="metric-card">
          <span>Available quizzes</span>
          <strong>{quizzes.length}</strong>
        </article>
        <article className="metric-card">
          <span>Completed quizzes</span>
          <strong>{summary?.total_quizzes ?? 0}</strong>
        </article>
        <article className="metric-card">
          <span>Average accuracy</span>
          <strong>{summary?.average_accuracy ?? 0}%</strong>
        </article>
        <article className="metric-card">
          <span>Unread notifications</span>
          <strong>{unreadCount}</strong>
        </article>
      </section>

      <main className="content-grid">
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2>Published quizzes</h2>
              <p>Each session adapts difficulty according to your recent answers.</p>
            </div>
          </div>
          <div className="card-grid">
            {quizzes.length === 0 ? (
              <p className="empty-state">No quizzes are available yet.</p>
            ) : (
              quizzes.map((quiz) => (
                <article key={quiz.id} className="quiz-card">
                  <div className="badge-row">
                    <span className="badge accent">Adaptive</span>
                    <span className="badge neutral">{quiz.question_count} questions</span>
                  </div>
                  <h3>{quiz.title}</h3>
                  <p>{quiz.description || 'No description provided yet.'}</p>
                  <button className="btn btn-primary btn-block" onClick={() => navigate(`/quiz/${quiz.id}`)}>
                    Start quiz
                  </button>
                </article>
              ))
            )}
          </div>
        </section>

        <aside className="panel sidebar-panel">
          <div className="panel-header">
            <div>
              <h2>Notifications</h2>
              <p>Schedules, releases, and grading updates.</p>
            </div>
            <button className="text-button" onClick={handleMarkAllRead}>
              Mark all read
            </button>
          </div>
          <div className="notification-list">
            {notifications.length === 0 ? (
              <p className="empty-state">You are all caught up.</p>
            ) : (
              notifications.map((notification) => (
                <article key={notification.id} className={`notification-card ${notification.is_read ? 'read' : 'unread'}`}>
                  <h3>{notification.title}</h3>
                  <p>{notification.message}</p>
                  <span>{new Date(notification.created_at).toLocaleString()}</span>
                </article>
              ))
            )}
          </div>
        </aside>
      </main>
    </div>
  );
};

export default StudentDashboard;
