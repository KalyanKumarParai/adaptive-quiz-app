import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { Bar, Doughnut, Line } from 'react-chartjs-2';
import {
  ArcElement,
  BarElement,
  CategoryScale,
  Chart as ChartJS,
  Legend,
  LinearScale,
  LineElement,
  PointElement,
  Title,
  Tooltip,
} from 'chart.js';
import { analyticsAPI, DifficultyTracking, Score, ScoreSummary } from '../services/api';

ChartJS.register(CategoryScale, LinearScale, PointElement, LineElement, BarElement, ArcElement, Title, Tooltip, Legend);

const Analytics: React.FC = () => {
  const navigate = useNavigate();
  const [scores, setScores] = useState<Score[]>([]);
  const [difficulty, setDifficulty] = useState<DifficultyTracking[]>([]);
  const [summary, setSummary] = useState<ScoreSummary | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  useEffect(() => {
    const loadAnalytics = async () => {
      try {
        setLoading(true);
        const [scoreResponse, difficultyResponse, summaryResponse] = await Promise.all([
          analyticsAPI.getScores(),
          analyticsAPI.getDifficultyTracking(),
          analyticsAPI.getScoreSummary(),
        ]);
        setScores(scoreResponse.data);
        setDifficulty(difficultyResponse.data);
        setSummary(summaryResponse.data);
      } catch (err) {
        setError('Unable to load analytics.');
      } finally {
        setLoading(false);
      }
    };

    loadAnalytics();
  }, []);

  if (loading) {
    return <div className="loading-shell">Loading analytics...</div>;
  }

  const orderedScores = [...scores].sort(
    (left, right) => new Date(left.completed_at).getTime() - new Date(right.completed_at).getTime()
  );

  const progressData = {
    labels: orderedScores.map((score) => score.quiz_title),
    datasets: [
      {
        label: 'Accuracy (%)',
        data: orderedScores.map((score) => score.accuracy),
        borderColor: '#0f766e',
        backgroundColor: 'rgba(15, 118, 110, 0.16)',
        fill: true,
        tension: 0.35,
      },
    ],
  };

  const scoreData = {
    labels: scores.map((score) => score.quiz_title),
    datasets: [
      {
        label: 'Points earned',
        data: scores.map((score) => score.total_points),
        backgroundColor: '#d97706',
      },
      {
        label: 'Maximum points',
        data: scores.map((score) => score.max_points),
        backgroundColor: '#1d4ed8',
      },
    ],
  };

  const difficultyData = {
    labels: ['Easy', 'Medium', 'Hard'],
    datasets: [
      {
        data: [
          difficulty.filter((item) => item.current_difficulty_level === 1).length,
          difficulty.filter((item) => item.current_difficulty_level === 2).length,
          difficulty.filter((item) => item.current_difficulty_level === 3).length,
        ],
        backgroundColor: ['#22c55e', '#f59e0b', '#ef4444'],
      },
    ],
  };

  return (
    <div className="page-shell">
      <header className="page-header">
        <div>
          <p className="eyebrow">Analytics</p>
          <h1>Track how the adaptive engine is responding to your performance.</h1>
          <p className="page-copy">Review accuracy trends, score distribution, and current difficulty placement by quiz.</p>
        </div>
        <div className="header-actions">
          <button className="btn btn-secondary" onClick={() => navigate('/student-dashboard')}>
            Back to dashboard
          </button>
        </div>
      </header>

      {error ? <div className="alert error-alert">{error}</div> : null}

      <section className="metric-grid">
        <article className="metric-card">
          <span>Total quizzes</span>
          <strong>{summary?.total_quizzes ?? 0}</strong>
        </article>
        <article className="metric-card">
          <span>Average accuracy</span>
          <strong>{summary?.average_accuracy ?? 0}%</strong>
        </article>
        <article className="metric-card">
          <span>Overall accuracy</span>
          <strong>{summary?.overall_accuracy ?? 0}%</strong>
        </article>
        <article className="metric-card">
          <span>Total points</span>
          <strong>
            {summary?.total_points ?? 0}/{summary?.max_points ?? 0}
          </strong>
        </article>
      </section>

      <div className="content-grid analytics-layout">
        <section className="panel">
          <div className="panel-header">
            <div>
              <h2>Accuracy trend</h2>
              <p>See how your quiz results change over time.</p>
            </div>
          </div>
          {scores.length ? <Line data={progressData} /> : <p className="empty-state">Take a quiz to generate trend data.</p>}
        </section>

        <section className="panel">
          <div className="panel-header">
            <div>
              <h2>Score comparison</h2>
              <p>Compare achieved points against each quiz maximum.</p>
            </div>
          </div>
          {scores.length ? <Bar data={scoreData} /> : <p className="empty-state">No score data available yet.</p>}
        </section>

        <section className="panel">
          <div className="panel-header">
            <div>
              <h2>Difficulty placement</h2>
              <p>Current adaptive level per tracked quiz.</p>
            </div>
          </div>
          {difficulty.length ? <Doughnut data={difficultyData} /> : <p className="empty-state">Difficulty tracking appears after quiz participation.</p>}
        </section>

        <section className="panel">
          <div className="panel-header">
            <div>
              <h2>Detailed results</h2>
              <p>Each completed quiz with its final score.</p>
            </div>
          </div>
          {scores.length === 0 ? (
            <p className="empty-state">No results yet.</p>
          ) : (
            <div className="stack-list">
              {scores.map((score) => (
                <article className="result-row" key={score.id}>
                  <div>
                    <h3>{score.quiz_title}</h3>
                    <p>{new Date(score.completed_at).toLocaleString()}</p>
                  </div>
                  <div className="result-meta">
                    <strong>{score.accuracy.toFixed(1)}%</strong>
                    <span>
                      {score.total_points}/{score.max_points}
                    </span>
                  </div>
                </article>
              ))}
            </div>
          )}
        </section>
      </div>
    </div>
  );
};

export default Analytics;
