import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useAuth } from '../context/AuthContext';
import {
  analyticsAPI,
  notificationAPI,
  questionAPI,
  quizAPI,
  NotificationItem,
  Quiz,
  TeacherDashboardSummary,
} from '../services/api';

interface QuestionForm {
  text: string;
  difficulty_level: number;
  points: number;
  options: Array<{ text: string; is_correct: boolean }>;
}

const emptyQuestionForm: QuestionForm = {
  text: '',
  difficulty_level: 1,
  points: 1,
  options: [
    { text: '', is_correct: true },
    { text: '', is_correct: false },
    { text: '', is_correct: false },
    { text: '', is_correct: false },
  ],
};

const TeacherDashboard: React.FC = () => {
  const navigate = useNavigate();
  const { user, logout } = useAuth();
  const [quizzes, setQuizzes] = useState<Quiz[]>([]);
  const [summary, setSummary] = useState<TeacherDashboardSummary | null>(null);
  const [notifications, setNotifications] = useState<NotificationItem[]>([]);
  const [formData, setFormData] = useState({ title: '', description: '' });
  const [questionForm, setQuestionForm] = useState<QuestionForm>(emptyQuestionForm);
  const [selectedQuizId, setSelectedQuizId] = useState<number | null>(null);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [success, setSuccess] = useState('');

  const loadDashboard = async () => {
    const [quizResponse, summaryResponse, notificationResponse] = await Promise.all([
      quizAPI.listQuizzes(),
      analyticsAPI.getTeacherDashboard(),
      notificationAPI.list(),
    ]);
    setQuizzes(quizResponse.data);
    setSummary(summaryResponse.data);
    setNotifications(notificationResponse.data.slice(0, 6));
  };

  useEffect(() => {
    const bootstrap = async () => {
      try {
        setLoading(true);
        await loadDashboard();
      } catch (err) {
        setError('Unable to load the teacher dashboard.');
      } finally {
        setLoading(false);
      }
    };

    bootstrap();
  }, []);

  const handleLogout = () => {
    logout();
    navigate('/login');
  };

  const handleCreateQuiz = async (event: React.FormEvent) => {
    event.preventDefault();
    setError('');
    setSuccess('');
    setSubmitting(true);

    try {
      await quizAPI.createQuiz(formData);
      setFormData({ title: '', description: '' });
      setSuccess('Quiz created successfully.');
      await loadDashboard();
    } catch (err: any) {
      setError(err.response?.data?.title?.[0] || 'Unable to create quiz.');
    } finally {
      setSubmitting(false);
    }
  };

  const handlePublishQuiz = async (quizId: number) => {
    try {
      await quizAPI.updateQuiz(quizId, { is_published: true });
      setSuccess('Quiz published successfully.');
      await loadDashboard();
    } catch (err) {
      setError('Unable to publish quiz.');
    }
  };

  const handleDeleteQuiz = async (quizId: number) => {
    const confirmed = window.confirm('Delete this quiz and its questions?');
    if (!confirmed) {
      return;
    }

    try {
      await quizAPI.deleteQuiz(quizId);
      setSuccess('Quiz deleted successfully.');
      if (selectedQuizId === quizId) {
        setSelectedQuizId(null);
      }
      await loadDashboard();
    } catch (err) {
      setError('Unable to delete quiz.');
    }
  };

  const handleAddQuestion = async (event: React.FormEvent) => {
    event.preventDefault();
    if (!selectedQuizId) {
      setError('Choose a quiz before adding questions.');
      return;
    }

    setSubmitting(true);
    setError('');
    setSuccess('');

    try {
      const targetQuiz = quizzes.find((quiz) => quiz.id === selectedQuizId);
      await questionAPI.createQuestion({
        quiz: selectedQuizId,
        text: questionForm.text,
        difficulty_level: questionForm.difficulty_level,
        points: questionForm.points,
        order: (targetQuiz?.question_count || 0) + 1,
        options: questionForm.options,
      });
      setQuestionForm(emptyQuestionForm);
      setSuccess('Question added successfully.');
      await loadDashboard();
    } catch (err: any) {
      setError(err.response?.data?.options?.[0] || err.response?.data?.text?.[0] || 'Unable to add question.');
    } finally {
      setSubmitting(false);
    }
  };

  const updateOption = (index: number, field: 'text' | 'is_correct', value: string | boolean) => {
    setQuestionForm((current) => {
      const options = [...current.options];
      options[index] = { ...options[index], [field]: value };
      return { ...current, options };
    });
  };

  if (loading) {
    return <div className="loading-shell">Loading teaching workspace...</div>;
  }

  return (
    <div className="page-shell">
      <header className="page-header">
        <div>
          <p className="eyebrow">Teacher Workspace</p>
          <h1>{user?.first_name || user?.username}, your adaptive quiz hub is ready.</h1>
          <p className="page-copy">Create assessments, publish them to students, and track class performance in one place.</p>
        </div>
        <div className="header-actions">
          <button className="btn btn-secondary" onClick={() => navigate('/profile')}>
            Profile
          </button>
          <button className="btn btn-ghost" onClick={handleLogout}>
            Logout
          </button>
        </div>
      </header>

      {error ? <div className="alert error-alert">{error}</div> : null}
      {success ? <div className="alert success-alert">{success}</div> : null}

      <section className="metric-grid">
        <article className="metric-card">
          <span>Total quizzes</span>
          <strong>{summary?.total_quizzes ?? quizzes.length}</strong>
        </article>
        <article className="metric-card">
          <span>Published</span>
          <strong>{summary?.published_quizzes ?? quizzes.filter((quiz) => quiz.is_published).length}</strong>
        </article>
        <article className="metric-card">
          <span>Total questions</span>
          <strong>{summary?.total_questions ?? 0}</strong>
        </article>
        <article className="metric-card">
          <span>Average learner accuracy</span>
          <strong>{summary?.average_accuracy ?? 0}%</strong>
        </article>
      </section>

      <main className="content-grid teacher-layout">
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2>Create quiz</h2>
              <p>Build the structure first, then add adaptive questions by difficulty level.</p>
            </div>
          </div>
          <form onSubmit={handleCreateQuiz} className="stack-form">
            <div className="form-group">
              <label htmlFor="quiz_title">Quiz title</label>
              <input
                id="quiz_title"
                value={formData.title}
                onChange={(event) => setFormData((current) => ({ ...current, title: event.target.value }))}
                required
              />
            </div>
            <div className="form-group">
              <label htmlFor="quiz_description">Description</label>
              <textarea
                id="quiz_description"
                rows={4}
                value={formData.description}
                onChange={(event) => setFormData((current) => ({ ...current, description: event.target.value }))}
              />
            </div>
            <button className="btn btn-primary" type="submit" disabled={submitting}>
              {submitting ? 'Saving...' : 'Create quiz'}
            </button>
          </form>

          <div className="panel-header space-top">
            <div>
              <h2>Add question</h2>
              <p>Choose a quiz and define options with one or more correct answers.</p>
            </div>
          </div>
          <form onSubmit={handleAddQuestion} className="stack-form">
            <div className="form-group">
              <label htmlFor="target_quiz">Quiz</label>
              <select
                id="target_quiz"
                value={selectedQuizId ?? ''}
                onChange={(event) => setSelectedQuizId(Number(event.target.value))}
                required
              >
                <option value="" disabled>
                  Select a quiz
                </option>
                {quizzes.map((quiz) => (
                  <option key={quiz.id} value={quiz.id}>
                    {quiz.title}
                  </option>
                ))}
              </select>
            </div>
            <div className="form-group">
              <label htmlFor="question_text">Question text</label>
              <textarea
                id="question_text"
                rows={3}
                value={questionForm.text}
                onChange={(event) => setQuestionForm((current) => ({ ...current, text: event.target.value }))}
                required
              />
            </div>
            <div className="form-row">
              <div className="form-group">
                <label htmlFor="difficulty_level">Difficulty</label>
                <select
                  id="difficulty_level"
                  value={questionForm.difficulty_level}
                  onChange={(event) =>
                    setQuestionForm((current) => ({ ...current, difficulty_level: Number(event.target.value) }))
                  }
                >
                  <option value={1}>Easy</option>
                  <option value={2}>Medium</option>
                  <option value={3}>Hard</option>
                </select>
              </div>
              <div className="form-group">
                <label htmlFor="question_points">Points</label>
                <input
                  id="question_points"
                  type="number"
                  min={1}
                  value={questionForm.points}
                  onChange={(event) =>
                    setQuestionForm((current) => ({ ...current, points: Number(event.target.value) }))
                  }
                />
              </div>
            </div>
            <div className="option-editor">
              {questionForm.options.map((option, index) => (
                <div className="option-row" key={`option-${index}`}>
                  <input
                    type="text"
                    value={option.text}
                    placeholder={`Option ${index + 1}`}
                    onChange={(event) => updateOption(index, 'text', event.target.value)}
                    required
                  />
                  <label className="checkbox-label">
                    <input
                      type="checkbox"
                      checked={option.is_correct}
                      onChange={(event) => updateOption(index, 'is_correct', event.target.checked)}
                    />
                    Correct
                  </label>
                </div>
              ))}
            </div>
            <button className="btn btn-primary" type="submit" disabled={submitting}>
              {submitting ? 'Saving...' : 'Add question'}
            </button>
          </form>
        </section>

        <section className="panel">
          <div className="panel-header">
            <div>
              <h2>Your quizzes</h2>
              <p>Publish when ready so students can see them immediately.</p>
            </div>
          </div>
          <div className="stack-list">
            {quizzes.length === 0 ? (
              <p className="empty-state">No quizzes created yet.</p>
            ) : (
              quizzes.map((quiz) => (
                <article className="list-card" key={quiz.id}>
                  <div>
                    <div className="badge-row">
                      <span className={`badge ${quiz.is_published ? 'success' : 'neutral'}`}>
                        {quiz.is_published ? 'Published' : 'Draft'}
                      </span>
                      <span className="badge neutral">{quiz.question_count} questions</span>
                    </div>
                    <h3>{quiz.title}</h3>
                    <p>{quiz.description || 'No description yet.'}</p>
                  </div>
                  <div className="inline-actions">
                    {!quiz.is_published ? (
                      <button className="btn btn-secondary" onClick={() => handlePublishQuiz(quiz.id)}>
                        Publish
                      </button>
                    ) : null}
                    <button className="btn btn-ghost" onClick={() => setSelectedQuizId(quiz.id)}>
                      Add questions
                    </button>
                    <button className="btn btn-danger" onClick={() => handleDeleteQuiz(quiz.id)}>
                      Delete
                    </button>
                  </div>
                </article>
              ))
            )}
          </div>

          <div className="panel-header space-top">
            <div>
              <h2>Recent student results</h2>
              <p>Latest completions across your published and draft assessments.</p>
            </div>
          </div>
          <div className="stack-list">
            {summary?.recent_scores?.length ? (
              summary.recent_scores.map((score) => (
                <article className="result-row" key={score.id}>
                  <div>
                    <h3>{score.quiz_title}</h3>
                    <p>{score.student_username}</p>
                  </div>
                  <div className="result-meta">
                    <strong>{score.accuracy.toFixed(1)}%</strong>
                    <span>
                      {score.total_points}/{score.max_points}
                    </span>
                  </div>
                </article>
              ))
            ) : (
              <p className="empty-state">Student results will appear here after quiz completion.</p>
            )}
          </div>
        </section>

        <aside className="panel sidebar-panel">
          <div className="panel-header">
            <div>
              <h2>Notifications</h2>
              <p>Publishing and submission updates.</p>
            </div>
          </div>
          <div className="notification-list">
            {notifications.length === 0 ? (
              <p className="empty-state">No notifications yet.</p>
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

export default TeacherDashboard;
