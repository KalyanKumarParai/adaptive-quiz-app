import React, { useEffect, useState } from 'react';
import { useNavigate, useParams } from 'react-router-dom';
import { quizAPI } from '../services/api';

interface QuestionOption {
  id: number;
  text: string;
}

interface Question {
  id: number;
  text: string;
  difficulty_level: number;
  options: QuestionOption[];
}

interface CompletedScore {
  total_points: number;
  max_points: number;
  accuracy: number;
}

const QUESTION_LIMIT = 20;

const difficultyLabel = (level: number) => {
  if (level === 1) return 'Easy';
  if (level === 2) return 'Medium';
  return 'Hard';
};

const QuizPlayer: React.FC = () => {
  const { quizId } = useParams<{ quizId: string }>();
  const navigate = useNavigate();
  const [quizTitle, setQuizTitle] = useState('');
  const [currentQuestion, setCurrentQuestion] = useState<Question | null>(null);
  const [questionCount, setQuestionCount] = useState(1);
  const [selectedOption, setSelectedOption] = useState<number | null>(null);
  const [timeSpent, setTimeSpent] = useState(0);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState('');
  const [completedScore, setCompletedScore] = useState<CompletedScore | null>(null);

  useEffect(() => {
    const bootstrapQuiz = async () => {
      if (!quizId) {
        setError('Quiz not found.');
        setLoading(false);
        return;
      }

      try {
        const sessionResponse = await quizAPI.startQuiz(Number(quizId));
        setQuizTitle(sessionResponse.data.quiz_title);
        const questionResponse = await quizAPI.nextQuestion(Number(quizId));
        setCurrentQuestion(questionResponse.data);
      } catch (err: any) {
        setError(err.response?.data?.error || 'Unable to start quiz.');
      } finally {
        setLoading(false);
      }
    };

    bootstrapQuiz();
  }, [quizId]);

  useEffect(() => {
    if (!currentQuestion || completedScore) {
      return;
    }

    const timer = window.setInterval(() => {
      setTimeSpent((current) => current + 1);
    }, 1000);

    return () => window.clearInterval(timer);
  }, [currentQuestion, completedScore]);

  const completeQuiz = async () => {
    if (!quizId) {
      return;
    }

    const response = await quizAPI.completeQuiz(Number(quizId));
    setCompletedScore(response.data.score);
  };

  const handleSubmit = async () => {
    if (!quizId || !currentQuestion || !selectedOption) {
      return;
    }

    setSubmitting(true);
    setError('');
    try {
      await quizAPI.submitResponse(Number(quizId), {
        question_id: currentQuestion.id,
        option_id: selectedOption,
        time_spent_seconds: timeSpent,
      });

      try {
        const questionResponse = await quizAPI.nextQuestion(Number(quizId));
        setCurrentQuestion(questionResponse.data);
        setSelectedOption(null);
        setTimeSpent(0);
        setQuestionCount((current) => current + 1);
      } catch (nextError: any) {
        if (nextError.response?.status === 404) {
          await completeQuiz();
        } else {
          throw nextError;
        }
      }
    } catch (err: any) {
      setError(err.response?.data?.error || 'Unable to submit your answer.');
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="loading-shell">Preparing adaptive quiz...</div>;
  }

  if (completedScore) {
    return (
      <div className="page-shell narrow">
        <section className="completion-panel">
          <p className="eyebrow">Quiz complete</p>
          <h1>{quizTitle}</h1>
          <div className="completion-stats">
            <div>
              <span>Accuracy</span>
              <strong>{completedScore.accuracy.toFixed(1)}%</strong>
            </div>
            <div>
              <span>Points earned</span>
              <strong>
                {completedScore.total_points}/{completedScore.max_points}
              </strong>
            </div>
          </div>
          <p>Your responses have been graded and stored in your analytics dashboard.</p>
          <div className="inline-actions">
            <button className="btn btn-primary" onClick={() => navigate('/analytics')}>
              View analytics
            </button>
            <button className="btn btn-secondary" onClick={() => navigate('/student-dashboard')}>
              Back to dashboard
            </button>
          </div>
        </section>
      </div>
    );
  }

  return (
    <div className="page-shell narrow">
      <section className="quiz-stage">
        <header className="quiz-stage-header">
          <div>
            <p className="eyebrow">Adaptive session</p>
            <h1>{quizTitle}</h1>
          </div>
          <button className="btn btn-ghost" onClick={() => navigate('/student-dashboard')}>
            Exit quiz
          </button>
        </header>

        <div className="quiz-meta-bar">
          <span>Question {questionCount} of {QUESTION_LIMIT}</span>
          <span>{currentQuestion ? difficultyLabel(currentQuestion.difficulty_level) : 'Loading'}</span>
          <span>{timeSpent}s on this question</span>
        </div>

        {error ? <div className="alert error-alert">{error}</div> : null}

        {currentQuestion ? (
          <article className="question-panel">
            <h2>{currentQuestion.text}</h2>
            {currentQuestion.options.length > 0 ? (
              <>
                <div className="answer-grid">
                  {currentQuestion.options.map((option) => (
                    <label
                      key={option.id}
                      className={`answer-card ${selectedOption === option.id ? 'selected' : ''}`}
                    >
                      <input
                        type="radio"
                        name="quiz-option"
                        checked={selectedOption === option.id}
                        onChange={() => setSelectedOption(option.id)}
                      />
                      <span>{option.text}</span>
                    </label>
                  ))}
                </div>
                <button className="btn btn-primary btn-block" disabled={!selectedOption || submitting} onClick={handleSubmit}>
                  {submitting ? 'Submitting...' : 'Submit answer'}
                </button>
              </>
            ) : (
              <div className="alert error-alert">
                This question has no answer options. Ask the teacher to edit the quiz and add at least two options.
              </div>
            )}
          </article>
        ) : null}
      </section>
    </div>
  );
};

export default QuizPlayer;
